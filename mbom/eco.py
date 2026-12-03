"""ECO akışı: Draft → Review → Approved → Released (→ Obsolete), efektif tarihli revizyon geçişi.

Cut-over: ECO Released olunca yeni başlıklar `effective_from = tarih` ile Released olur. Eski başlıkların
`effective_to = tarih` olur ama Released kalır, yani iki revizyon birlikte yaşar ve tarih ile ayrılır.
`obsolete` adımı, efektif tarihi geçmiş ve açık iş emri taslağı kalmamış eski başlıkları Obsolete yapar.
Böylece devam eden üretim eski revizyonla biter.
"""
from __future__ import annotations

from datetime import date

FLOW = {"Draft": {"Review"}, "Review": {"Approved", "Draft"}, "Approved": {"Released", "Draft"},
        "Released": {"Obsolete"}}


def list_ecos(conn):
    return conn.execute("SELECT e.*, (SELECT COUNT(*) FROM eco_line l WHERE l.eco_id=e.id) AS lines FROM eco e "
                        "ORDER BY e.id").fetchall()


def show(conn, eco_no):
    e = conn.execute("SELECT * FROM eco WHERE eco_no=?", (eco_no,)).fetchone()
    lines = conn.execute("SELECT i.code, l.old_revision, l.new_revision, l.change_summary FROM eco_line l "
                         "JOIN item i ON i.id=l.item_id WHERE l.eco_id=?", (e["id"],)).fetchall()
    hist = conn.execute("SELECT from_status, to_status, by_user, at FROM eco_history WHERE eco_id=? ORDER BY id",
                        (e["id"],)).fetchall()
    return {"eco": dict(e), "lines": [dict(x) for x in lines], "history": [dict(x) for x in hist]}


def transition(conn, eco_no: str, to: str, user: str | None, effective_date: str | None = None) -> None:
    if not user:
        raise ValueError("ECO geçişi için kullanıcı adı zorunlu (--user)")
    e = conn.execute("SELECT * FROM eco WHERE eco_no=?", (eco_no,)).fetchone()
    if e is None:
        raise ValueError(f"{eco_no} yok")
    if to not in FLOW.get(e["status"], set()):
        raise ValueError(f"Geçersiz geçiş: {e['status']} → {to}")
    lines = conn.execute("SELECT * FROM eco_line WHERE eco_id=?", (e["id"],)).fetchall()
    new_h = [l["new_header_id"] for l in lines if l["new_header_id"]]
    old_h = [l["old_header_id"] for l in lines if l["old_header_id"]]
    q = lambda ids: ",".join(str(int(i)) for i in ids) or "NULL"  # noqa: E731

    if to in ("Review", "Approved", "Draft"):
        conn.execute(f"UPDATE bom_header SET status=? WHERE id IN ({q(new_h)})", (to,))
    elif to == "Released":
        eff = effective_date or date.today().isoformat()
        conn.execute(f"UPDATE bom_header SET status='Released', effective_from=? WHERE id IN ({q(new_h)})", (eff,))
        conn.execute(f"UPDATE bom_header SET effective_to=? WHERE id IN ({q(old_h)})", (eff,))
        conn.execute("UPDATE eco SET effective_date=? WHERE id=?", (eff, e["id"]))
    elif to == "Obsolete":
        today = effective_date or date.today().isoformat()
        for hid in old_h:
            h = conn.execute("SELECT h.*, i.id AS iid FROM bom_header h JOIN item i ON i.id=h.item_id WHERE h.id=?",
                             (hid,)).fetchone()
            if h["effective_to"] and h["effective_to"] > today:
                raise ValueError(f"Başlık {hid} efektif tarihi ({h['effective_to']}) henüz gelmedi")
            open_wo = conn.execute("SELECT COUNT(*) FROM work_order_draft WHERE item_id=? AND revision=? "
                                   "AND status IN ('Draft','Approved')", (h["iid"], h["revision"])).fetchone()[0]
            if open_wo:
                raise ValueError(f"Eski revizyon {h['revision']} için {open_wo} açık iş emri var; önce tamamlanmalı")
        conn.execute(f"UPDATE bom_header SET status='Obsolete' WHERE id IN ({q(old_h)})")
    conn.execute("UPDATE eco SET status=?, updated_at=datetime('now') WHERE id=?", (to, e["id"]))
    conn.execute("INSERT INTO eco_history(eco_id, from_status, to_status, by_user) VALUES (?,?,?,?)",
                 (e["id"], e["status"], to, user))
    conn.commit()
