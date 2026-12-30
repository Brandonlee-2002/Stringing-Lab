"""Every SQL statement in the project. Values are always passed as parameters."""

import sqlite3


def customer_id(conn: sqlite3.Connection, name: str) -> int:
    row = conn.execute("SELECT id FROM customers WHERE name = ?", (name,)).fetchone()
    if row:
        return row["id"]
    return conn.execute("INSERT INTO customers (name) VALUES (?)", (name,)).lastrowid


def racket_id(conn: sqlite3.Connection, name: str) -> int:
    row = conn.execute("SELECT id FROM rackets WHERE name = ?", (name,)).fetchone()
    if row:
        return row["id"]
    return conn.execute("INSERT INTO rackets (name) VALUES (?)", (name,)).lastrowid


def string_id(conn: sqlite3.Connection, name: str) -> int:
    row = conn.execute("SELECT id FROM strings WHERE name = ?", (name,)).fetchone()
    if row:
        return row["id"]
    return conn.execute("INSERT INTO strings (name) VALUES (?)", (name,)).lastrowid


def insert_job(
    conn: sqlite3.Connection,
    *,
    job_number: int,
    customer: str,
    racket: str,
    string: str,
    tension: float,
    status: str,
    strung_on: str | None,
    is_paid: bool,
) -> None:
    conn.execute(
        """
        INSERT INTO jobs (job_number, customer_id, racket_id, string_id,
                          tension, status, strung_on, is_paid)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            job_number,
            customer_id(conn, customer),
            racket_id(conn, racket),
            string_id(conn, string),
            tension,
            status,
            strung_on,
            is_paid,
        ),
    )


def insert_import_issue(
    conn: sqlite3.Connection,
    *,
    job_number: int | None,
    field: str,
    original_value: str,
    corrected_value: str | None,
    reason: str,
    outcome: str,
) -> None:
    conn.execute(
        """
        INSERT INTO import_issues (job_number, field, original_value,
                                   corrected_value, reason, outcome)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (job_number, field, original_value, corrected_value, reason, outcome),
    )


def insert_import_file(conn: sqlite3.Connection, *, rows: int, filler_rows: int) -> None:
    conn.execute(
        "INSERT INTO import_file (id, rows, filler_rows) VALUES (1, ?, ?)", (rows, filler_rows)
    )


def job_totals(conn: sqlite3.Connection) -> sqlite3.Row:
    return conn.execute(
        """
        SELECT COUNT(*) AS jobs,
               COUNT(DISTINCT customer_id) AS customers,
               COUNT(strung_on) AS dated,
               COUNT(*) - COUNT(strung_on) AS undated,
               COUNT(*) - COUNT(DISTINCT job_number) AS duplicate_numbers,
               MAX(job_number) AS highest_number,
               COUNT(*) FILTER (WHERE status = 'received') AS received,
               COUNT(*) FILTER (WHERE status = 'strung') AS strung,
               COUNT(*) FILTER (WHERE status = 'picked_up') AS picked_up,
               COUNT(*) FILTER (WHERE NOT is_paid) AS unpaid
        FROM jobs
        """
    ).fetchone()


def jobs_per_year(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT strftime('%Y', strung_on) AS year, COUNT(*) AS jobs
        FROM jobs
        WHERE strung_on IS NOT NULL
        GROUP BY year
        ORDER BY year
        """
    ).fetchall()


def latest_jobs(conn: sqlite3.Connection, after: str) -> sqlite3.Row:
    """How many jobs there are, the newest date, and how many customers have jobs after a date."""
    return conn.execute(
        """
        SELECT COUNT(*) AS jobs,
               MAX(strung_on) AS last,
               COUNT(DISTINCT customer_id) FILTER (WHERE strung_on > ?) AS new_customers
        FROM jobs
        """,
        (after,),
    ).fetchone()


def customer_names(conn: sqlite3.Connection) -> list[str]:
    """Only for checking that no name is about to be published. Never print these."""
    return [row["name"] for row in conn.execute("SELECT name FROM customers")]


def job_numbers(conn: sqlite3.Connection) -> list[int]:
    return [row["job_number"] for row in conn.execute("SELECT job_number FROM jobs")]
