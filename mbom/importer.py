"""EBOM -> MBOM + SBOM içe aktarma hattı (idempotent, --dry-run destekli).

Akış: oku → normalize → ÖĞE NO. ağacı → eşleme kuralları → COTS-RAW açılımı → RM türetme →
MBOM + SBOM hedef modeli → veritabanıyla fark → (dry-run değilse) uygula + ECO taslağı.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import routing as routing_mod
from .bom import add_line
from .ebom import EbomRow, parse, read_raw, build_tree, assign_codes, derive_rm
from .normalize import clean, key, to_num
from .quality import check, Issue
from .rules import (classify, op_info, ROUTES, WORK_CENTERS, TRACKING_BY_FIND_NO, cert_for_material)

ROOT = Path(__file__).resolve().parent.parent
ATTRS = ["description", "item_type", "make_buy", "material", "standard", "special_process", "uom", "weight",
         "supplier", "supplier_pn", "lead_time_days", "incoming_inspection", "code_derived", "serial_tracking", "notes"]


@dataclass
class Change:
    category: str      # ITEM / BOM / SBOM / ROUTING / ECO / CERT / SEED
    action: str        # EKLE / DEGISTIR / AYNI / ATLA / CAKISMA / YENI_REV
    code: str
    detail: str = ""


@dataclass
class Target:
    items: dict[str, dict] = field(default_factory=dict)
    boms: dict[str, dict] = field(default_factory=dict)        # parent code -> {revision, lines}
    sbom: dict | None = None
    routings: dict[str, dict] = field(default_factory=dict)    # code -> {revision, chain, source, ops}
    skipped: list[Change] = field(default_factory=list)
    errors: list[Issue] = field(default_factory=list)


@dataclass
class ImportResult:
    product: str
    dry_run: bool
    changes: list[Change]
    issues: list[Issue]
    source_hash: str
    eco_no: str | None = None

    def count(self, category=None, action=None):
        return sum(1 for c in self.changes if (category is None or c.category == category)
                   and (action is None or c.action == action))

    def has_writes(self):
        return any(c.action in ("EKLE", "DEGISTIR", "YENI_REV") for c in self.changes)


# ------------------------------------------------------------------ yardımcılar
def lead_days(s: str) -> int | None:
    m = re.search(r"(\d+)\s*(hafta|gun|gün|ay)", key(s))
    if not m:
        return None
    n, u = int(m.group(1)), m.group(2)
    return n * 7 if u == "hafta" else n * 30 if u == "ay" else n


def load_templates() -> dict:
    return json.loads((ROOT / "config" / "sbom_templates.json").read_text(encoding="utf-8"))


def detect_product(rows: list[EbomRow]) -> str:
    from collections import Counter
    c = Counter(r.pn[:8] for r in rows if re.fullmatch(r"GE\d{12}", r.pn))
    if not c:
        raise ValueError("Ürün kodu tespit edilemedi; --product verin")
    return c.most_common(1)[0][0]


def rev_order(r: str) -> tuple:
    return (len(r), r) if r not in ("", "-") else (0, "")


# ------------------------------------------------------------------ hedef model
def build_target(product: str, rows: list[EbomRow], issues: list[Issue], fa_name: str | None = None) -> Target:
    T = Target()
    templates = load_templates()
    tpl = templates.get(product, {"lines": [], "name": product})
    accessory_codes = {l["code"] for l in tpl["lines"] if l.get("accessory")}
    tracking = TRACKING_BY_FIND_NO.get(product, {})
    roots, _ = build_tree(rows)
    assign_codes(rows, product)

    def err(r: EbomRow | None, t: str, d: str, sug: str = ""):
        T.errors.append(Issue(product, r.line if r else None, r.find_no if r else "", r.code if r else "", t, "HATA", d, sug))

    def put_item(code: str, **attrs):
        if code in T.items:
            cur = T.items[code]
            for k, v in attrs.items():
                if cur.get(k) in (None, "", "-", 0) and v not in (None, ""):
                    cur[k] = v
            return cur
        attrs.setdefault("revision", "-")
        T.items[code] = {"code": code, **attrs}
        return T.items[code]

    # FA
    put_item(product, description=fa_name or tpl.get("name") or product, item_type="FA", make_buy="MAKE",
             revision="-", serial_tracking="serial", uom="AD",
             notes=f"Doküman SBOM kodu: {tpl['fa_alias']}" if tpl.get("fa_alias") else None)
    T.boms[product] = {"revision": "-", "lines": []}
    T.routings[product] = {"revision": "-", "chain": ["R05"], "source": "TEMPLATE",
                           "ops": routing_mod.from_template(["R05"])}

    def visit(r: EbomRow, parent_code: str, ancestors: set[str], parent_row: EbomRow | None):
        c = classify(r.method, r.pn_raw, r.standard, r.special_process)
        qty = r.qty
        if r.code in ancestors:
            T.skipped.append(Change("BOM", "ATLA", r.code,
                                    f"{r.find_no}: döngü ({parent_code} altında kendisi), alt ağaç ({len(list(_desc(r)))} satır) atlandı"))
            err(r, "DONGU", f"{r.find_no} kendi üst montajıyla aynı PN; satır ve alt ağacı MBOM'a alınmadı",
                "Mühendislik yeni PN vermeli")
            return
        if not qty or qty <= 0:
            err(r, "MIKTAR_GECERSIZ", f"MİKT.='{r.qty_raw}'")
            return
        if parent_code == product and r.code in accessory_codes:
            T.skipped.append(Change("BOM", "ATLA", r.code, f"{r.find_no}: SBOM aksesuarı, MBOM'dan çıkarıldı"))
            accessory_rows[r.code] = r
            return

        ops = r.ops_clean
        incoming = int(any(key(o) == "giris kontrol" for o in ops))
        rev = r.rev
        base = dict(description=r.desc, material=r.material or None, standard=r.standard or None,
                    special_process=r.special_process or None, weight=to_num(r.weight),
                    code_derived=int(r.code_derived), notes=r.notes or None, uom="AD")
        trk = tracking.get(r.find_no, "none")

        if c.make_buy == "BUY" or c.item_type is None:
            put_item(r.code, item_type=c.item_type, make_buy=c.make_buy, revision=rev or "-",
                     supplier=r.supplier or None, supplier_pn=r.supplier_pn or None,
                     lead_time_days=lead_days(r.lead_time), incoming_inspection=incoming,
                     serial_tracking=trk, **base)
        else:
            put_item(r.code, item_type="SA", make_buy="MAKE", revision=rev or "-", serial_tracking=trk,
                     incoming_inspection=0, **base)
            if c.routes and r.code not in T.routings:
                pops = parent_row.ops_clean if parent_row is not None else None
                ops_list, src = routing_mod.build(c.routes, ops, pops)
                T.routings[r.code] = {"revision": rev or "-", "chain": c.routes, "source": src, "ops": ops_list}

        T.boms[parent_code]["lines"].append([r.code, qty, "AD", r.find_no, None])

        # alt yapı
        if c.make_buy == "BUY":
            if r.children:
                T.skipped.append(Change("BOM", "ATLA", r.code,
                                        f"{r.find_no}: satın alınan kalemin {len(r.children)} alt satırı atlandı"))
            return
        if c.cots_raw:
            raw = f"{r.code}-RAW"
            put_item(raw, description=f"{r.desc} (ham - satın alma)", item_type="COTS", make_buy="BUY",
                     revision="-", supplier=r.supplier or None, supplier_pn=r.supplier_pn or None,
                     lead_time_days=lead_days(r.lead_time), incoming_inspection=1, uom="AD",
                     notes="COTS-RAW açılımı")
            _ensure_bom(r.code, rev)["lines"] = [[raw, 1.0, "AD", f"{r.find_no}.RAW", "COTS-RAW"]]
            return
        if r.children:
            if r.code in T.boms:
                T.skipped.append(Change("BOM", "ATLA", r.code,
                                        f"{r.find_no}: montaj daha önce tanımlandı, bu tekrarın alt yapısı kullanılmadı"))
                return
            _ensure_bom(r.code, rev)
            for ch in r.children:
                visit(ch, r.code, ancestors | {r.code}, r)
        else:
            rm = derive_rm(r)
            if rm:
                put_item(rm.code, description=rm.desc, item_type="RM", make_buy="BUY", revision="-",
                         material=rm.material, uom=rm.uom, notes="Açıklamalar'dan türetildi")
                _ensure_bom(r.code, rev)["lines"] = [[rm.code, rm.qty, rm.uom, f"{r.find_no}.RM", "türetilmiş RM"]]

    def _ensure_bom(code, rev):
        if code not in T.boms:
            T.boms[code] = {"revision": rev or "-", "lines": []}
        return T.boms[code]

    accessory_rows: dict[str, EbomRow] = {}
    for r in roots:
        visit(r, product, {product}, None)

    # SBOM (MBOM'dan bağımsız)
    sl = []
    for l in tpl["lines"]:
        if l.get("accessory"):
            er = accessory_rows.get(l["code"])
            if er is None:
                err(None, "SBOM_AKSESUAR_YOK", f"Şablondaki aksesuar {l['code']} EBOM'da bulunamadı")
                put_item(l["code"], description=l.get("note", l["code"]), item_type="COTS", make_buy="BUY")
            else:
                c = classify(er.method, er.pn_raw, er.standard, er.special_process)
                put_item(l["code"], description=er.desc, item_type=c.item_type, make_buy="BUY",
                         supplier=er.supplier or None, supplier_pn=er.supplier_pn or None,
                         material=er.material or None, special_process=er.special_process or None,
                         incoming_inspection=int(any(key(o) == "giris kontrol" for o in er.ops_clean)))
                if er.qty != l["qty"]:
                    err(er, "SBOM_MIKTAR_FARKI", f"EBOM MİKT.={er.qty_raw}, şablon={l['qty']}; şablon kullanıldı")
        else:
            put_item(l["code"], description=l.get("desc", l["code"]), item_type=l["type"], make_buy="BUY"
                     if l["type"] == "PKG" else None, notes=l.get("note"))
        sl.append([l["code"], float(l["qty"]), "AD", str(l["line"]), l.get("note")])
    T.sbom = {"revision": "-", "lines": sl, "assumption": tpl.get("assumption", False)}

    for code, b in T.boms.items():
        for i, ln in enumerate(b["lines"], start=1):
            ln.append(i)  # line_order
    for i, ln in enumerate(T.sbom["lines"], start=1):
        ln.append(i)
    return T


def _desc(r: EbomRow):
    for c in r.children:
        yield c
        yield from _desc(c)


def lines_hash(lines) -> str:
    norm = sorted((c, round(q, 6), u, f or "", o) for c, q, u, f, _n, o in lines)
    return hashlib.sha1(json.dumps(norm, ensure_ascii=False).encode()).hexdigest()


# ------------------------------------------------------------------ veritabanı ile karşılaştır / uygula
def seed_master(conn, op_master: list[str], changes: list[Change], dry: bool):
    for code, w in WORK_CENTERS.items():
        if not conn.execute("SELECT 1 FROM work_center WHERE code=?", (code,)).fetchone():
            changes.append(Change("SEED", "EKLE", code, "iş merkezi"))
            if not dry:
                conn.execute("INSERT INTO work_center(code, name, is_subcontract) VALUES (?,?,?)",
                             (code, w["name"], int(w["subcontract"])))
    for name in op_master:
        if not conn.execute("SELECT 1 FROM operation_master WHERE name=?", (name,)).fetchone():
            typ, wc, route = op_info(name)
            changes.append(Change("SEED", "EKLE", name, f"operasyon master ({typ})"))
            if not dry:
                conn.execute("INSERT INTO operation_master(name, op_type, work_center, route_code) VALUES (?,?,?,?)",
                             (name, typ, wc, route))


def _item_id(conn, code):
    r = conn.execute("SELECT id FROM item WHERE code=?", (code,)).fetchone()
    return r[0] if r else None


def sync_items(conn, T: Target, changes: list[Change], dry: bool, new_revs: dict[str, tuple[str, str]]):
    for code, t in T.items.items():
        row = conn.execute("SELECT * FROM item WHERE code=?", (code,)).fetchone()
        if row is None:
            changes.append(Change("ITEM", "EKLE", code, f"{t.get('item_type')} {t.get('make_buy')} rev {t['revision']}"))
            if not dry:
                cols = ["code", "revision"] + [a for a in ATTRS if t.get(a) is not None]
                conn.execute(f"INSERT INTO item({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                             [t[c] for c in cols])
            continue
        fills, conflicts = {}, []
        for a in ATTRS:
            nv, ov = t.get(a), row[a]
            if nv in (None, ""):
                continue
            if ov in (None, "") or (a == "serial_tracking" and ov == "none") or (a == "incoming_inspection" and ov == 0):
                if ov != nv:
                    fills[a] = nv
            elif key(str(ov)) != key(str(nv)) and a not in ("notes", "code_derived", "incoming_inspection"):
                conflicts.append(f"{a}: DB='{ov}' EBOM='{nv}'")
        # revizyon
        nr, orr = t["revision"], row["revision"]
        if nr != orr and t.get("make_buy") == "MAKE":
            if rev_order(nr) < rev_order(orr):
                conflicts.append(f"revizyon geri gidiyor: DB={orr} EBOM={nr}")
            else:
                new_revs[code] = (orr, nr)
                changes.append(Change("ITEM", "YENI_REV", code, f"{orr} → {nr}"))
                if not dry:
                    conn.execute("UPDATE item SET revision=?, updated_at=datetime('now') WHERE code=?", (nr, code))
        if fills:
            changes.append(Change("ITEM", "DEGISTIR", code, "boş alan dolduruldu: " + ", ".join(fills)))
            if not dry:
                conn.execute(f"UPDATE item SET {', '.join(f'{k}=?' for k in fills)}, updated_at=datetime('now') "
                             f"WHERE code=?", [*fills.values(), code])
        if conflicts:
            changes.append(Change("ITEM", "CAKISMA", code, "; ".join(conflicts) + " (uygulanmadı)"))
        if not fills and not conflicts and code not in new_revs:
            changes.append(Change("ITEM", "AYNI", code))


def sync_bom(conn, parent: str, spec: dict, bom_type: str, changes: list[Change], dry: bool,
             new_headers: list, new_revs: dict):
    cat = "BOM" if bom_type == "MBOM" else "SBOM"
    rev = spec["revision"]
    h = lines_hash(spec["lines"])
    pid = _item_id(conn, parent)
    row = conn.execute("SELECT * FROM bom_header WHERE item_id=? AND revision=? AND bom_type=?",
                       (pid, rev, bom_type)).fetchone() if pid else None
    if row is not None and row["source_hash"] == h:
        changes.append(Change(cat, "AYNI", parent, f"rev {rev}"))
        return
    if row is not None and row["status"] != "Draft":
        changes.append(Change(cat, "CAKISMA", parent,
                              f"rev {rev} {row['status']} durumda ve içerik değişmiş; aynı revizyonla değiştirilemez, ECO + yeni revizyon gerekli"))
        return
    others = conn.execute("SELECT id, revision FROM bom_header WHERE item_id=? AND bom_type=? AND revision<>? "
                          "AND status<>'Obsolete' ORDER BY id DESC", (pid, bom_type, rev)).fetchall() if pid else []
    if row is None:
        action = "YENI_REV" if others else "EKLE"
        changes.append(Change(cat, action, parent, f"rev {rev}, {len(spec['lines'])} satır"
                              + (f" (önceki rev {others[0]['revision']})" if others else "")))
    else:
        changes.append(Change(cat, "DEGISTIR", parent, f"rev {rev} (Draft) satırları yenilendi"))
    if dry:
        new_headers.append((parent, rev, bom_type, None, others[0]["id"] if others and row is None else None))
        return
    if row is None:
        hid = conn.execute("INSERT INTO bom_header(item_id, revision, bom_type, status, source_hash) "
                           "VALUES (?,?,?,'Draft',?)", (pid, rev, bom_type, h)).lastrowid
        new_headers.append((parent, rev, bom_type, hid, others[0]["id"] if others else None))
    else:
        hid = row["id"]
        conn.execute("DELETE FROM bom_line WHERE header_id=?", (hid,))
        conn.execute("UPDATE bom_header SET source_hash=? WHERE id=?", (h, hid))
    for code, qty, uom, find_no, note, order in spec["lines"]:
        add_line(conn, hid, _item_id(conn, code), qty, find_no, order, uom, note)


def sync_routing(conn, code: str, spec: dict, changes: list[Change], dry: bool):
    iid = _item_id(conn, code)
    rev = spec["revision"]
    new_ops = [o.as_tuple() for o in spec["ops"]]
    row = conn.execute("SELECT * FROM routing WHERE item_id=? AND revision=?", (iid, rev)).fetchone() if iid else None
    chain = ">".join(spec["chain"])
    if row is not None:
        old = [tuple(r) for r in conn.execute(
            "SELECT op_no, operation, work_center, route_code, setup_min, run_min, is_inspection, is_subcontract "
            "FROM routing_operation WHERE routing_id=? ORDER BY op_no", (row["id"],))]
        if old == new_ops and row["route_chain"] == chain:
            changes.append(Change("ROUTING", "AYNI", code, chain))
            return
        changes.append(Change("ROUTING", "DEGISTIR", code, f"{row['route_chain']} → {chain}"))
        if dry:
            return
        conn.execute("DELETE FROM routing_operation WHERE routing_id=?", (row["id"],))
        conn.execute("UPDATE routing SET route_chain=?, source=? WHERE id=?", (chain, spec["source"], row["id"]))
        rid = row["id"]
    else:
        changes.append(Change("ROUTING", "EKLE", code, f"{chain} ({len(new_ops)} op, {spec['source']})"))
        if dry:
            return
        rid = conn.execute("INSERT INTO routing(item_id, revision, route_chain, source) VALUES (?,?,?,?)",
                           (iid, rev, chain, spec["source"])).lastrowid
    conn.executemany("INSERT INTO routing_operation(routing_id, op_no, operation, work_center, route_code, "
                     "setup_min, run_min, is_inspection, is_subcontract) VALUES (?,?,?,?,?,?,?,?,?)",
                     [(rid, *o) for o in new_ops])


def sync_certs(conn, T: Target, changes: list[Change], dry: bool):
    for code, t in T.items.items():
        cert = cert_for_material(t.get("material") or "")
        if not cert or t.get("make_buy") != "MAKE" and t.get("item_type") != "RM":
            continue
        iid = _item_id(conn, code)
        if iid and conn.execute("SELECT 1 FROM material_cert WHERE item_id=? AND cert_type=? AND lot_serial_id IS NULL",
                                (iid, cert)).fetchone():
            continue
        changes.append(Change("CERT", "EKLE", code, cert))
        if not dry:
            conn.execute("INSERT INTO material_cert(item_id, cert_type, required) VALUES (?,?,1)", (iid, cert))


def create_eco(conn, product: str, new_headers: list, new_revs: dict, changes: list[Change], dry: bool) -> str | None:
    if not new_headers:
        return None
    n = conn.execute("SELECT COUNT(*) FROM eco WHERE eco_no LIKE ?", (f"ECO-{product}-%",)).fetchone()[0] + 1
    first = n == 1
    eco_no = f"ECO-{product}-{n:03d}"
    title = "İlk MBOM/SBOM aktarımı" if first else "EBOM revizyon değişikliği"
    changes.append(Change("ECO", "EKLE", eco_no, f"Draft, {len(new_headers)} BOM başlığı"))
    if dry:
        return eco_no
    eid = conn.execute("INSERT INTO eco(eco_no, title, status, reason, created_by) VALUES (?,?,?,?,?)",
                       (eco_no, title, "Draft", "import-ebom", "importer")).lastrowid
    conn.execute("INSERT INTO eco_history(eco_id, from_status, to_status, by_user) VALUES (?,NULL,'Draft','importer')",
                 (eid,))
    for code, rev, bt, hid, old_hid in new_headers:
        old_rev = new_revs.get(code, (None,))[0]
        conn.execute("INSERT INTO eco_line(eco_id, item_id, old_revision, new_revision, old_header_id, new_header_id, "
                     "change_summary) VALUES (?,?,?,?,?,?,?)",
                     (eid, _item_id(conn, code), old_rev, rev, old_hid, hid, f"{bt} {'yeni' if not old_hid else 'revizyon'}"))
    return eco_no


# ------------------------------------------------------------------ ana giriş
def import_ebom(conn, source: str, product: str | None = None, ops_source: str | None = None,
                dry_run: bool = True, report_dir: str | None = None) -> ImportResult:
    raw, data = read_raw(source)
    src_hash = hashlib.sha1(data).hexdigest()
    rows = parse(raw)
    product = product or detect_product(rows)
    if ops_source is None:
        guess = Path(source).with_name(Path(source).name.replace("Sayfa1", "Operasyonlar"))
        ops_source = str(guess) if not source.startswith("http") and guess.exists() and guess != Path(source) else None
    op_master = [clean(r[0]) for r in read_raw(ops_source)[0] if r and clean(r[0])] if ops_source else []

    issues = check(product, parse(raw), op_master)
    T = build_target(product, rows, issues)
    issues = issues + T.errors

    changes: list[Change] = []
    new_headers: list = []
    new_revs: dict = {}
    try:
        conn.execute("SAVEPOINT import_ebom")
        seed_master(conn, op_master, changes, dry_run)
        sync_items(conn, T, changes, dry_run, new_revs)
        for code, spec in T.routings.items():
            sync_routing(conn, code, spec, changes, dry_run)
        for code, spec in T.boms.items():
            if spec["lines"]:
                sync_bom(conn, code, spec, "MBOM", changes, dry_run, new_headers, new_revs)
        sync_bom(conn, product, T.sbom, "SBOM", changes, dry_run, new_headers, new_revs)
        sync_certs(conn, T, changes, dry_run)
        eco_no = create_eco(conn, product, new_headers, new_revs, changes, dry_run)
        changes += T.skipped
        if not dry_run:
            conn.execute("INSERT INTO import_run(product, source, source_hash, dry_run, summary) VALUES (?,?,?,?,?)",
                         (product, source, src_hash, 0, json.dumps(_summary(changes), ensure_ascii=False)))
        if dry_run:
            conn.execute("ROLLBACK TO import_ebom")
        conn.execute("RELEASE import_ebom")
        if not conn.in_transaction or not dry_run:
            conn.commit()
    except Exception:
        conn.execute("ROLLBACK TO import_ebom")
        conn.execute("RELEASE import_ebom")
        raise
    res = ImportResult(product, dry_run, changes, issues, src_hash, eco_no)
    if report_dir:
        write_reports(res, Path(report_dir))
    return res


def _summary(changes):
    from collections import Counter
    return {f"{a}/{b}": n for (a, b), n in sorted(Counter((c.category, c.action) for c in changes).items())}


def write_reports(res: ImportResult, d: Path) -> None:
    d.mkdir(parents=True, exist_ok=True)
    with (d / "diff.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kategori", "islem", "kod", "detay"])
        for c in res.changes:
            w.writerow([c.category, c.action, c.code, c.detail])
    with (d / "errors.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["urun", "satir", "oge_no", "parca_no", "sorun_tipi", "ciddiyet", "detay", "oneri"])
        for i in sorted(res.issues, key=lambda i: ({"HATA": 0, "UYARI": 1}.get(i.severity, 2), i.line or 0)):
            w.writerow([i.product, i.line, i.find_no, i.pn, i.issue_type, i.severity, i.detail, i.suggestion])
    from collections import Counter
    s = _summary(res.changes)
    sev = Counter(i.severity for i in res.issues)
    lines = [f"# Import raporu: {res.product}", "",
             f"- Mod: {'DRY-RUN (hiçbir şey yazılmadı)' if res.dry_run else 'UYGULANDI'}",
             f"- Kaynak hash: `{res.source_hash}`",
             f"- ECO taslağı: {res.eco_no or '-'}",
             f"- Sorunlar: HATA={sev.get('HATA', 0)}, UYARI={sev.get('UYARI', 0)}, BILGI={sev.get('BILGI', 0)} (errors.csv)",
             "", "| Kategori/İşlem | Adet |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in s.items()]
    lines += ["", "## Eklenecek/değişecek dışındaki önemli kalemler", ""]
    lines += [f"- **{c.category} {c.action}** `{c.code}`: {c.detail}" for c in res.changes
              if c.action in ("ATLA", "CAKISMA", "YENI_REV")]
    (d / "summary.md").write_text("\n".join(lines), encoding="utf-8")
