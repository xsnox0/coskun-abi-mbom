"""SBOM'dan sevkiyat listesi ve etiket verisi."""
from __future__ import annotations

from datetime import date

from .bom import explode


def shipping_list(conn, code: str, serial_no: str | None = None, qty: float = 1) -> dict:
    fa = conn.execute("SELECT * FROM item WHERE code=?", (code,)).fetchone()
    if fa is None:
        raise ValueError(f"{code} yok")
    lines = [{"line": 10, "code": code, "description": fa["description"], "qty": qty, "type": fa["item_type"],
              "note": "Seri no izlenir" if fa["serial_tracking"] == "serial" else ""}]
    for r in explode(conn, code, qty=qty, bom_type="SBOM"):
        note = conn.execute("SELECT note FROM bom_line l JOIN bom_header h ON h.id=l.header_id JOIN item i "
                            "ON i.id=h.item_id JOIN item c ON c.id=l.child_id WHERE i.code=? AND c.code=? "
                            "AND h.bom_type='SBOM'", (code, r["child"])).fetchone()
        lines.append({"line": int(r["find_no"]), "code": r["child"], "description": r["description"],
                      "qty": r["ext_qty"], "type": r["item_type"], "note": (note[0] if note else "") or ""})
    missing = []
    if fa["serial_tracking"] == "serial" and not serial_no:
        missing.append("seri no")
    if fa["weight"] is None:
        missing.append("ağırlık (EBOM'da ürün ağırlığı yok)")
    missing.append("boyut (EBOM'da yok)")
    alias = (fa["notes"] or "").replace("Doküman SBOM kodu: ", "") or None
    label = {"product_code": code, "product_name": fa["description"], "alias": alias, "revision": fa["revision"],
             "serial_no": serial_no, "weight": fa["weight"], "dimensions": None, "date": date.today().isoformat(),
             "missing_fields": missing}
    return {"lines": lines, "label": label}
