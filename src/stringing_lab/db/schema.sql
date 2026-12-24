-- STRICT makes SQLite enforce column types, which it does not do by default.
-- Dates are ISO text (YYYY-MM-DD). date() normalizes an impossible date such as
-- 2025-02-29 to a different day, so "x IS date(x)" only accepts real dates.

CREATE TABLE IF NOT EXISTS customers (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (name <> '')
) STRICT;

CREATE TABLE IF NOT EXISTS rackets (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (name <> '')
) STRICT;

CREATE TABLE IF NOT EXISTS strings (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (name <> '')
) STRICT;

CREATE TABLE IF NOT EXISTS jobs (
    id           INTEGER PRIMARY KEY,
    job_number   INTEGER NOT NULL UNIQUE CHECK (job_number > 0),
    customer_id  INTEGER NOT NULL REFERENCES customers (id),
    racket_id    INTEGER NOT NULL REFERENCES rackets (id),
    string_id    INTEGER NOT NULL REFERENCES strings (id),
    tension      REAL NOT NULL CHECK (tension > 0 AND tension < 100),
    status       TEXT NOT NULL CHECK (status IN ('received', 'strung', 'picked_up')),
    received_on  TEXT CHECK (received_on IS date(received_on)),
    strung_on    TEXT CHECK (strung_on IS date(strung_on)),
    picked_up_on TEXT CHECK (picked_up_on IS date(picked_up_on)),
    is_paid      INTEGER NOT NULL CHECK (is_paid IN (0, 1)),

    -- A job cannot hold a date for a step it has not reached.
    CHECK (status <> 'received' OR (strung_on IS NULL AND picked_up_on IS NULL)),
    CHECK (status <> 'strung' OR (strung_on IS NOT NULL AND picked_up_on IS NULL))
) STRICT;

CREATE INDEX IF NOT EXISTS jobs_by_customer ON jobs (customer_id);

-- What the most recent import corrected, warned about or rejected.
CREATE TABLE IF NOT EXISTS import_issues (
    id              INTEGER PRIMARY KEY,
    job_number      INTEGER, -- empty when the file's job number is unreadable
    field           TEXT NOT NULL,
    original_value  TEXT NOT NULL,
    corrected_value TEXT,
    reason          TEXT NOT NULL,
    outcome         TEXT NOT NULL CHECK (outcome IN ('corrected', 'warned', 'rejected')),
    CHECK ((outcome = 'corrected') = (corrected_value IS NOT NULL))
) STRICT;
