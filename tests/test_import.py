"""İki ürünün gerçek EBOM verisiyle entegrasyon testleri."""
import csv
import shutil

import pytest

from mbom.bom import explode, find_cycles, where_used
from mbom.ebom import read_raw, parse, build_tree, walk, assign_codes
from mbom.importer import import_ebom

P1 = "data/raw/GE070101_Sayfa1.csv"
P2 = "data/raw/GE070102_Sayfa1.csv"


@pytest.fixture
def loaded(conn, root):
    r1 = import_ebom(conn, str(root / P1), dry_run=False)
    r2 = import_ebom(conn, str(root / P2), dry_run=False)
    return conn, r1, r2


def count(conn, t):
    return conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]


def test_dry_run_writes_nothing(conn, root):
    res = import_ebom(conn, str(root / P1), dry_run=True)
    assert res.count("ITEM", "EKLE") > 400 and res.count("BOM", "EKLE") > 60
    for t in ["item", "bom_header", "bom_line", "routing", "eco", "work_center", "operation_master", "import_run"]:
        assert count(conn, t) == 0, t


def ebom_expected(root, path, skip_find_prefixes):
    rows = parse(read_raw(str(root / path))[0])
    roots, _ = build_tree(rows)
    assign_codes(rows, "x")
    out = {}
    for r in walk(roots):
        if any(r.find_no == p or r.find_no.startswith(p + ".") for p in skip_find_prefixes):
            continue
        out[r.find_no] = r.total_qty
    return out


@pytest.mark.parametrize("product,path,mult,skip", [
    # 5.33 döngü (alt ağaç atlanır), 9.x satın alınan kalemin altı, 45-48 SBOM'a taşınan aksesuarlar
    ("GE070101", P1, 1, ["5.33", "9.1", "9.2", "45", "46", "47", "48"]),
    # 18.1-18.3: EBOM'daki Toplam Adet hatalı (60 yazılmış, 180 olmalı) -> ayrı testte
    ("GE070102", P2, 60, ["18.1", "18.2", "18.3"]),
])
def test_total_quantity_matches_ebom(loaded, root, product, path, mult, skip):
    conn = loaded[0]
    exp = ebom_expected(root, path, skip)
    got = {r["find_no"]: r["ext_qty"] for r in explode(conn, product, qty=mult)
           if r["find_no"] and not r["find_no"].endswith((".RM", ".RAW"))
           and not any(r["find_no"] == p or r["find_no"].startswith(p + ".") for p in skip)}
    assert set(got) == set(exp)
    bad = {k: (got[k], exp[k]) for k in exp if abs(got[k] - exp[k]) > 1e-9}
    assert bad == {}


def test_tripod_wrong_totals_are_reported_and_corrected(loaded):
    conn, _, r2 = loaded
    flagged = {i.find_no for i in r2.issues if i.issue_type == "TOPLAM_ADET_TUTARSIZ"}
    assert flagged == {"18.1", "18.2", "18.3"}
    got = {r["find_no"]: r["ext_qty"] for r in explode(conn, "GE070102", qty=60)}
    assert got["18.1"] == got["18.2"] == got["18.3"] == 180


def test_cots_raw_split(loaded):
    conn = loaded[0]
    raws = conn.execute("SELECT code FROM item WHERE code LIKE '%-RAW'").fetchall()
    assert len(raws) == 18          # 17 Vinç + 1 Tripod
    row = conn.execute("SELECT item_type, make_buy FROM item WHERE code='SC11203100'").fetchone()
    assert tuple(row) == ("SA", "MAKE")
    raw = conn.execute("SELECT item_type, make_buy, supplier, supplier_pn FROM item WHERE code='SC11203100-RAW'").fetchone()
    assert tuple(raw) == ("COTS", "BUY", "ÇAYIROVA", "124500")
    sub = explode(conn, "SC11203100")
    assert [(r["child"], r["qty_per"]) for r in sub] == [("SC11203100-RAW", 1)]
    chain = conn.execute("SELECT route_chain FROM routing r JOIN item i ON i.id=r.item_id WHERE i.code='SC11203100'").fetchone()[0]
    assert chain == "R01>R07"       # talaşlı + çinko kaplama
    for code in ["SC11201700", "SC11202500", "SC11204500", "SC11202100"]:   # dokümandaki örnekler
        assert conn.execute("SELECT 1 FROM item WHERE code=?", (code + "-RAW",)).fetchone()


def test_routes_from_matrix(loaded):
    conn = loaded[0]
    q = "SELECT route_chain FROM routing r JOIN item i ON i.id=r.item_id WHERE i.code=?"
    assert conn.execute(q, ("GE070101003000",)).fetchone()[0] == "R04>R06"      # kaynaklı + boya
    assert conn.execute(q, ("GE070101032000",)).fetchone()[0] == "R02>R03"      # lazer + büküm
    ops = conn.execute("SELECT operation, is_inspection, is_subcontract FROM routing_operation ro JOIN routing r "
                       "ON r.id=ro.routing_id JOIN item i ON i.id=r.item_id WHERE i.code='GE070101003000' ORDER BY op_no").fetchall()
    assert [o[0] for o in ops] == ["Kaynaklı Montaj", "Giriş Kontrol", "Yüzey Hazırlık", "Epoksi Astar",
                                   "Elektrostatik Toz Boya", "Fırın", "Giriş Kontrol", "Son Kontrol"]


