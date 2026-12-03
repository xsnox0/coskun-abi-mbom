"""Çok seviyeli patlatma (explosion), tersine kullanım (where-used) ve döngü tespiti.

Her ikisi de SQLite recursive CTE ile yazıldı. Başlık seçimi (hangi revizyonun BOM'u) tarih ve durum
parametresiyle sorgu içinde yapılır:
  - Obsolete başlıklar hiç kullanılmaz.
  - as_of verilirse yalnızca effective_from <= as_of < effective_to aralığındaki başlıklar kullanılır.
  - Aynı kalemde birden çok aday varsa: Released > diğerleri, sonra en yeni effective_from, sonra en yeni id.
  - released_only=True ise Draft/Review/Approved başlıklar dışarıda kalır.
"""
from __future__ import annotations

import sqlite3

MAX_DEPTH = 50


class CycleError(ValueError):
    pass


def _current_cte(bom_type: str = "MBOM") -> str:
    return f"""
    hdr AS (
        SELECT * FROM bom_header
        WHERE bom_type = '{bom_type}' AND status <> 'Obsolete'
          AND (:released_only = 0 OR status = 'Released')
          AND (:as_of IS NULL OR ((effective_from IS NULL OR effective_from <= :as_of)
                              AND (effective_to IS NULL OR effective_to > :as_of)))
    ),
    cur AS (
        SELECT h.item_id, h.id AS header_id, h.revision FROM hdr h
        WHERE h.id = (SELECT h2.id FROM hdr h2 WHERE h2.item_id = h.item_id
                      ORDER BY CASE h2.status WHEN 'Released' THEN 0 ELSE 1 END,
                               COALESCE(h2.effective_from, '') DESC, h2.id DESC LIMIT 1)
    ),
    lines AS (
        SELECT cur.item_id AS parent_id, l.child_id, l.qty, l.find_no, l.line_order, l.uom
        FROM cur JOIN bom_line l ON l.header_id = cur.header_id
    )"""


def explode(conn: sqlite3.Connection, code: str, qty: float = 1.0, as_of: str | None = None,
            bom_type: str = "MBOM", released_only: bool = False, max_level: int | None = None,
            skip_phantom: bool = False) -> list[dict]:
    """Çok seviyeli patlatma. Her satır: level, path, parent, child, qty_per, ext_qty, find_no."""
    sql = f"""
    WITH RECURSIVE {_current_cte(bom_type)},
    tree(level, parent_id, child_id, qty_per, ext_qty, find_no, path, sort_key, uom, cycle) AS (
        SELECT 1, l.parent_id, l.child_id, l.qty, l.qty * :qty, l.find_no,
               '/' || l.parent_id || '/' || l.child_id || '/',
               printf('%06d', l.line_order), l.uom, l.parent_id = l.child_id
        FROM lines l JOIN item p ON p.id = l.parent_id WHERE p.code = :code
        UNION ALL
        SELECT t.level + 1, l.parent_id, l.child_id, l.qty, t.ext_qty * l.qty, l.find_no,
               t.path || l.child_id || '/', t.sort_key || '.' || printf('%06d', l.line_order), l.uom,
               instr(t.path, '/' || l.child_id || '/') > 0
        FROM tree t JOIN lines l ON l.parent_id = t.child_id
        WHERE t.cycle = 0 AND t.level < {MAX_DEPTH} AND (:maxl IS NULL OR t.level < :maxl)
    )
    SELECT t.level, t.find_no, t.qty_per, t.ext_qty, t.path, t.cycle, t.uom,
           p.code AS parent, c.code AS child, c.description, c.item_type, c.make_buy,
           c.revision, c.phantom_flag, c.serial_tracking
    FROM tree t JOIN item p ON p.id = t.parent_id JOIN item c ON c.id = t.child_id
    ORDER BY t.sort_key
    """
    rows = [dict(r) for r in conn.execute(sql, {"code": code, "qty": qty, "as_of": as_of, "maxl": max_level,
                                                "released_only": int(released_only)})]
    if any(r["cycle"] for r in rows):
        bad = [r for r in rows if r["cycle"]]
        raise CycleError(f"Döngüsel BOM: {bad[0]['parent']} -> {bad[0]['child']}")
    if max_level:
        rows = [r for r in rows if r["level"] <= max_level]
    if skip_phantom:
        # phantom kalemi listeden çıkar; çocukları zaten bir üst seviyeye aitmiş gibi kalır
        rows = [r for r in rows if not r["phantom_flag"]]
    return rows


