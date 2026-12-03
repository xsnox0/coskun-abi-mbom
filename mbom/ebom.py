"""EBOM okuma (csv / xlsx / Google Sheets URL), normalizasyon ve ÖĞE NO. ağacı."""
from __future__ import annotations

import csv
import io
import re
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from .normalize import clean, key, normalize_rev, is_blank_pn, slug, to_num

COLS = {
    "oge no.": "find_no", "mikt.": "qty", "parca no": "pn", "tanim": "desc", "rev": "rev",
    "malzeme": "material", "standart": "standard", "ozel islem": "special_process",
    "agirlik": "weight", "uretim yontemi": "method", "tedarik suresi": "lead_time",
    "tedarikci p/n": "supplier_pn", "tedarikci": "supplier", "aciklamalar": "notes",
    "toplam adet": "total_qty",
}


@dataclass
class EbomRow:
    line: int                 # kaynak dosyadaki satır no (başlık = 1)
    find_no: str
    qty_raw: str
    pn_raw: str
    desc: str
    rev_raw: str
    material: str
    standard: str
    special_process: str
    weight: str
    method: str
    lead_time: str
    supplier_pn: str
    supplier: str
    notes: str
    total_qty_raw: str
    ops: list[str]
    # türetilenler
    level: int = 0
    parent_find_no: str | None = None
    code: str = ""            # MBOM'daki kalem kodu (boş PN için türetilmiş)
    code_derived: bool = False
    children: list["EbomRow"] = field(default_factory=list, repr=False)

    @property
    def qty(self) -> float | None:
        return to_num(self.qty_raw)

    @property
    def total_qty(self) -> float | None:
        return to_num(self.total_qty_raw)

    @property
    def rev(self) -> str:
        return normalize_rev(self.rev_raw)

    @property
    def pn(self) -> str:
        return "" if is_blank_pn(self.pn_raw) else clean(self.pn_raw).upper()

    @property
    def ops_clean(self) -> list[str]:
        """'Boş Bırak' ve boşlar atılmış operasyon zinciri."""
        return [clean(o) for o in self.ops if clean(o) and key(o) != "bos birak"]


# ---------------------------------------------------------------- okuma
def _rows_from_csv_text(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text)))


def _rows_from_xlsx(path: Path, sheet: str | None) -> list[list[str]]:
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet] if sheet and sheet in wb.sheetnames else (
        wb["Sayfa1"] if "Sayfa1" in wb.sheetnames else wb.worksheets[0])
    out = []
    for r in ws.iter_rows(values_only=True):
        out.append(["" if v is None else (str(int(v)) if isinstance(v, float) and v.is_integer() else str(v))
                    for v in r])
    return out


def sheets_csv_url(url: str) -> str:
    m = re.search(r"/spreadsheets/d/([A-Za-z0-9_-]+)", url)
    if not m:
        raise ValueError(f"Google Sheets URL'i tanınmadı: {url}")
    g = re.search(r"[#&?]gid=(\d+)", url)
    gid = g.group(1) if g else "0"
    return f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv&gid={gid}"


def read_raw(source: str, sheet: str | None = None) -> tuple[list[list[str]], bytes]:
    """Kaynağı ham satırlar + ham bayt olarak döndürür (bayt, değişim tespiti için hash'lenir)."""
    if source.startswith("http"):
        with urllib.request.urlopen(sheets_csv_url(source), timeout=60) as resp:
            ctype = resp.headers.get("Content-Type", "")
            data = resp.read()
        if "text/csv" not in ctype:
            raise RuntimeError("Sheets CSV export erişilemedi (login sayfası?). Dosyayı .xlsx/.csv indirip --source ile verin.")
        return _rows_from_csv_text(data.decode("utf-8")), data
    p = Path(source)
    data = p.read_bytes()
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        return _rows_from_xlsx(p, sheet), data
    return _rows_from_csv_text(data.decode("utf-8-sig")), data


def parse(raw: list[list[str]]) -> list[EbomRow]:
    header = [key(h) for h in raw[0]]
    idx = {}
    op_idx = []
    for i, h in enumerate(header):
        if h in COLS:
            idx[COLS[h]] = i
        m = re.fullmatch(r"op\s*(\d+)", h)
        if m:
            op_idx.append((int(m.group(1)), i))
    op_idx = [i for _, i in sorted(op_idx)]
    missing = [c for c in COLS.values() if c not in idx]
    if missing:
        raise ValueError(f"EBOM başlığında eksik sütunlar: {missing}")

    rows: list[EbomRow] = []
    for n, r in enumerate(raw[1:], start=2):
        r = r + [""] * (len(header) - len(r))
        if not clean(r[idx["find_no"]]) and not clean(r[idx["pn"]]) and not clean(r[idx["desc"]]):
            continue  # tamamen boş satır
        g = lambda c: r[idx[c]]  # noqa: E731
        material = clean(g("material"))
        if key(material).startswith("malzeme <belirli"):   # CAD yer tutucusu = boş
            material = ""
        rows.append(EbomRow(
            line=n, find_no=clean(g("find_no")), qty_raw=clean(g("qty")), pn_raw=clean(g("pn")),
            desc=clean(g("desc")), rev_raw=clean(g("rev")), material=material,
            standard=clean(g("standard")), special_process=clean(g("special_process")),
            weight=clean(g("weight")), method=clean(g("method")), lead_time=clean(g("lead_time")),
            supplier_pn=clean(g("supplier_pn")), supplier=clean(g("supplier")), notes=clean(g("notes")),
            total_qty_raw=clean(g("total_qty")), ops=[r[i] for i in op_idx],
        ))
    return rows


