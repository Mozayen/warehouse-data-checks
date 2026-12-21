-- All three examples use invented data. Run in a fresh SQLite database.
CREATE TABLE receipts (
    receipt_id TEXT PRIMARY KEY NOT NULL,
    units INTEGER NOT NULL CHECK (units > 0)
);
CREATE TABLE scan_events (
    scan_id TEXT PRIMARY KEY NOT NULL,
    receipt_id TEXT NOT NULL REFERENCES receipts(receipt_id)
);
INSERT INTO receipts VALUES ('A', 20), ('B', 60), ('C', 20);
INSERT INTO scan_events VALUES ('scan_1', 'A'), ('scan_2', 'A'), ('scan_3', 'B');

CREATE TABLE expected_files (
    run_id TEXT NOT NULL,
    site_id TEXT NOT NULL,
    PRIMARY KEY (run_id, site_id)
);
CREATE TABLE file_log (
    run_id TEXT NOT NULL,
    site_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('complete', 'failed')),
    event_at TEXT NOT NULL
);
INSERT INTO expected_files VALUES ('morning', 'A'), ('morning', 'B'), ('morning', 'C');
-- A previous load and a failed attempt must not mask a missing completion.
INSERT INTO file_log VALUES
    ('previous', 'C', 'complete', '2026-05-05 07:43'),
    ('morning', 'A', 'complete', '2026-05-06 07:51'),
    ('morning', 'C', 'failed',   '2026-05-06 07:55'),
    ('morning', 'B', 'complete', '2026-05-06 07:58');

CREATE TABLE site_totals (
    site_id TEXT PRIMARY KEY NOT NULL,
    shipments INTEGER NOT NULL CHECK (shipments >= 0),
    defects INTEGER NOT NULL CHECK (defects BETWEEN 0 AND shipments)
);
-- Each defective shipment is counted at most once.
INSERT INTO site_totals VALUES ('A', 10, 2), ('B', 90, 9);
