"""Aşama 4 fonksiyonları: maliyet, iş emri, MRP, ECO, seri/lot, sevkiyat."""
import csv
import shutil

import pytest

from mbom import eco, serial, workorder
from mbom.bom import explode
from mbom.cost import rollup
from mbom.importer import import_ebom
from mbom.mrp import run_mrp
from mbom.sbom import shipping_list
from mbom.rules import WORK_CENTERS

P1 = "data/raw/GE070101_Sayfa1.csv"
P2 = "data/raw/GE070102_Sayfa1.csv"


@pytest.fixture
def loaded(conn, root):
    import_ebom(conn, str(root / P1), dry_run=False)
    import_ebom(conn, str(root / P2), dry_run=False)
    return conn


def full_params(conn, lot=1):
    codes = [r[0] for r in conn.execute("SELECT code FROM item WHERE make_buy<>'MAKE' OR make_buy IS NULL")]
    return {"lot_size": lot, "currency": "TRY",
            "work_center_hourly_rate": {wc: 60 for wc in WORK_CENTERS},
            "default_op_time_min": {"setup": 10, "run": 5},
            "subcontract_price_per_unit": {f"R{i:02d}": 2 for i in range(1, 14)},
            "purchase_price": {c: 1 for c in codes},
            "raw_material_price_per_uom": {c: 1 for c in codes}}


# ---------------------------------------------------------------- maliyet
def test_cost_rollup_hand_calculated(loaded):
    # SC11203100: RAW(1) + [Talaşlı, Giriş Kontrol, Son Kontrol] × (10+5 dk @60/saat = 15) + R07 alt yüklenici (2)
    r = rollup(loaded, "SC11203100", full_params(loaded))
    assert r["summary"]["complete"] and r["summary"]["total"] == pytest.approx(48)
    r10 = rollup(loaded, "SC11203100", full_params(loaded), lot_size=10)
    assert r10["summary"]["total"] == pytest.approx(1 + 3 * 6 + 2)


def test_cost_rollup_rolls_up_and_flags_missing(loaded):
    full = rollup(loaded, "GE070102", full_params(loaded), save=True)
    assert full["summary"]["complete"] and full["summary"]["total"] > 0
    pi = full["per_item"]
    # FA = çocukların toplamı × miktar + kendi işçiliği
    kids = explode(loaded, "GE070102", max_level=1)
    mat = sum(pi[k["child"]]["total"] * k["qty_per"] for k in kids)
    assert pi["GE070102"]["material"] == pytest.approx(mat)
    assert loaded.execute("SELECT COUNT(*) FROM cost_rollup").fetchone()[0] > 0
    empty = rollup(loaded, "GE070102", {"lot_size": 1})
    assert not empty["summary"]["complete"] and empty["missing"]


# ---------------------------------------------------------------- iş emri
def test_work_order_structure(loaded):
    wo = workorder.propose(loaded, "GE070101000800", qty=2)
    types = [s["type"] for s in wo["steps"]]
    assert types[0] == "Operasyon" and wo["steps"][0]["desc"].startswith("Op 10")
    n_sub = sum(1 for s in wo["steps"] if s["type"] == "Alt İş Emri")
    assert types[1:1 + n_sub] == ["Alt İş Emri"] * n_sub          # Op 1'den hemen sonra
    assert types[1 + n_sub:] == ["Kalite Kontrol"]                 # R05 -> Son Kontrol
    sub = {c["find_path"]: c for c in wo["children"]}
    assert sub["1.1"]["wo_no"].endswith("-1.1") and sub["1.1"]["qty"] == 2
    w11 = sub["1.1"]
    assert {c["find_path"]: c["qty"] for c in w11["children"]}["1.1.1"] == 8      # 4 × 2
    st = [s["type"] for s in w11["steps"]]
    assert st[0] == "Alt Yüklenici" and "Kalite Kontrol" in st                    # R04 kaynak dışarıda
    boya = [s for s in w11["steps"] if s["type"] == "Alt Yüklenici" and "R06" in s["desc"]]
    assert len(boya) == 1 and "Fırın" in boya[0]["desc"]                          # 4 boya op'u tek adım


def test_work_order_never_auto_approved_and_phantom(loaded):
    wo = workorder.propose(loaded, "GE070101000800", save=True)
    st = {r[0] for r in loaded.execute("SELECT status FROM work_order_draft")}
    assert st == {"Draft"}
    with pytest.raises(ValueError):
        workorder.approve(loaded, wo["wo_no"], None)
    workorder.approve(loaded, wo["wo_no"], "planlama")
    assert {r[0] for r in loaded.execute("SELECT status FROM work_order_draft")} == {"Approved"}
    # phantom: 1.1 iş emri almaz, çocukları ana iş emrine bağlanır
    loaded.execute("UPDATE item SET phantom_flag=1 WHERE code='GE070101003000'")
    wo2 = workorder.propose(loaded, "GE070101000800")
    paths = {c["find_path"] for c in wo2["children"]}
    assert "1.1" not in paths and "1.1.1" in paths


# ---------------------------------------------------------------- MRP
def test_mrp_netting(loaded):
    res = {r["code"]: r for r in run_mrp(loaded, [("GE070102", 60)], {"GE070102000400": 10})}
    assert res["GE070102"]["action"] == "MAKE" and res["GE070102"]["net"] == 60
    assert res["GE070102000400"]["net"] == 50                  # stok düşüldü
    assert res["GE070102020600"]["gross"] == 50                # PISTON SHAFT, net üst ihtiyaçtan
    assert res["SC22400700"]["action"] == "BUY" and res["SC22400700"]["net"] == 50
    assert res["GE070102028400-RAW"]["action"] == "BUY" and res["GE070102028400-RAW"]["net"] == 180
    assert res["KULLANIM_KILAVUZU-GE070102"]["net"] == 60      # SBOM
    assert res["SC22400700"]["note"].startswith("tedarikçi yok")
    assert res["RM-BORU-ID40x5-A36"]["gross"] == pytest.approx(180 * 0.7)


