"""İş emri TASLAĞI üretimi. Servis iş emrini asla kendisi oluşturup ERP'ye kaydetmez.

Yapı: ana iş emri (istenen kalem) altında, BOM'daki her MAKE çocuk için bağlı alt iş emri (ÖĞE NO. ile:
WO-…-1.1, WO-…-1.2 …). Rota adımları: Op 1 → [alt iş emirleri] → kalan op'lar. Kalite op'ları "Kalite Kontrol",
art arda gelen alt yüklenici op'ları tek bir "Alt Yüklenici" adımı olarak eklenir. Phantom kalem iş emri almaz;
çocukları bir üst iş emrine bağlanır.
"""
from __future__ import annotations

from .bom import explode
from .cost import _routing_ops
from .rules import ROUTES


def _steps(conn, code: str, children: list[dict]) -> list[dict]:
    ops = _routing_ops(conn, code)
    steps: list[dict] = []
    child_steps = [{"type": "Alt İş Emri", "desc": f"{c['wo_no']} {c['code']} ×{c['qty']:g}", "wc": None,
                    "child": c} for c in children]
    if not ops:
        return child_steps
    i = 0
    while i < len(ops):
        op = ops[i]
        if op["is_subcontract"]:
            rc, names = op["route_code"], []
            while i < len(ops) and ops[i]["is_subcontract"] and ops[i]["route_code"] == rc:
                names.append(ops[i]["operation"])
                i += 1
            rname = ROUTES.get(rc, {}).get("name", rc or "")
            steps.append({"type": "Alt Yüklenici", "desc": f"{rc} {rname}: " + ", ".join(names),
                          "wc": op["work_center"], "child": None})
        else:
            steps.append({"type": "Kalite Kontrol" if op["is_inspection"] else "Operasyon",
                          "desc": f"Op {op['op_no']} {op['operation']}", "wc": op["work_center"], "child": None})
            i += 1
        if len(steps) == 1:
            steps += child_steps          # alt iş emirleri Op 1'den hemen sonra
    return steps


def propose(conn, code: str, qty: float = 1.0, save: bool = False, user: str | None = None) -> dict:
    n = conn.execute("SELECT COUNT(*) FROM work_order_draft WHERE parent_wo_id IS NULL AND wo_no LIKE ?",
                     (f"WO-{code}-%",)).fetchone()[0] + 1
    root_no = f"WO-{code}-{n:04d}"

    def item(c):
        return conn.execute("SELECT * FROM item WHERE code=?", (c,)).fetchone()

    def make_children(parent_code: str, parent_qty: float, prefix: str) -> tuple[list[dict], list[dict]]:
        subs, mats = [], []
        for ln in explode(conn, parent_code, max_level=1):
            q = parent_qty * ln["qty_per"]
            if ln["make_buy"] == "MAKE" and ln["phantom_flag"]:
                s2, m2 = make_children(ln["child"], q, prefix)        # phantom: iş emri yok, içi yukarı bağlanır
                subs += s2
                mats += m2
            elif ln["make_buy"] == "MAKE":
                subs.append(build(ln["child"], q, f"{root_no}-{ln['find_no']}", ln["find_no"]))
            else:
                mats.append({"code": ln["child"], "qty": q, "uom": ln["uom"], "type": ln["item_type"]})
        return subs, mats

    def build(c: str, q: float, wo_no: str, find_path: str | None) -> dict:
        it = item(c)
        subs, mats = make_children(c, q, wo_no)
        wo = {"wo_no": wo_no, "code": c, "description": it["description"], "revision": it["revision"],
              "qty": q, "find_path": find_path, "children": subs, "materials": mats}
        wo["steps"] = _steps(conn, c, subs)
        return wo

    wo = build(code, qty, root_no, None)
    if save:
        _save(conn, wo, None)
        conn.commit()
    return wo


def _save(conn, wo: dict, parent_id: int | None) -> int:
    iid = conn.execute("SELECT id FROM item WHERE code=?", (wo["code"],)).fetchone()[0]
    wid = conn.execute("INSERT INTO work_order_draft(wo_no, parent_wo_id, item_id, revision, qty, find_path, status) "
                       "VALUES (?,?,?,?,?,?,'Draft')",
                       (wo["wo_no"], parent_id, iid, wo["revision"], wo["qty"], wo["find_path"])).lastrowid
    child_ids = {c["wo_no"]: _save(conn, c, wid) for c in wo["children"]}
    for seq, s in enumerate(wo["steps"], start=1):
        conn.execute("INSERT INTO work_order_step(wo_id, seq, step_type, description, work_center, child_wo_id) "
                     "VALUES (?,?,?,?,?,?)", (wid, seq, s["type"], s["desc"], s["wc"],
                                              child_ids.get(s["child"]["wo_no"]) if s["child"] else None))
    return wid


def approve(conn, wo_no: str, user: str | None) -> None:
    """Kullanıcı onayı (son adım). Ana iş emri ve tüm alt iş emirleri birlikte onaylanır."""
    if not user:
        raise ValueError("Onay için kullanıcı adı zorunlu (--user)")
    row = conn.execute("SELECT id, status FROM work_order_draft WHERE wo_no=?", (wo_no,)).fetchone()
    if row is None:
        raise ValueError(f"{wo_no} bulunamadı")
    if row["status"] != "Draft":
        raise ValueError(f"{wo_no} durumu {row['status']}, yalnızca Draft onaylanabilir")
    conn.execute("""WITH RECURSIVE t(id) AS (SELECT ? UNION ALL SELECT w.id FROM work_order_draft w JOIN t ON w.parent_wo_id=t.id)
                    UPDATE work_order_draft SET status='Approved', approved_by=?, approved_at=datetime('now')
                    WHERE id IN (SELECT id FROM t)""", (row["id"], user))
    conn.commit()


def render(wo: dict, indent: int = 0) -> str:
    pad = "  " * indent
    out = [f"{pad}{wo['wo_no']}  {wo['code']} rev {wo['revision']}  {wo['description'][:40]}  ×{wo['qty']:g}  [Draft]"]
    for i, s in enumerate(wo["steps"], 1):
        if s["child"]:
            out.append(f"{pad}  {i:>2}. {s['type']}:")
            out.append(render(s["child"], indent + 3))
        else:
            out.append(f"{pad}  {i:>2}. {s['type']:<14} {s['desc']}" + (f"  @{s['wc']}" if s["wc"] else ""))
    if wo["materials"]:
        out.append(f"{pad}  Malzeme: " + ", ".join(f"{m['code']}×{m['qty']:g}" for m in wo["materials"][:8])
                   + (f" … (+{len(wo['materials']) - 8})" if len(wo["materials"]) > 8 else ""))
    return "\n".join(out)
