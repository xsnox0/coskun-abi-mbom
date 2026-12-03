-- 0002: BOM başlık/satır (EBOM/MBOM/SBOM), alternatif kalem, ERP eşleme, import kaydı
-- up
CREATE TABLE bom_header (
    id              INTEGER PRIMARY KEY,
    item_id         INTEGER NOT NULL REFERENCES item(id),
    revision        TEXT NOT NULL,
    bom_type        TEXT NOT NULL CHECK (bom_type IN ('EBOM','MBOM','SBOM')),
    status          TEXT NOT NULL DEFAULT 'Draft'
                    CHECK (status IN ('Draft','Review','Approved','Released','Obsolete')),
    effective_from  TEXT,
    effective_to    TEXT,
    source_hash     TEXT,           -- bu başlığı üreten içeriğin hash'i (idempotency)
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (item_id, revision, bom_type)
);

CREATE TABLE bom_line (
    id          INTEGER PRIMARY KEY,
    header_id   INTEGER NOT NULL REFERENCES bom_header(id) ON DELETE CASCADE,
    child_id    INTEGER NOT NULL REFERENCES item(id),
    qty         REAL NOT NULL CHECK (qty > 0),
    uom         TEXT NOT NULL DEFAULT 'AD',
    find_no     TEXT,               -- EBOM ÖĞE NO.
    line_order  INTEGER NOT NULL,
    note        TEXT,
    UNIQUE (header_id, line_order)
);
CREATE INDEX ix_bom_line_child ON bom_line(child_id);

CREATE TABLE alt_item (
    id          INTEGER PRIMARY KEY,
    item_id     INTEGER NOT NULL REFERENCES item(id),
    alt_item_id INTEGER NOT NULL REFERENCES item(id),
    priority    INTEGER NOT NULL DEFAULT 1,
    ratio       REAL NOT NULL DEFAULT 1,
    valid_from  TEXT,
    valid_to    TEXT,
    note        TEXT,
    UNIQUE (item_id, alt_item_id)
);

CREATE TABLE erp_item_map (
    item_code       TEXT PRIMARY KEY REFERENCES item(code),
    erp_product_id  TEXT,
    note            TEXT
);

CREATE TABLE import_run (
    id          INTEGER PRIMARY KEY,
    product     TEXT NOT NULL,
    source      TEXT NOT NULL,
    source_hash TEXT NOT NULL,
    dry_run     INTEGER NOT NULL,
    summary     TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- down
DROP TABLE import_run;
DROP TABLE erp_item_map;
DROP TABLE alt_item;
DROP INDEX ix_bom_line_child;
DROP TABLE bom_line;
DROP TABLE bom_header;
