"""Seri/lot izleme: FA ve kritik SA'lar (item.serial_tracking = serial/lot)."""
from __future__ import annotations

from datetime import date

from .bom import explode


def create(conn, code: str, serial_no: str | None = None, wo_no: str | None = None) -> str:
    it = conn.execute("SELECT * FROM item WHERE code=?", (code,)).fetchone()
    if it is None:
        raise ValueError(f"{code} yok")
    if it["serial_tracking"] == "none":
        raise ValueError(f"{code} seri/lot izlenen kalem değil")
    if not serial_no:
        prefix = f"{code}-{date.today():%y%m}-"
        n = conn.execute("SELECT COUNT(*) FROM serial_master WHERE item_id=? AND serial_no LIKE ?",
                         (it["id"], prefix + "%")).fetchone()[0] + 1
        serial_no = f"{prefix}{n:04d}"
    conn.execute("INSERT INTO serial_master(item_id, serial_no, kind, revision, work_order_no) VALUES (?,?,?,?,?)",
                 (it["id"], serial_no, it["serial_tracking"], it["revision"], wo_no))
    conn.commit()
    return serial_no


def _get(conn, serial_no):
    r = conn.execute("SELECT s.*, i.code FROM serial_master s JOIN item i ON i.id=s.item_id WHERE serial_no=?",
                     (serial_no,)).fetchone()
    if r is None:
        raise ValueError(f"Seri/lot {serial_no} yok")
    return r


def install(conn, parent_serial: str, child_serial: str, qty: float = 1) -> None:
    p, c = _get(conn, parent_serial), _get(conn, child_serial)
    if c["code"] not in {r["child"] for r in explode(conn, p["code"])}:
        raise ValueError(f"{c['code']}, {p['code']} BOM'unda yok")
    if c["kind"] == "serial" and conn.execute("SELECT 1 FROM serial_component WHERE child_serial_id=?",
                                              (c["id"],)).fetchone():
        raise ValueError(f"{child_serial} zaten başka bir montajda takılı")
    conn.execute("INSERT INTO serial_component(parent_serial_id, child_serial_id, qty) VALUES (?,?,?)",
                 (p["id"], c["id"], qty))
    conn.commit()


def trace(conn, serial_no: str) -> dict:
    s = _get(conn, serial_no)

    def down(sid):
        return [{"serial_no": r["serial_no"], "code": r["code"], "kind": r["kind"], "qty": r["qty"],
                 "certs": [dict(x) for x in conn.execute(
                     "SELECT cert_type, cert_no FROM material_cert WHERE lot_serial_id=?", (r["id"],))],
                 "components": down(r["id"])}
                for r in conn.execute("SELECT s.*, i.code, sc.qty FROM serial_component sc JOIN serial_master s "
                                      "ON s.id=sc.child_serial_id JOIN item i ON i.id=s.item_id "
                                      "WHERE sc.parent_serial_id=?", (sid,))]

    up, cur = [], s["id"]
    while True:
        r = conn.execute("SELECT s.serial_no, s.id, i.code FROM serial_component sc JOIN serial_master s "
                         "ON s.id=sc.parent_serial_id JOIN item i ON i.id=s.item_id WHERE sc.child_serial_id=?",
                         (cur,)).fetchone()
        if r is None:
            break
        up.append({"serial_no": r["serial_no"], "code": r["code"]})
        cur = r["id"]
    return {"serial_no": serial_no, "code": s["code"], "kind": s["kind"], "revision": s["revision"],
            "installed_in": up, "components": down(s["id"])}


def attach_cert(conn, lot_serial: str, cert_type: str, cert_no: str, supplier: str | None = None) -> None:
    s = _get(conn, lot_serial)
    conn.execute("INSERT INTO material_cert(item_id, cert_type, required, lot_serial_id, cert_no, supplier, received_at) "
                 "VALUES (?,?,1,?,?,?,date('now'))", (s["item_id"], cert_type, s["id"], cert_no, supplier))
    conn.commit()
