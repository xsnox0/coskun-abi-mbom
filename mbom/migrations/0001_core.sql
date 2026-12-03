-- 0001: Ana veri: kalem, iş merkezi, operasyon master, rota
-- up
CREATE TABLE item (
    id                  INTEGER PRIMARY KEY,
    code                TEXT NOT NULL UNIQUE,
    description         TEXT NOT NULL DEFAULT '',
    item_type           TEXT CHECK (item_type IN ('RM','SA','FA','COTS','STD','DOC','PKG','PHANTOM')),
    make_buy            TEXT CHECK (make_buy IN ('MAKE','BUY')),
    revision            TEXT NOT NULL DEFAULT '-',
    phantom_flag        INTEGER NOT NULL DEFAULT 0,
    serial_tracking     TEXT NOT NULL DEFAULT 'none' CHECK (serial_tracking IN ('none','lot','serial')),
    material            TEXT,
    standard            TEXT,
    special_process     TEXT,
    uom                 TEXT NOT NULL DEFAULT 'AD',
    weight              REAL,
    supplier            TEXT,
    supplier_pn         TEXT,
    lead_time_days      INTEGER,
    incoming_inspection INTEGER NOT NULL DEFAULT 0,
    code_derived        INTEGER NOT NULL DEFAULT 0,   -- kod EBOM'da yoktu, kuralla türetildi
    purchase_price      REAL,                          -- parametrik, boşsa maliyet raporu işaretler
    notes               TEXT,
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE work_center (
    code            TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    is_subcontract  INTEGER NOT NULL DEFAULT 0,
    hourly_rate     REAL            -- parametrik (config/cost_params.json); NULL = bilinmiyor
);

CREATE TABLE operation_master (
    name        TEXT PRIMARY KEY,   -- Operasyonlar sekmesindeki değer (orijinal yazım)
    op_type     TEXT NOT NULL CHECK (op_type IN ('IMALAT','KALITE','ALT_YUKLENICI','YOK','?')),
    work_center TEXT REFERENCES work_center(code),
    route_code  TEXT
);

CREATE TABLE routing (
    id          INTEGER PRIMARY KEY,
    item_id     INTEGER NOT NULL REFERENCES item(id) ON DELETE CASCADE,
    revision    TEXT NOT NULL,
    route_chain TEXT NOT NULL,      -- ör. 'R04>R07>R06'
    source      TEXT NOT NULL,      -- TEMPLATE / EBOM_OPS
    UNIQUE (item_id, revision)
);

CREATE TABLE routing_operation (
    id              INTEGER PRIMARY KEY,
    routing_id      INTEGER NOT NULL REFERENCES routing(id) ON DELETE CASCADE,
    op_no           INTEGER NOT NULL,
    operation       TEXT NOT NULL,
    work_center     TEXT REFERENCES work_center(code),
    route_code      TEXT,
    setup_min       REAL,
    run_min         REAL,
    is_inspection   INTEGER NOT NULL DEFAULT 0,
    is_subcontract  INTEGER NOT NULL DEFAULT 0,
    UNIQUE (routing_id, op_no)
);

-- down
DROP TABLE routing_operation;
DROP TABLE routing;
DROP TABLE operation_master;
DROP TABLE work_center;
DROP TABLE item;
