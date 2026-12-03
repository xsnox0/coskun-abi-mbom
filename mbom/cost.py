"""Maliyet roll-up (RM → SA → FA). Tüm fiyat, süre ve ücretler parametrik (config/cost_params.json).

Eksik veri 0 sayılmaz, ayrıca listelenir. Sonuçtaki toplam bu yüzden "bilinen kısmın toplamı"dır ve
`complete=False` ile işaretlenir.
"""
from __future__ import annotations

import json
from pathlib import Path

from .bom import explode


def load_params(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _routing_ops(conn, code):
    return conn.execute(
        "SELECT ro.* FROM routing_operation ro JOIN routing r ON r.id = ro.routing_id JOIN item i ON i.id = r.item_id "
        "WHERE i.code = ? AND r.revision = i.revision ORDER BY ro.op_no", (code,)).fetchall()


def rollup(conn, code: str, params: dict, lot_size: float | None = None, save: bool = False) -> dict:
    lot = lot_size or params.get("lot_size") or 1
    rates = params.get("work_center_hourly_rate", {})
    sub_prices = params.get("subcontract_price_per_unit", {})
    pp = params.get("purchase_price", {})
    rmp = params.get("raw_material_price_per_uom", {})
    dflt = params.get("default_op_time_min", {})
    memo: dict[str, dict] = {}
    missing: list[str] = []

    def item(c):
        return conn.execute("SELECT * FROM item WHERE code=?", (c,)).fetchone()

    def cost(c: str) -> dict:
        if c in memo:
            return memo[c]
        it = item(c)
        res = {"material": 0.0, "labor": 0.0, "subcontract": 0.0, "complete": True}
        if it["make_buy"] != "MAKE":
            price = (rmp if it["item_type"] == "RM" else pp).get(c, it["purchase_price"])
            if price is None:
                res["complete"] = False
                missing.append(f"{c}: alış fiyatı yok")
            else:
                res["material"] = float(price)
        else:
            for ln in explode(conn, c, max_level=1):
                ch = cost(ln["child"])
                res["material"] += (ch["material"] + ch["labor"] + ch["subcontract"]) * ln["qty_per"]
                res["complete"] &= ch["complete"]
            if not it["phantom_flag"]:
                done_routes = set()
                for op in _routing_ops(conn, c):
                    if op["is_subcontract"]:
                        rc = op["route_code"]
                        if rc in done_routes:
                            continue
                        done_routes.add(rc)
                        price = sub_prices.get(f"{c}|{rc}", sub_prices.get(rc))
                        if price is None:
                            res["complete"] = False
                            missing.append(f"{c}: alt yüklenici fiyatı yok ({rc})")
                        else:
                            res["subcontract"] += float(price)
                        continue
                    setup = op["setup_min"] if op["setup_min"] is not None else dflt.get("setup")
                    run = op["run_min"] if op["run_min"] is not None else dflt.get("run")
                    rate = rates.get(op["work_center"])
                    if setup is None or run is None or rate is None:
                        res["complete"] = False
                        what = [n for n, v in (("setup", setup), ("run", run), ("saat ücreti", rate)) if v is None]
                        missing.append(f"{c}: op {op['op_no']} {op['operation']} @ {op['work_center']}: {', '.join(what)} yok")
                        continue
                    res["labor"] += (setup / lot + run) / 60.0 * rate
        res["total"] = res["material"] + res["labor"] + res["subcontract"]
        memo[c] = res
        if save and it["make_buy"] == "MAKE":
            conn.execute("INSERT INTO cost_rollup(item_id, revision, lot_size, material_cost, labor_cost, "
                         "subcontract_cost, total_cost, missing_data) VALUES (?,?,?,?,?,?,?,?)",
                         (it["id"], it["revision"], lot, res["material"], res["labor"], res["subcontract"],
                          res["total"], json.dumps([m for m in missing if m.startswith(c + ":")], ensure_ascii=False)))
        return res

    top = cost(code)
    if save:
        conn.commit()
    return {"summary": {"item": code, "lot_size": lot, "currency": params.get("currency"),
                        **{k: round(v, 4) if isinstance(v, float) else v for k, v in top.items()},
                        "missing_count": len(set(missing))},
            "missing": sorted(set(missing)), "per_item": memo}