def test_mrp_shared_item_netted_once(loaded):
    # INDEKS PIN NUT 5 montajda; toplam brüt = EBOM toplamı, stok bir kez düşülür
    res = {r["code"]: r for r in run_mrp(loaded, [("GE070101", 1)], {"GE070101062400": 3})}
    r = res["GE070101062400"]
    assert r["gross"] == 4 + 3 + 3 + 2 + 1 and r["net"] == r["gross"] - 3


# ---------------------------------------------------------------- ECO + efektif tarih
def _modified(root, tmp_path):
    src = list(csv.reader(open(root / P1, encoding="utf-8")))
    h = src[0]
    for r in src[1:]:
        if r[0] == "1.1":
            r[h.index("Rev")] = "C"
        if r[0] == "1.1.1":
            r[h.index("MİKT.")] = "5"
    out = tmp_path / "GE070101_Sayfa1.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(src)
    shutil.copy(root / "data/raw/GE070101_Operasyonlar.csv", tmp_path)
    return out


def test_eco_flow_and_cutover(loaded, root, tmp_path):
    with pytest.raises(ValueError):
        eco.transition(loaded, "ECO-GE070101-001", "Released", "x")          # Draft -> Released yasak
    for st in ["Review", "Approved", "Released"]:
        eco.transition(loaded, "ECO-GE070101-001", st, "muh", effective_date="2026-12-10")
    assert {r[0] for r in loaded.execute(
        "SELECT h.status FROM bom_header h JOIN item i ON i.id=h.item_id WHERE i.code LIKE 'GE070101%' "
        "AND h.bom_type='MBOM'")} == {"Released"}

    res = import_ebom(loaded, str(_modified(root, tmp_path)), dry_run=False)
    assert res.eco_no == "ECO-GE070101-002"
    for st in ["Review", "Approved", "Released"]:
        eco.transition(loaded, res.eco_no, st, "muh", effective_date="2027-01-15")

    def q(as_of):
        return {r["child"]: r["qty_per"] for r in explode(loaded, "GE070101003000", as_of=as_of)}["GE070101031000"]
    assert q("2027-01-01") == 4          # eski revizyon B hâlâ geçerli
    assert q("2027-02-01") == 5          # yeni revizyon C
    # obsolete: açık iş emri varsa eski revizyon kapatılamaz
    loaded.execute("INSERT INTO work_order_draft(wo_no, item_id, revision, qty) "
                   "SELECT 'WO-TEST', id, 'B', 1 FROM item WHERE code='GE070101003000'")
    with pytest.raises(ValueError):
        eco.transition(loaded, res.eco_no, "Obsolete", "muh", effective_date="2027-02-01")
    loaded.execute("UPDATE work_order_draft SET status='Rejected' WHERE wo_no='WO-TEST'")
    eco.transition(loaded, res.eco_no, "Obsolete", "muh", effective_date="2027-02-01")
    st = dict(loaded.execute("SELECT h.revision, h.status FROM bom_header h JOIN item i ON i.id=h.item_id "
                             "WHERE i.code='GE070101003000' AND h.bom_type='MBOM'").fetchall())
    assert st == {"B": "Obsolete", "C": "Released"}
    assert len(eco.show(loaded, res.eco_no)["history"]) == 5


# ---------------------------------------------------------------- seri/lot
def test_serial_tracking(loaded):
    fa = serial.create(loaded, "GE070101", "VNC-0001")
    ah = serial.create(loaded, "GE070101001400")                 # 1.5 ARROWHEAD, seri
    lot = serial.create(loaded, "GE070101003000", "LOT-2612-01")  # 1.1, lot
    serial.install(loaded, fa, ah)
    serial.install(loaded, fa, lot)
    serial.attach_cert(loaded, lot, "EN 10204 3.1", "CERT-123", "ÇELİK A.Ş.")
    with pytest.raises(ValueError):
        serial.install(loaded, fa, ah)                            # aynı seri iki kez takılamaz
    with pytest.raises(ValueError):
        serial.create(loaded, "SC11203700")                       # izlenmeyen kalem
    other = serial.create(loaded, "GE070102")
    with pytest.raises(ValueError):
        serial.install(loaded, other, serial.create(loaded, "GE070101001400"))   # BOM'da olmayan
    t = serial.trace(loaded, fa)
    assert {c["code"] for c in t["components"]} == {"GE070101001400", "GE070101003000"}
    assert serial.trace(loaded, ah)["installed_in"] == [{"serial_no": "VNC-0001", "code": "GE070101"}]
    assert [c["certs"] for c in t["components"] if c["kind"] == "lot"][0][0]["cert_no"] == "CERT-123"


# ---------------------------------------------------------------- sevkiyat
def test_shipping_list(loaded):
    s = shipping_list(loaded, "GE070101", "VNC-0001", qty=1)
    assert [(l["line"], l["code"], l["qty"]) for l in s["lines"]][:5] == [
        (10, "GE070101", 1), (20, "SC11207600", 1), (30, "SC11204700", 1), (40, "SC11203800", 1), (50, "SC11203900", 2)]
    assert [l["line"] for l in s["lines"]] == [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    assert s["label"]["alias"] == "TB-VINÇ-001" and s["label"]["serial_no"] == "VNC-0001"
    assert any("ağırlık" in m for m in s["label"]["missing_fields"])
    s2 = shipping_list(loaded, "GE070102", qty=60)
    assert s2["lines"][1]["qty"] == 60 and "seri no" in s2["label"]["missing_fields"]
