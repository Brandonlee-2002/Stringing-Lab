"""Question 3: do new customers come back?"""

import sqlite3

import pandas as pd

from stringing_lab.analysis.stats import rate
from stringing_lab.db import analysis_queries as queries

FOLLOW_UP = 60  # days
WINDOW = 180  # days
SAME_DROP_OFF = 7  # days
FEWEST_GAPS = 3  # so at least 4 earlier visits


def analyze(conn: sqlite3.Connection) -> dict:
    _, last = queries.date_range(conn)
    visits = visit_dates(conn)
    customers = followed_customers(visits, last)

    def returned(days: int, group: pd.DataFrame = customers) -> int:
        return int((group["days_to_second"] <= days).sum())

    in_2024 = customers[customers["first_visit"].dt.year == 2024]
    since_2025 = customers[customers["first_visit"].dt.year >= 2025]
    not_back = len(customers) - returned(FOLLOW_UP)
    back_later = returned(WINDOW) - returned(FOLLOW_UP)

    return {
        "question": "Do new customers come back?",
        "returned_within_days": {
            str(days): rate(returned(days), len(customers)) for days in (30, FOLLOW_UP, WINDOW)
        },
        "returned_between_8_and_180_days": rate(
            int(customers["returned_after_a_week"].sum()), len(customers)
        ),
        "by_first_visit": {
            "2024": rate(returned(WINDOW, in_2024), len(in_2024)),
            "2025_and_later": rate(returned(WINDOW, since_2025), len(since_2025)),
        },
        "not_back_by_day_60_but_back_by_180": rate(back_later, not_back),
        "days_between_visits": gap_summary(visits),
        "predicting_the_next_visit": prediction_check(visits),
        "notes": [
            "Only customers whose first visit was at least 180 days before the last date count.",
            "Dates are when a racket was strung, not dropped off. Two rackets left together but"
            " strung on different days look like a return, so the 8 to 180 day figure leaves out"
            " the first week.",
            "Some 2024 customers may have been regulars before the data starts.",
        ],
    }


def finding_holds(result: dict) -> bool:
    """Most who return within 180 days do it in the first 60."""
    within = result["returned_within_days"]
    return within[str(FOLLOW_UP)]["count"] > within[str(WINDOW)]["count"] / 2


def visit_dates(conn: sqlite3.Connection) -> pd.DataFrame:
    """One row per visit, with days since the customer's previous one."""
    visits = queries.visit_strings(conn)[["customer_id", "visit_on"]].drop_duplicates()
    visits["days"] = visits.groupby("customer_id")["visit_on"].diff().dt.days
    return visits.reset_index(drop=True)


def followed_customers(visits: pd.DataFrame, last: pd.Timestamp) -> pd.DataFrame:
    """Customers with a full 180 days of data after their first visit."""
    rows = []
    for _, dates in visits.groupby("customer_id")["visit_on"]:
        first = dates.iloc[0]
        if (last - first).days < WINDOW:
            continue
        days_after = (dates.iloc[1:] - first).dt.days
        rows.append(
            {
                "first_visit": first,
                "days_to_second": days_after.min(),  # empty when there was no second visit
                "returned_after_a_week": days_after.between(SAME_DROP_OFF + 1, WINDOW).any(),
            }
        )
    return pd.DataFrame(rows)


def gap_summary(visits: pd.DataFrame) -> dict:
    gaps = visits["days"].dropna()
    return {
        "visits": len(visits),
        "gaps": len(gaps),
        "median": float(gaps.median()),
        "median_over_7_days": float(gaps[gaps > SAME_DROP_OFF].median()),
        "gaps_of_7_days_or_less": int((gaps <= SAME_DROP_OFF).sum()),
    }


def prediction_check(visits: pd.DataFrame) -> dict:
    """Does a customer's own median gap predict their next visit better than everyone's?

    Both predictions use only gaps that had finished by the customer's previous visit.
    """
    gaps = visits.dropna(subset="days")
    misses = []
    for customer, own in gaps.groupby("customer_id"):
        for position in range(FEWEST_GAPS, len(own)):
            predicted_on = own["visit_on"].iloc[position - 1]
            everyone = gaps.loc[gaps["visit_on"] <= predicted_on, "days"].median()
            actual = own["days"].iloc[position]
            misses.append(
                {
                    "customer": customer,
                    "own": abs(actual - own["days"].iloc[:position].median()),
                    "everyone": abs(actual - everyone),
                }
            )
    table = pd.DataFrame(misses, columns=["customer", "own", "everyone"])
    return {
        "predictions": len(table),
        "customers": int(table["customer"].nunique()),
        "typical_miss_own_median": float(table["own"].median()),
        "typical_miss_overall_median": float(table["everyone"].median()),
        "average_miss_own_median": round(float(table["own"].mean()), 1),
        "average_miss_overall_median": round(float(table["everyone"].mean()), 1),
    }
