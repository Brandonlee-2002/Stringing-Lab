"""The SQL behind the analysis. Every query uses dated jobs only, unless it says otherwise.

Customer IDs in these tables are for calculating. They must never reach results/.
"""

import sqlite3

import pandas as pd


def totals(conn: sqlite3.Connection) -> dict[str, int]:
    row = conn.execute(
        """
        SELECT COUNT(*) AS jobs,
               COUNT(DISTINCT customer_id) AS customers,
               COUNT(strung_on) AS dated_jobs
        FROM jobs
        """
    ).fetchone()
    return dict(row)


def import_file(conn: sqlite3.Connection) -> dict[str, int]:
    """How many rows the spreadsheet had, and how many were empty template rows."""
    return dict(conn.execute("SELECT rows, filler_rows FROM import_file").fetchone())


def date_range(conn: sqlite3.Connection) -> tuple[pd.Timestamp, pd.Timestamp]:
    first, last = conn.execute("SELECT MIN(strung_on), MAX(strung_on) FROM jobs").fetchone()
    return pd.Timestamp(first), pd.Timestamp(last)


def customer_jobs_by_year(conn: sqlite3.Connection) -> pd.DataFrame:
    """One row per customer per year, busiest first. is_new marks their first year."""
    return pd.read_sql_query(
        """
        SELECT CAST(strftime('%Y', strung_on) AS INTEGER) AS year,
               customer_id,
               COUNT(*) AS jobs,
               strftime('%Y', strung_on) = (
                   SELECT strftime('%Y', MIN(earlier.strung_on))
                   FROM jobs AS earlier
                   WHERE earlier.customer_id = jobs.customer_id
               ) AS is_new
        FROM jobs
        WHERE strung_on IS NOT NULL
        GROUP BY year, customer_id
        ORDER BY year, jobs DESC, customer_id
        """,
        conn,
    )


def jobs_by_quarter(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        """
        SELECT strftime('%Y', strung_on) || ' Q' || ((strftime('%m', strung_on) + 2) / 3)
                   AS quarter,
               COUNT(*) AS jobs,
               COUNT(DISTINCT customer_id) AS customers
        FROM jobs
        WHERE strung_on IS NOT NULL
        GROUP BY quarter
        ORDER BY quarter
        """,
        conn,
    )


def jobs_by_half_year(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        """
        SELECT strftime('%Y', strung_on)
                   || CASE WHEN strftime('%m', strung_on) <= '06' THEN ' H1' ELSE ' H2' END
                   AS half_year,
               COUNT(*) AS jobs,
               COUNT(DISTINCT customer_id) AS customers
        FROM jobs
        WHERE strung_on IS NOT NULL
        GROUP BY half_year
        ORDER BY half_year
        """,
        conn,
    )


def customers_of_2024_absent_in_2025(conn: sqlite3.Connection) -> pd.DataFrame:
    """One row per customer: how many visits they made in 2024, and the last one."""
    return pd.read_sql_query(
        """
        SELECT customer_id, COUNT(DISTINCT strung_on) AS visits, MAX(strung_on) AS last_visit
        FROM jobs
        WHERE strftime('%Y', strung_on) = '2024'
          AND customer_id NOT IN (
              SELECT customer_id FROM jobs WHERE strftime('%Y', strung_on) = '2025'
          )
        GROUP BY customer_id
        """,
        conn,
    )


def jobs_by_month(conn: sqlite3.Connection) -> pd.Series:
    """Jobs in every month from first to last, with 0 for a month that had none."""
    table = pd.read_sql_query(
        """
        SELECT strftime('%Y-%m', strung_on) AS month, COUNT(*) AS jobs
        FROM jobs
        WHERE strung_on IS NOT NULL
        GROUP BY month
        ORDER BY month
        """,
        conn,
    )
    counts = pd.Series(table["jobs"].values, index=pd.PeriodIndex(table["month"], freq="M"))
    every_month = pd.period_range(counts.index[0], counts.index[-1], freq="M")
    return counts.reindex(every_month, fill_value=0)


def string_use(
    conn: sqlite3.Connection, after: pd.Timestamp, through: pd.Timestamp
) -> pd.DataFrame:
    """Jobs per string and customer, from the day after `after` up to and including `through`."""
    return pd.read_sql_query(
        """
        SELECT strings.name AS string, jobs.customer_id, COUNT(*) AS jobs
        FROM jobs
        JOIN strings ON strings.id = jobs.string_id
        WHERE jobs.strung_on > ? AND jobs.strung_on <= ?
        GROUP BY strings.name, jobs.customer_id
        """,
        conn,
        params=(after.date().isoformat(), through.date().isoformat()),
    )


def setups(conn: sqlite3.Connection) -> pd.DataFrame:
    """The racket, string and tension of every job, oldest first. Jobs with no date go last."""
    return pd.read_sql_query(
        """
        SELECT jobs.customer_id, rackets.name AS racket, strings.name AS string, jobs.tension,
               jobs.strung_on
        FROM jobs
        JOIN rackets ON rackets.id = jobs.racket_id
        JOIN strings ON strings.id = jobs.string_id
        ORDER BY jobs.strung_on IS NULL, jobs.strung_on, jobs.job_number
        """,
        conn,
        parse_dates=["strung_on"],
    )


def visit_strings(conn: sqlite3.Connection) -> pd.DataFrame:
    """The strings used on each visit, one row per string."""
    return pd.read_sql_query(
        """
        SELECT DISTINCT jobs.customer_id, jobs.strung_on AS visit_on, strings.name AS string
        FROM jobs
        JOIN strings ON strings.id = jobs.string_id
        WHERE jobs.strung_on IS NOT NULL
        ORDER BY jobs.customer_id, jobs.strung_on, strings.name
        """,
        conn,
        parse_dates=["visit_on"],
    )


def remove_busiest_customer(conn: sqlite3.Connection) -> None:
    """Only for a throwaway copy of the database. See analysis/__main__.py."""
    conn.execute(
        """
        DELETE FROM jobs WHERE customer_id = (
            SELECT customer_id FROM jobs
            GROUP BY customer_id ORDER BY COUNT(*) DESC, customer_id LIMIT 1
        )
        """
    )
