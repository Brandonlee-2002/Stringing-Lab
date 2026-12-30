"""Question 1: how has the business changed?"""

import sqlite3

import pandas as pd

from stringing_lab.analysis.stats import has_reached
from stringing_lab.db import analysis_queries as queries

BUSIEST_PORTION = 0.3


def analyze(conn: sqlite3.Connection) -> dict:
    first, last = queries.date_range(conn)
    customers_by_year = queries.customer_jobs_by_year(conn)
    reached = [has_reached(last, year, 12) for year in customers_by_year["year"]]
    customers_by_year = customers_by_year[reached]
    years = []
    for year, customers in customers_by_year.groupby("year"):
        jobs = int(customers["jobs"].sum())  # customers are sorted busiest first
        active = len(customers)
        busiest = round(active * BUSIEST_PORTION)
        years.append(
            {
                "year": int(year),
                "jobs": jobs,
                "active_customers": active,
                "new_customers": int(customers["is_new"].sum()),
                "jobs_per_active_customer": round(jobs / active, 1),
                "top_10_share": round(float(customers["jobs"].head(10).sum() / jobs), 3),
                "busiest_30_percent_customers": busiest,
                "busiest_30_percent_share": round(
                    float(customers["jobs"].head(busiest).sum() / jobs), 3
                ),
            }
        )
    return {
        "question": "How has the business changed?",
        "first_date": first.date().isoformat(),
        "last_date": last.date().isoformat(),
        "totals": queries.totals(conn),
        "years": years,
        "year_to_year": year_to_year(customers_by_year),
        "absent_in_2025": absent_in_2025(conn),
        "half_years": finished(queries.jobs_by_half_year(conn), last, months=6),
        "quarters": finished(queries.jobs_by_quarter(conn), last, months=3),
        "notes": [
            "A year, half or quarter is listed once the data reaches its final month.",
            "Every 2024 customer counts as new, because the data starts in 2024.",
            "The top 10 are a smaller part of a bigger customer base each year, so their share"
            " falls even if habits don't change. The busiest 30% is a like-for-like comparison.",
            "The busiest customers of any year tend to string less the next year, because they were"
            " picked for an unusually busy one. Compare one pair of years with another.",
        ],
    }


def finding_holds(result: dict) -> bool:
    """All four parts of the story:

    - more customers every year
    - less dependence on the busiest customers than in 2024
    - the busiest customers of 2024 account for more than the whole 2025 dip
    - the biggest half-year fall came in the second half of 2024
    """
    years = result["years"]
    active = [year["active_customers"] for year in years]
    grew = all(before < after for before, after in zip(active, active[1:], strict=False))
    share = "busiest_30_percent_share"
    top_10 = result["year_to_year"][0]["top_10"]
    fall = years[0]["jobs"] - years[1]["jobs"]
    halves = {row["half_year"]: row["jobs"] for row in result["half_years"]}
    changes = pd.Series(halves).diff()
    return (
        grew
        and years[-1][share] < years[0][share]
        and top_10["jobs"] - top_10["jobs_next_year"] > fall > 0
        and changes.idxmin() == "2024 H2"
    )


def finished(periods: pd.DataFrame, last: pd.Timestamp, months: int) -> list[dict]:
    """Drop a period the data hasn't reached the end of. "2026 H2" ends in month 12."""
    rows = []
    for row in periods.to_dict("records"):
        name = next(iter(row.values()))  # such as "2026 H2" or "2026 Q4"
        if has_reached(last, int(name[:4]), int(name[-1]) * months):
            rows.append(row)
    return rows


def absent_in_2025(conn: sqlite3.Connection) -> dict:
    """The 2024 customers with no job in 2025, and how early they stopped coming."""
    absent = queries.customers_of_2024_absent_in_2025(conn)
    return {
        "customers": len(absent),
        "customers_last_seen_by_end_of_may_2024": int((absent["last_visit"] < "2024-06-01").sum()),
        "customers_with_one_visit_in_2024": int((absent["visits"] == 1).sum()),
    }


def year_to_year(customers_by_year: pd.DataFrame) -> list[dict]:
    """What each year's customers did the year after."""
    jobs = customers_by_year.pivot(index="customer_id", columns="year", values="jobs").fillna(0)
    pairs = []
    for year in jobs.columns[:-1]:
        # customers_by_year is sorted busiest first
        that_year = customers_by_year.loc[customers_by_year["year"] == year, "customer_id"]
        top_10 = that_year.head(10)
        pairs.append(
            {
                "year": int(year),
                "customers": len(that_year),
                "customers_active_next_year": int((jobs.loc[that_year, year + 1] > 0).sum()),
                "jobs": int(jobs.loc[that_year, year].sum()),
                "jobs_next_year": int(jobs.loc[that_year, year + 1].sum()),
                "top_10": {
                    "jobs": int(jobs.loc[top_10, year].sum()),
                    "jobs_next_year": int(jobs.loc[top_10, year + 1].sum()),
                },
            }
        )
    return pairs
