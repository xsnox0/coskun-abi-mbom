import pytest

from mbom import db
from mbom.bom import explode, where_used, add_line, CycleError, find_cycles


def mk_item(conn, code, t="SA", mb="MAKE"):
    return conn.execute("INSERT INTO item(code, description, item_type, make_buy) VALUES (?,?,?,?)",
                        (code, code, t, mb)).lastrowid


def mk_hdr(conn, item_id, rev="A", status="Draft", eff_from=None, eff_to=None):
    return conn.execute("INSERT INTO bom_header(item_id, revision, bom_type, status, effective_from, effective_to) "
                        "VALUES (?,?,?,?,?,?)", (item_id, rev, "MBOM", status, eff_from, eff_to)).lastrowid


def test_migrations_up_down_roundtrip(tmp_path):
    c = db.connect(str(tmp_path / "m.db"))
    assert db.migrate_up(c) == ["0001_core", "0002_bom", "0003_eco_cost_trace"]
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for t in ["item", "bom_header", "bom_line", "routing", "routing_operation", "work_center", "operation_master",
              "eco", "eco_line", "alt_item", "cost_rollup", "serial_master", "serial_component", "material_cert"]:
        assert t in tables
    assert db.migrate_down(c, steps=0) == ["0003_eco_cost_trace", "0002_bom", "0001_core"]
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert tables == {"schema_migrations"}
    assert db.migrate_up(c)  # tekrar kurulabilir


def test_connect_refuses_remote_url():
    with pytest.raises(SystemExit):
        db.connect("postgresql://prod-erp/db")


@pytest.fixture
def tree(conn):
    fa, sa, p1, rm, cots = (mk_item(conn, c) for c in ["FA", "SA1", "P1", "RM1", "C1"])
    h_fa, h_sa, h_p1 = mk_hdr(conn, fa), mk_hdr(conn, sa), mk_hdr(conn, p1)
    add_line(conn, h_fa, sa, 2, "1", 1)
    add_line(conn, h_fa, cots, 4, "2", 2)
    add_line(conn, h_sa, p1, 3, "1.1", 1)
    add_line(conn, h_sa, cots, 1, "1.2", 2)
    add_line(conn, h_p1, rm, 0.9, "1.1.1", 1)
    return conn


def test_explode_extends_quantities(tree):
    rows = explode(tree, "FA", qty=10)
    got = [(r["level"], r["child"], r["ext_qty"]) for r in rows]
    assert got == [(1, "SA1", 20), (2, "P1", 60), (3, "RM1", pytest.approx(54)), (2, "C1", 20), (1, "C1", 40)]
    assert [r["child"] for r in explode(tree, "FA", max_level=1)] == ["SA1", "C1"]


def test_where_used(tree):
    rows = where_used(tree, "C1")
    assert {(r["level"], r["parent"]) for r in rows} == {(1, "FA"), (1, "SA1"), (2, "FA")}
    assert [r["parent"] for r in where_used(tree, "RM1")] == ["P1", "SA1", "FA"]


def test_cycle_rejected(tree):
    p1 = tree.execute("SELECT id FROM item WHERE code='P1'").fetchone()[0]
    fa = tree.execute("SELECT id FROM item WHERE code='FA'").fetchone()[0]
    h_p1 = tree.execute("SELECT id FROM bom_header WHERE item_id=?", (p1,)).fetchone()[0]
    with pytest.raises(CycleError):
        add_line(tree, h_p1, fa, 1, "x", 2)        # FA -> SA1 -> P1 -> FA
    with pytest.raises(CycleError):
        add_line(tree, h_p1, p1, 1, "x", 3)        # kendi kendine
    assert find_cycles(tree) == []


def test_cycle_detected_if_inserted_directly(tree):
    # doğrudan SQL ile (kontrol atlanarak) döngü yazılırsa explode ve tarama yakalar
    p1 = tree.execute("SELECT id FROM item WHERE code='P1'").fetchone()[0]
    fa = tree.execute("SELECT id FROM item WHERE code='FA'").fetchone()[0]
    h_p1 = tree.execute("SELECT id FROM bom_header WHERE item_id=?", (p1,)).fetchone()[0]
    tree.execute("INSERT INTO bom_line(header_id, child_id, qty, line_order) VALUES (?,?,1,9)", (h_p1, fa))
    with pytest.raises(CycleError):
        explode(tree, "FA")
    assert "FA" in find_cycles(tree)


def test_effectivity_selects_revision(conn):
    fa, a, b = mk_item(conn, "FA"), mk_item(conn, "OLD"), mk_item(conn, "NEW")
    h1 = mk_hdr(conn, fa, "A", "Released", "2026-01-01", "2027-01-01")
    h2 = mk_hdr(conn, fa, "B", "Released", "2027-01-01", None)
    add_line(conn, h1, a, 1, "1", 1)
    add_line(conn, h2, b, 1, "1", 1)
    assert [r["child"] for r in explode(conn, "FA", as_of="2026-06-01")] == ["OLD"]
    assert [r["child"] for r in explode(conn, "FA", as_of="2027-02-01")] == ["NEW"]
    assert [r["child"] for r in explode(conn, "FA")] == ["NEW"]
