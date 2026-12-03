-- 0003: ECO, maliyet roll-up, seri/lot izleme, malzeme sertifikası, iş emri taslakları
-- up
CREATE TABLE eco (
    id              INTEGER PRIMARY KEY,
    eco_no          TEXT NOT NULL UNIQUE,
    title           TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'Draft'
                    CHECK (status IN ('Draft','Review','Approved','Released','Obsolete')),
    reason          TEXT,
    effective_date  TEXT,
    created_by      TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE eco_line (
    id              INTEGER PRIMARY KEY,
    eco_id          INTEGER NOT NULL REFERENCES eco(id) ON DELETE CASCADE,
    item_id         INTEGER NOT NULL REFERENCES item(id),
    old_revision    TEXT,
    new_revision    TEXT NOT NULL,
    old_header_id   INTEGER REFERENCES bom_header(id),
    new_header_id   INTEGER REFERENCES bom_header(id),
    change_summary  TEXT
);

CREATE TABLE eco_history (
    id          INTEGER PRIMARY KEY,
    eco_id      INTEGER NOT NULL REFERENCES eco(id) ON DELETE CASCADE,
    from_status TEXT,
    to_status   TEXT NOT NULL,
    by_user     TEXT,
    at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE cost_rollup (
    id              INTEGER PRIMARY KEY,
    item_id         INTEGER NOT NULL REFERENCES item(id),
    revision        TEXT NOT NULL,
    lot_size        REAL NOT NULL,
    material_cost   REAL NOT NULL,
    labor_cost      REAL NOT NULL,
    subcontract_cost REAL NOT NULL,
    total_cost      REAL NOT NULL,
    missing_data    TEXT,           -- JSON: fiyatı/süresi/ücreti eksik kalemler
    calculated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE serial_master (
    id              INTEGER PRIMARY KEY,
    item_id         INTEGER NOT NULL REFERENCES item(id),
    serial_no       TEXT NOT NULL,
    kind            TEXT NOT NULL CHECK (kind IN ('serial','lot')),
    revision        TEXT,
    work_order_no   TEXT,
    status          TEXT NOT NULL DEFAULT 'Created',
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (item_id, serial_no)
);

CREATE TABLE serial_component (
    id              INTEGER PRIMARY KEY,
    parent_serial_id INTEGER NOT NULL REFERENCES serial_master(id) ON DELETE CASCADE,
    child_serial_id  INTEGER NOT NULL REFERENCES serial_master(id),
    qty             REAL NOT NULL DEFAULT 1,
    installed_at    TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (child_serial_id, parent_serial_id)
);

CREATE TABLE material_cert (
    id              INTEGER PRIMARY KEY,
    item_id         INTEGER NOT NULL REFERENCES item(id),
    cert_type       TEXT NOT NULL,      -- EN 10204 3.1, AMS 5643...
    required        INTEGER NOT NULL DEFAULT 1,
    lot_serial_id   INTEGER REFERENCES serial_master(id),
    cert_no         TEXT,
    supplier        TEXT,
    received_at     TEXT,
    UNIQUE (item_id, cert_type, lot_serial_id)
);

-- İş emri TASLAKLARI: servis asla ERP'ye iş emri kaydetmez; kullanıcı onayı son adımdır.
CREATE TABLE work_order_draft (
    id              INTEGER PRIMARY KEY,
    wo_no           TEXT NOT NULL UNIQUE,   -- ör. WO-GE070101-0001 / -0001.1
    parent_wo_id    INTEGER REFERENCES work_order_draft(id) ON DELETE CASCADE,
    item_id         INTEGER NOT NULL REFERENCES item(id),
    revision        TEXT NOT NULL,
    qty             REAL NOT NULL,
    find_path       TEXT,
    status          TEXT NOT NULL DEFAULT 'Draft' CHECK (status IN ('Draft','Approved','Rejected')),
    approved_by     TEXT,
    approved_at     TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE work_order_step (
    id              INTEGER PRIMARY KEY,
    wo_id           INTEGER NOT NULL REFERENCES work_order_draft(id) ON DELETE CASCADE,
    seq             INTEGER NOT NULL,
    step_type       TEXT NOT NULL CHECK (step_type IN ('Operasyon','Alt İş Emri','Kalite Kontrol','Alt Yüklenici')),
    description     TEXT NOT NULL,
    work_center     TEXT,
    child_wo_id     INTEGER REFERENCES work_order_draft(id),
    UNIQUE (wo_id, seq)
);

-- down
DROP TABLE work_order_step;
DROP TABLE work_order_draft;
DROP TABLE material_cert;
DROP TABLE serial_component;
DROP TABLE serial_master;
DROP TABLE cost_rollup;
DROP TABLE eco_history;
DROP TABLE eco_line;
DROP TABLE eco;
