"""Eşleme kuralları (mapping_rules.md bu modülün insan okunur karşılığıdır).

- Üretim Yöntemi -> Item_Type, make/buy, rota zinciri (R01..R13)
- Özel İşlem     -> R07 (kaplama) / R06 (boya) ekleri
- Op sütunu      -> operasyon tipi (IMALAT / KALITE / ALT_YUKLENICI / YOK) + iş merkezi
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .normalize import key, is_blank_pn, clean

# ---------------------------------------------------------------- Rota master (doküman Ek B + Rota Master)
ROUTES: dict[str, dict] = {
    "R01": {"name": "Talaşlı İmalat", "wc": "CNC", "subcontract": False},
    "R02": {"name": "Lazer Kesim", "wc": "DK-LAZER", "subcontract": True},
    "R03": {"name": "Abkant Büküm", "wc": "DK-ABKANT", "subcontract": True},
    "R04": {"name": "Kaynaklı Montaj", "wc": "DK-KAYNAK", "subcontract": True},
    "R05": {"name": "Genel Montaj", "wc": "MONTAJ", "subcontract": False},
    "R06": {"name": "Boya", "wc": "DK-BOYA", "subcontract": True},
    "R07": {"name": "Kaplama", "wc": "DK-KAPLAMA", "subcontract": True},
    "R08": {"name": "Döküm", "wc": "DK-DOKUM", "subcontract": True},
    "R09": {"name": "3D Baskı (MJF)", "wc": "3D-MJF", "subcontract": False},
    "R10": {"name": "Dikim", "wc": "DIKIM", "subcontract": False},
    "R11": {"name": "Balata İmalatı", "wc": "DK-BALATA", "subcontract": True},
    "R12": {"name": "Yay İmalatı", "wc": "YAY", "subcontract": False},
    "R13": {"name": "Vakum Döküm", "wc": "VAKUM", "subcontract": False},
}

# Rota şablonları: (op_no, operasyon, iş merkezi, setup_dk, run_dk, is_inspection, is_subcontract)
# Setup/run değerleri yalnızca dokümanda verilen R06 için dolu; diğerleri bilinmiyor -> None (uydurma yok).
ROUTE_TEMPLATES: dict[str, list[tuple]] = {
    "R06": [
        (10, "Yüzey Hazırlık", "BOYA-01", 5, 2, False, True),
        (20, "Epoksi Astar", "BOYA-01", 10, 5, False, True),
        (30, "Elektrostatik Toz Boya", "BOYA-02", 15, 8, False, True),
        (40, "Fırın", "FIRIN-01", 20, 30, False, True),
    ],
}
for _code, _r in ROUTES.items():
    ROUTE_TEMPLATES.setdefault(_code, [(10, _r["name"], _r["wc"], None, None, False, _r["subcontract"])])

WORK_CENTERS: dict[str, dict] = {
    "CNC": {"name": "CNC / Torna / Freze", "subcontract": False},
    "DK-LAZER": {"name": "Dış Kaynak - Lazer", "subcontract": True},
    "DK-ABKANT": {"name": "Dış Kaynak - Abkant", "subcontract": True},
    "DK-KAYNAK": {"name": "Dış Kaynak - Kaynak", "subcontract": True},
    "MONTAJ": {"name": "Montaj Hattı", "subcontract": False},
    "DK-BOYA": {"name": "Dış Kaynak - Boya", "subcontract": True},
    "BOYA-01": {"name": "Boya Hazırlık/Astar", "subcontract": True},
    "BOYA-02": {"name": "Toz Boya Kabini", "subcontract": True},
    "FIRIN-01": {"name": "Boya Fırını", "subcontract": True},
    "DK-KAPLAMA": {"name": "Dış Kaynak - Kaplama", "subcontract": True},
    "DK-DOKUM": {"name": "Dış Kaynak - Döküm", "subcontract": True},
    "3D-MJF": {"name": "3D Yazıcı (MJF)", "subcontract": False},
    "DIKIM": {"name": "Dikim", "subcontract": False},
    "DK-BALATA": {"name": "Dış Kaynak - Balata", "subcontract": True},
    "YAY": {"name": "Yay", "subcontract": False},
    "VAKUM": {"name": "Vakum Döküm", "subcontract": False},
    "KALITE": {"name": "Kalite Kontrol", "subcontract": False},
    "TESVIYE": {"name": "Tesviye", "subcontract": False},
    "MARKALAMA": {"name": "Markalama / Etiketleme", "subcontract": False},
    "PAKETLEME": {"name": "Paketleme", "subcontract": False},
    "HAZIRLIK": {"name": "Üretime Hazırlık", "subcontract": False},
    "DK-GENEL": {"name": "Dış Kaynak - Genel (ısıl işlem, kumlama, pasivasyon, su jeti, enjeksiyon)", "subcontract": True},
    "EREZYON": {"name": "Erezyon", "subcontract": False},
    "TASLAMA": {"name": "Taşlama / Honlama / Planya", "subcontract": False},
}

# ---------------------------------------------------------------- Üretim Yöntemi bileşenleri
# Yöntem metni '+', ' ve ' ile parçalara ayrılır; her parça anahtarla eşleşir.
METHOD_TOKENS: dict[str, str] = {
    "cots urun": "COTS",
    "cots": "COTS",
    "talasli imalat": "R01",
    "isleme": "R01",
    "lazer kesim": "R02",
    "abkant bukum": "R03",
    "bukum": "R03",
    "kaynakli montaj": "R04",
    "kaynak": "R04",
    "montaj": "R05",
    "yapistirmali montaj": "R05",
    "dokum": "R08",
    "mjf 3d yazici baski": "R09",
    "dikim": "R10",
    "balata imalati": "R11",
    "yay imalati": "R12",
    "vakumlu dokum": "R13",
}

COATING_PAT = re.compile(r"kaplama|cinko|krom|fosfat|eloksal|galvaniz|plated|pasivasyon")
PAINT_PAT = re.compile(r"\bboya\b|\bral\b")


def split_method(method: str) -> list[str]:
    k = key(method)
    if not k:
        return []
    parts = re.split(r"\s*\+\s*|\s+ve\s+", k)
    return [p.strip() for p in parts if p.strip()]


@dataclass
class Classification:
    item_type: str | None          # RM/SA/FA/COTS/STD/PHANTOM
    make_buy: str | None           # MAKE/BUY
    routes: list[str] = field(default_factory=list)
    cots_raw: bool = False         # COTS + işleme -> XXX-RAW açılımı
    unknown_tokens: list[str] = field(default_factory=list)


def classify(method: str, pn: str, standard: str, special_process: str) -> Classification:
    tokens = split_method(method)
    codes, unknown = [], []
    for t in tokens:
        c = METHOD_TOKENS.get(t)
        (codes.append(c) if c else unknown.append(t))
    has_cots = "COTS" in codes
    proc_routes = [c for c in codes if c != "COTS"]

    if not tokens:
        return Classification(None, None, [], False, [])

    if has_cots and not proc_routes and not unknown:
        std = clean(standard)
        if clean(pn).upper().startswith("STD-") or (is_blank_pn(pn) and std):
            return Classification("STD", "BUY")
        return Classification("COTS", "BUY")

    routes: list[str] = []
    for c in proc_routes:
        if c not in routes:
            routes.append(c)
    sp = key(special_process)
    if sp and COATING_PAT.search(sp) and "R07" not in routes:
        routes.append("R07")
    if sp and PAINT_PAT.search(sp) and "R06" not in routes:
        routes.append("R06")
    return Classification("SA", "MAKE", routes, cots_raw=has_cots, unknown_tokens=unknown)


# ---------------------------------------------------------------- Op sütunu -> tip + iş merkezi
OP_TYPES = ("IMALAT", "KALITE", "ALT_YUKLENICI", "YOK")


def op_info(op: str) -> tuple[str, str | None, str | None]:
    """(operasyon tipi, iş merkezi, ilgili rota) döndürür. Bilinmeyen -> ('?', None, None)."""
    k = key(op)
    if not k:
        return ("YOK", None, None)
    if k in ("bos birak", "hazir urun"):
        return ("YOK", None, None)
    if k in ("giris kontrol", "ara kontrol", "son kontrol", "kaynaginda muayene", "sivi penetrant testi"):
        return ("KALITE", "KALITE", None)
    if k.startswith("talasli imalat") or k.startswith("torna") or k in (
            "freze", "kayar otomat", "disli isleme"):
        return ("IMALAT", "CNC", "R01")
    if k in ("taslama", "honlama", "planyalama"):
        return ("IMALAT", "TASLAMA", "R01")
    if k in ("dalma erezyon", "tel erezyon"):
        return ("IMALAT", "EREZYON", "R01")
    if k == "lazer kesim":
        return ("ALT_YUKLENICI", "DK-LAZER", "R02")
    if k == "sac kesim / bukum":
        return ("ALT_YUKLENICI", "DK-ABKANT", "R03")
    if k == "kaynak":
        return ("ALT_YUKLENICI", "DK-KAYNAK", "R04")
    if k in ("mekanik montaj", "helicoil takma", "pim cakma"):
        return ("IMALAT", "MONTAJ", "R05")
    if k == "boya":
        return ("ALT_YUKLENICI", "DK-BOYA", "R06")
    if k == "kaplama":
        return ("ALT_YUKLENICI", "DK-KAPLAMA", "R07")
    if k == "yay":
        return ("IMALAT", "YAY", "R12")
    if k in ("isil islem", "kumlama", "pasivasyon", "su jeti", "plastik enjeksiyon"):
        return ("ALT_YUKLENICI", "DK-GENEL", None)
    if k == "tesviye":
        return ("IMALAT", "TESVIYE", None)
    if k in ("lazer markalama", "markalama", "poset markalama / etiketleme", "serigrafi"):
        return ("IMALAT", "MARKALAMA", None)
    if k == "paketleme":
        return ("IMALAT", "PAKETLEME", None)
    if k == "uretime hazirlik operasyonu":
        return ("IMALAT", "HAZIRLIK", None)
    return ("?", None, None)


# Montaj yapan (R04/R05) kalemlerde kabul edilen rota-dışı genel imalat iş merkezleri
GENERIC_WCS = {"TESVIYE", "MARKALAMA", "PAKETLEME", "HAZIRLIK", "MONTAJ"}


def op_consistent(op: str, routes: list[str]) -> bool:
    """Op değeri kalemin rota zinciriyle çelişiyor mu? Kalite/YOK her zaman tutarlı."""
    typ, wc, route = op_info(op)
    if typ in ("KALITE", "YOK"):
        return True
    if route and route in routes:
        return True
    if wc in GENERIC_WCS and (set(routes) & {"R04", "R05"}):
        return True
    if wc in ("TESVIYE", "MARKALAMA", "HAZIRLIK") and routes:
        return True
    return False


# ---------------------------------------------------------------- Seri/lot izleme (doküman listesi, ÖĞE NO. bazlı, sadece GE070101)
TRACKING_BY_FIND_NO = {
    "GE070101": {
        # "Kritik Alt Montajlar" tablosu + "Ana Montaj Listesi" Seri İzleme ✅ (1, 5, 19)
        "1": "serial", "5": "serial", "19": "serial",
        "1.1": "lot", "1.5": "serial", "5.1": "lot", "5.33": "serial", "85": "serial", "9": "serial",
    },
}

# ---------------------------------------------------------------- Sertifika gereksinimleri (doküman)
CERT_RULES = [
    (re.compile(r"s355"), "EN 10204 3.1"),
    (re.compile(r"a36"), "Mill Certificate"),
    (re.compile(r"17-4\s*ph"), "AMS 5643"),
    (re.compile(r"4340"), "AMS 6414"),
]


def cert_for_material(material: str) -> str | None:
    k = key(material)
    for pat, cert in CERT_RULES:
        if pat.search(k):
            return cert
    return None
