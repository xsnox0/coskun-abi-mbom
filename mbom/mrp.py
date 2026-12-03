"""Basit MRP: brüt ihtiyaç → stok düş → net ihtiyaç → öneri (BUY/MAKE).

Düşük seviye kodu (LLC) sırasıyla netleştirir; aynı kalem farklı seviyelerde geçse bile stok bir kez düşülür.
SBOM (aksesuar/DOC/PKG) ihtiyaçları da talebe eklenir. Öneriler TASLAKTIR, sipariş açılmaz.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from .bom import explode


def load_stock(path: str) -> dict[str, float]:
    with Path(path).open(encoding="utf-8-sig") as f:
        return {r["code"].strip(): float(r["qty"]) for r in csv.DictReader(f)}


def action_for(item) -> str:
    if item["make_buy"] == "BUY" or item["item_type"] in ("COTS", "STD", "RM", "DOC", "PKG"):
        return "BUY"
    return "MAKE"


def run_mrp(conn, demand: list[tuple[str, float]], stock: dict[str, float], as_of: str | None = None,
            include_sbom: bool = True) -> list[dict]:
    # LLC
    llc: dict[str, int] = defaultdict(int)
    for code, _ in demand:
        llc[code] = max(llc[code], 0)
        for r in explode(conn, code, as_of=as_of):
            llc[r["child"]] = max(llc[r["child"]], r["level"])
        if include_sbom:
            for r in explode(conn, code, as_of=as_of, bom_type="SBOM"):
                llc[r["child"]] = max(llc[r["child"]], 1)

    gross: dict[str, float] = defaultdict(float)
    for code, q in demand:
        gross[code] += q
        if include_sbom:
            for r in explode(conn, code, qty=q, as_of=as_of, bom_type="SBOM"):
                gross[r["child"]] += r["ext_qty"]

    out = []
    for code in sorted(llc, key=lambda c: (llc[c], c)):
        it = conn.execute("SELECT * FROM item WHERE code=?", (code,)).fetchone()
        g = gross.get(code, 0.0)
        on_hand = stock.get(code, 0.0)
        net = max(0.0, g - on_hand)
        act = action_for(it)
        if act == "MAKE" and net > 0:
            for r in explode(conn, code, qty=net, as_of=as_of, max_level=1):
                gross[r["child"]] += r["ext_qty"]
        notes = []
        if act == "BUY" and net > 0 and not it["supplier"]:
            notes.append("tedarikçi yok")
        if act == "BUY" and net > 0 and it["lead_time_days"] is None:
            notes.append("tedarik süresi yok")
        out.append({"llc": llc[code], "code": code, "description": it["description"], "item_type": it["item_type"],
                    "action": act, "gross": round(g, 6), "stock": on_hand, "net": round(net, 6), "uom": it["uom"],
                    "supplier": it["supplier"] or "", "lead_time_days": it["lead_time_days"] or "",
                    "note": "; ".join(notes)})
    return out
