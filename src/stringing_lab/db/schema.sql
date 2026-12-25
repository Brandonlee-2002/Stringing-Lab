-- STRICT makes SQLite enforce column types, which it does not do by default.
-- Dates are ISO text (YYYY-MM-DD). date() normalizes an impossible date such as
-- 2025-02-29 to a different day, so "x IS date(x)" only accepts real dates.

CREATE TABLE customers (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (name <> '')
) STRICT;

CREATE TABLE rackets (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (name <> '')
) STRICT;

CREATE TABLE strings (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (name <> '')
) STRICT;

CREATE TABLE jobs (
    id          INTEGER PRIMARY KEY,
    job_number  INTEGER NOT NULL UNIQUE CHECK (job_number > 0),
    customer_id INTEGER NOT NULL REFERENCES customers (id),
    racket_id   INTEGER NOT NULL REFERENCES rackets (id),
    string_id   INTEGER NOT NULL REFERENCES strings (id),
    tension     REAL NOT NULL CHECK (tension > 0 AND tension < 100),
    status      TEXT NOT NULL CHECK (status IN ('received', 'strung', 'picked_up')),
    strung_on   TEXT CHECK (strung_on IS date(strung_on)),
    is_paid     INTEGER NOT NULL CHECK (is_paid IN (0, 1)),

    -- A received job has not been strung yet, and a strung job needs its date.
    CHECK (status <> 'received' OR strung_on IS NULL),
    CHECK (status <> 'strung' OR strung_on IS NOT NULL)
) STRICT;

CREATE INDEX jobs_by_customer ON jobs (customer_id);

-- One row about the spreadsheet itself, so the analysis can say how much of it was usable.
CREATE TABLE import_file (
    id          INTEGER PRIMARY KEY CHECK (id = 1),
    rows        INTEGER NOT NULL CHECK (rows >= 0),
    filler_rows INTEGER NOT NULL CHECK (filler_rows BETWEEN 0 AND rows)
) STRICT;

-- What the import corrected, warned about or rejected.
CREATE TABLE import_issues (
    id              INTEGER PRIMARY KEY,
    job_number      INTEGER, -- empty when the file's job number is unreadable
    field           TEXT NOT NULL,
    original_value  TEXT NOT NULL,
    corrected_value TEXT,
    reason          TEXT NOT NULL,
    outcome         TEXT NOT NULL CHECK (outcome IN ('corrected', 'warned', 'rejected')),
    CHECK ((outcome = 'corrected') = (corrected_value IS NOT NULL))
) STRICT;
