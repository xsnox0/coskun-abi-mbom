"""SQLite bağlantısı ve migration çalıştırıcı (her migration'da `-- up` / `-- down` bölümü)."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"
DEFAULT_DB = "mbom.db"


def connect(path: str = DEFAULT_DB) -> sqlite3.Connection:
    if path.startswith(("postgres://", "postgresql://")) or "://" in path:
        raise SystemExit("Yalnızca yerel SQLite dosyası desteklenir. Canlı veritabanına bağlanılmaz.")
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TEXT DEFAULT (datetime('now')))")
    return conn


def _split(sql: str) -> tuple[str, str]:
    m = re.split(r"^--\s*down\s*$", sql, flags=re.M | re.I)
    if len(m) != 2:
        raise ValueError("Migration'da '-- down' bölümü yok")
    up = re.split(r"^--\s*up\s*$", m[0], flags=re.M | re.I)[-1]
    return up, m[1]


def migrations() -> list[Path]:
    return sorted(MIGRATIONS.glob("*.sql"))


def applied(conn) -> list[str]:
    return [r[0] for r in conn.execute("SELECT version FROM schema_migrations ORDER BY version")]


def migrate_up(conn, target: str | None = None) -> list[str]:
    done = set(applied(conn))
    ran = []
    for p in migrations():
        v = p.stem
        if v in done:
            continue
        up, _ = _split(p.read_text(encoding="utf-8"))
        with conn:
            conn.executescript("BEGIN;" + up + f";INSERT INTO schema_migrations(version) VALUES ('{v}');COMMIT;")
        ran.append(v)
        if target and v == target:
            break
    return ran


def migrate_down(conn, steps: int = 1) -> list[str]:
    ran = []
    for v in reversed(applied(conn)[-steps:] if steps else applied(conn)):
        _, down = _split((MIGRATIONS / f"{v}.sql").read_text(encoding="utf-8"))
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.executescript("BEGIN;" + down + f";DELETE FROM schema_migrations WHERE version='{v}';COMMIT;")
        conn.execute("PRAGMA foreign_keys = ON")
        ran.append(v)
    return ran


def init(path: str = DEFAULT_DB) -> sqlite3.Connection:
    conn = connect(path)
    migrate_up(conn)
    return conn