# ---------------------------------------------------------------- ağaç
FIND_RE = re.compile(r"\d+(\.\d+)*")


def build_tree(rows: list[EbomRow]) -> tuple[list[EbomRow], list[tuple[EbomRow, str]]]:
    """ÖĞE NO. noktalarından parent-child kurar. (kökler, hatalar) döndürür."""
    by_find: dict[str, EbomRow] = {}
    roots: list[EbomRow] = []
    errors: list[tuple[EbomRow, str]] = []
    for r in rows:
        if not FIND_RE.fullmatch(r.find_no):
            errors.append((r, "ÖĞE NO. biçimi geçersiz"))
            continue
        if r.find_no in by_find:
            errors.append((r, f"ÖĞE NO. tekrar ediyor ({r.find_no})"))
            continue
        by_find[r.find_no] = r
        parts = r.find_no.split(".")
        r.level = len(parts)
        if len(parts) == 1:
            roots.append(r)
        else:
            pf = ".".join(parts[:-1])
            parent = by_find.get(pf)
            if parent is None:
                errors.append((r, f"Üst montaj ({pf}) bulunamadı"))
                roots.append(r)
                continue
            r.parent_find_no = pf
            parent.children.append(r)
    return roots, errors


def walk(roots: list[EbomRow]):
    for r in roots:
        yield r
        yield from walk(r.children)


# ---------------------------------------------------------------- kod türetme
SIZE_RE = re.compile(r"\bM\d+(?:[.,]\d+)?(?:\s*[xX]\s*\d+(?:[.,]\d+)?)?", re.I)


def std_code(desc: str, standard: str, material: str) -> str:
    """STD-<standart>-<ölçü>-<malzeme>  (doküman örneği: STD-DIN912-M6x12-A2)."""
    std = slug(re.sub(r"\s+", "", standard))          # "DIN 125-1" -> "DIN125-1"
    desc = re.sub(r"(\d),(\d)", r"\1.\2", desc)          # "10,5" -> "10.5"
    m = SIZE_RE.search(desc)
    size = m.group(0).replace(" ", "").upper() if m else slug(desc)
    mat = slug(material) if material else "NA"
    return f"STD-{std}-{size}-{mat}"


def tbd_code(product: str, desc: str, material: str) -> str:
    return f"TBD-{slug(desc)}-{slug(material) or 'NA'}"


def assign_codes(rows: list[EbomRow], product: str) -> None:
    for r in rows:
        if r.pn:
            r.code = r.pn
        elif r.standard:
            r.code, r.code_derived = std_code(r.desc, r.standard, r.material), True
        else:
            r.code, r.code_derived = tbd_code(product, r.desc, r.material), True


# ---------------------------------------------------------------- hammadde (RM) türetme
GRADE_MAP = [
    (re.compile(r"s355"), "S355JR"),
    (re.compile(r"a36"), "A36"),
    (re.compile(r"c45|1\.0503"), "C45"),
    (re.compile(r"17-4"), "17-4PH"),
    (re.compile(r"4340"), "4340"),
    (re.compile(r"6061"), "AL6061T6"),
    (re.compile(r"5754"), "AL5754"),
]

BOX_RE = re.compile(r"(\d+)\s*x\s*(\d+)\s*x\s*(\d+)\s*(?:mm)?\s*kare kutu profil.*?l\s*=\s*(\d+)")
PIPE_RE = re.compile(r"cap\s*([\d,\.]+)\s*mm,\s*et kalinligi\s*([\d,\.]+)\s*mm,\s*l\s*=\s*(\d+)")
PIPE_ID_RE = re.compile(r"l\s*:\s*(\d+)\s*mm,\s*ic cap\s*:\s*([\d,\.]+)\s*mm,\s*t\s*:\s*([\d,\.]+)")
PLATE_RE = re.compile(r"(\d+)\s*x\s*(\d+)\s*x\s*(\d+)\s*plaka")


def grade(material: str) -> str | None:
    k = key(material)
    if "yada" in k or " veya " in k:
        return None
    for pat, g in GRADE_MAP:
        if pat.search(k):
            return g
    return None


@dataclass
class RawMaterial:
    code: str
    desc: str
    uom: str
    qty: float          # 1 adet mamul için gereken miktar
    material: str


def derive_rm(r: EbomRow) -> RawMaterial | None:
    """Açıklamalar + Malzeme'den hammadde kodu türet. Ayrıştırılamazsa None (uydurma yok)."""
    g = grade(r.material)
    if not g:
        return None
    n = key(r.notes)
    if m := BOX_RE.search(n):
        a, b, t, length = m.groups()
        return RawMaterial(f"RM-{a}x{b}x{t}-{g}", f"Kare Kutu Profil {a}x{b}x{t} {g}", "M",
                           int(length) / 1000, r.material)
    if m := PIPE_RE.search(n):
        od, t, length = (x.replace(",", ".") for x in m.groups())
        return RawMaterial(f"RM-BORU-{od}x{t}-{g}", f"Boru Ø{od}x{t} {g}", "M", float(length) / 1000, r.material)
    if m := PIPE_ID_RE.search(n):
        length, idia, t = (x.replace(",", ".") for x in m.groups())
        return RawMaterial(f"RM-BORU-ID{idia}x{t}-{g}", f"Boru iç Ø{idia} et {t} {g}", "M",
                           float(length) / 1000, r.material)
    if m := PLATE_RE.search(n):
        a, b, t = m.groups()
        return RawMaterial(f"RM-Plaka-{a}x{b}x{t}-{g}", f"Plaka {a}x{b}x{t} {g}", "AD", 1.0, r.material)
    return None
