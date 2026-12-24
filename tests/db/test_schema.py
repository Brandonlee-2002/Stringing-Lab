"""The database refuses bad data even if the code above it has a bug."""

import sqlite3

import pytest


@pytest.fixture
def insert(conn):
    conn.execute("INSERT INTO customers (id, name) VALUES (1, 'Customer A')")
    conn.execute("INSERT INTO rackets (id, name) VALUES (1, 'AX99')")
    conn.execute("INSERT INTO strings (id, name) VALUES (1, 'BG80')")

    def insert_job(**changes):
        job = {
            "job_number": 1,
            "customer_id": 1,
            "racket_id": 1,
            "string_id": 1,
            "tension": 26,
            "status": "strung",
            "strung_on": "2024-01-05",
            "picked_up_on": None,
            "is_paid": 0,
        } | changes
        columns = ", ".join(job)
        marks = ", ".join("?" * len(job))
        conn.execute(f"INSERT INTO jobs ({columns}) VALUES ({marks})", tuple(job.values()))

    return insert_job


def test_valid_job_is_accepted(insert):
    insert()


@pytest.mark.parametrize(
    "changes",
    [
        {"customer_id": 99},
        {"status": "lost"},
        {"strung_on": "2025-02-29"},
        {"strung_on": "1/5/2024"},
        {"strung_on": None},
        {"status": "received"},
        {"picked_up_on": "2024-01-06"},
        {"tension": 0},
        {"tension": "tight"},
        {"is_paid": 2},
    ],
)
def test_bad_job_is_refused(insert, changes):
    with pytest.raises(sqlite3.IntegrityError):
        insert(**changes)


def test_duplicate_job_number_is_refused(insert):
    insert()
    with pytest.raises(sqlite3.IntegrityError, match="job_number"):
        insert()


@pytest.mark.parametrize("table", ["rackets", "strings"])
def test_duplicate_product_name_is_refused(conn, table):
    conn.execute(f"INSERT INTO {table} (name) VALUES ('Same')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(f"INSERT INTO {table} (name) VALUES ('Same')")