def where_used(conn: sqlite3.Connection, code: str, as_of: str | None = None,
               bom_type: str = "MBOM", released_only: bool = False) -> list[dict]:
    """Tersine kullanım: kalemin geçtiği tüm üst montajlar, ürüne kadar."""
    sql = f"""
    WITH RECURSIVE {_current_cte(bom_type)},
    up(level, child_id, parent_id, qty, path, cycle) AS (
        SELECT 1, l.child_id, l.parent_id, l.qty, '/' || l.child_id || '/' || l.parent_id || '/', 0
        FROM lines l JOIN item c ON c.id = l.child_id WHERE c.code = :code
        UNION ALL
        SELECT u.level + 1, l.child_id, l.parent_id, l.qty, u.path || l.parent_id || '/',
               instr(u.path, '/' || l.parent_id || '/') > 0
        FROM up u JOIN lines l ON l.child_id = u.parent_id
        WHERE u.cycle = 0 AND u.level < {MAX_DEPTH}
    )
    SELECT u.level, c.code AS child, p.code AS parent, p.description AS parent_description,
           p.item_type AS parent_type, u.qty, u.cycle
    FROM up u JOIN item c ON c.id = u.child_id JOIN item p ON p.id = u.parent_id
    ORDER BY u.level, p.code
    """
    rows = [dict(r) for r in conn.execute(sql, {"code": code, "as_of": as_of,
                                                "released_only": int(released_only)})]
    if any(r["cycle"] for r in rows):
        raise CycleError(f"Döngüsel BOM ({code} where-used)")
    return rows


def would_cycle(conn: sqlite3.Connection, parent_id: int, child_id: int, bom_type: str = "MBOM") -> bool:
    """parent -> child satırı eklenirse döngü oluşur mu? (child'ın alt ağacında parent var mı?)"""
    if parent_id == child_id:
        return True
    sql = f"""
    WITH RECURSIVE {_current_cte(bom_type)},
    down(id, depth) AS (
        SELECT :child, 0
        UNION
        SELECT l.child_id, d.depth + 1 FROM down d JOIN lines l ON l.parent_id = d.id WHERE d.depth < {MAX_DEPTH}
    )
    SELECT 1 FROM down WHERE id = :parent LIMIT 1
    """
    return conn.execute(sql, {"child": child_id, "parent": parent_id, "as_of": None,
                              "released_only": 0}).fetchone() is not None


def add_line(conn: sqlite3.Connection, header_id: int, child_id: int, qty: float, find_no: str | None,
             line_order: int, uom: str = "AD", note: str | None = None) -> int:
    """Döngü kontrollü BOM satırı ekleme. Döngü oluşturacaksa CycleError."""
    h = conn.execute("SELECT item_id, bom_type FROM bom_header WHERE id=?", (header_id,)).fetchone()
    if would_cycle(conn, h["item_id"], child_id, h["bom_type"]):
        p = conn.execute("SELECT code FROM item WHERE id=?", (h["item_id"],)).fetchone()[0]
        c = conn.execute("SELECT code FROM item WHERE id=?", (child_id,)).fetchone()[0]
        raise CycleError(f"Döngü reddedildi: {p} -> {c} ({find_no})")
    cur = conn.execute(
        "INSERT INTO bom_line(header_id, child_id, qty, uom, find_no, line_order, note) VALUES (?,?,?,?,?,?,?)",
        (header_id, child_id, qty, uom, find_no, line_order, note))
    return cur.lastrowid


def find_cycles(conn: sqlite3.Connection, bom_type: str = "MBOM") -> list[str]:
    """Tüm veritabanında döngü taraması (kalem kodları listesi döner)."""
    sql = f"""
    WITH RECURSIVE {_current_cte(bom_type)},
    walk(start, id, path, depth, cyc) AS (
        SELECT parent_id, child_id, '/' || parent_id || '/' || child_id || '/', 1, parent_id = child_id FROM lines
        UNION ALL
        SELECT w.start, l.child_id, w.path || l.child_id || '/', w.depth + 1,
               instr(w.path, '/' || l.child_id || '/') > 0
        FROM walk w JOIN lines l ON l.parent_id = w.id WHERE w.cyc = 0 AND w.depth < {MAX_DEPTH}
    )
    SELECT DISTINCT i.code FROM walk w JOIN item i ON i.id = w.start WHERE w.cyc = 1
    """
    return [r[0] for r in conn.execute(sql, {"as_of": None, "released_only": 0})]