def test_cycle_rows_rejected(loaded):
    conn, r1, _ = loaded
    assert find_cycles(conn) == []
    assert any(i.issue_type == "DONGU" and i.find_no == "5.33" for i in r1.issues)
    # MAST'ın altında MAST yok
    assert "GE070101000200" not in [r["child"] for r in explode(conn, "GE070101000200")]


def test_idempotent_reimport(loaded, root):
    conn = loaded[0]
    before = {t: count(conn, t) for t in ["item", "bom_header", "bom_line", "routing", "routing_operation",
                                          "eco", "material_cert"]}
    for p in (P1, P2):
        res = import_ebom(conn, str(root / p), dry_run=False)
        assert not res.has_writes(), [c for c in res.changes if c.action in ("EKLE", "DEGISTIR", "YENI_REV")][:5]
        assert res.eco_no is None
    assert before == {t: count(conn, t) for t in before}


def _write_modified(root, tmp_path, fn, **changes):
    src = list(csv.reader(open(root / P1, encoding="utf-8")))
    h = src[0]
    for r in src[1:]:
        if r[0] == fn:
            for col, val in changes.items():
                r[h.index(col)] = val
    out = tmp_path / "GE070101_Sayfa1.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(src)
    shutil.copy(root / "data/raw/GE070101_Operasyonlar.csv", tmp_path / "GE070101_Operasyonlar.csv")
    return out


def test_revision_change_opens_new_rev_and_eco(loaded, root, tmp_path):
    conn = loaded[0]
    # 1.1 BALANCE BOOM WELDING BODY: rev B -> C
    src = _write_modified(root, tmp_path, "1.1", Rev="C")
    res = import_ebom(conn, str(src), dry_run=False)
    assert [c.code for c in res.changes if c.action == "YENI_REV"] == ["GE070101003000", "GE070101003000"]  # ITEM + BOM
    assert res.eco_no == "ECO-GE070101-002"
    revs = conn.execute("SELECT h.revision, h.status FROM bom_header h JOIN item i ON i.id=h.item_id "
                        "WHERE i.code='GE070101003000' AND bom_type='MBOM' ORDER BY h.revision").fetchall()
    assert [tuple(r) for r in revs] == [("B", "Draft"), ("C", "Draft")]
    line = conn.execute("SELECT old_revision, new_revision FROM eco_line l JOIN eco e ON e.id=l.eco_id "
                        "WHERE e.eco_no='ECO-GE070101-002'").fetchone()
    assert tuple(line) == ("B", "C")
    # tekrar çalıştırma yeni kayıt üretmez
    assert not import_ebom(conn, str(src), dry_run=False).has_writes()


def test_released_bom_content_change_is_conflict(loaded, root, tmp_path):
    conn = loaded[0]
    conn.execute("UPDATE bom_header SET status='Released'")
    src = _write_modified(root, tmp_path, "1.1.1", **{"MİKT.": "5"})   # rev değişmeden miktar değişti
    res = import_ebom(conn, str(src), dry_run=False)
    conf = [c for c in res.changes if c.category == "BOM" and c.action == "CAKISMA"]
    assert [c.code for c in conf] == ["GE070101003000"]
    assert not res.has_writes()


def test_where_used_shared_part(loaded):
    conn = loaded[0]
    parents = {r["parent"] for r in where_used(conn, "GE070101062400") if r["level"] == 1}
    assert len(parents) == 5      # INDEKS PIN NUT 5 farklı montajda


def test_sbom_and_accessories(loaded):
    conn = loaded[0]
    sb = explode(conn, "GE070101", bom_type="SBOM")
    assert [(r["find_no"], r["child"], r["qty_per"]) for r in sb][:4] == [
        ("20", "SC11207600", 1), ("30", "SC11204700", 1), ("40", "SC11203800", 1), ("50", "SC11203900", 2)]
    assert {r["item_type"] for r in sb} == {"COTS", "DOC", "PKG"}
    mb = {r["child"] for r in explode(conn, "GE070101")}
    assert "SC11207600" not in mb      # aksesuar MBOM'da değil


def test_serial_tracking_assigned(loaded):
    conn = loaded[0]
    st = dict(conn.execute("SELECT code, serial_tracking FROM item WHERE serial_tracking<>'none'").fetchall())
    assert st["GE070101"] == "serial" and st["GE070102"] == "serial"
    assert st["GE070101001400"] == "serial"     # 1.5 ARROWHEAD
    assert st["GE070101003000"] == "lot"        # 1.1
    assert st["VK50-VH-A"] == "serial"          # 9 SCREW JACK


def test_xlsx_source_equivalent_to_csv(conn, root, tmp_path):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sayfa1"
    for r in csv.reader(open(root / P2, encoding="utf-8")):
        ws.append([int(x) if x.isdigit() else x for x in r])     # Excel sayıları sayı olarak tutar
    x = tmp_path / "GE070102.xlsx"
    wb.save(x)
    a = import_ebom(conn, str(x), dry_run=True)
    b = import_ebom(conn, str(root / P2), dry_run=True)
    key = lambda res: sorted((c.category, c.action, c.code) for c in res.changes if c.category != "SEED")  # noqa: E731
    assert key(a) == key(b)
