"""Question 4: how predictable is demand?"""

import sqlite3

import pandas as pd

from stringing_lab.analysis.stats import bootstrap_range
from stringing_lab.db import analysis_queries as queries

BEST = "average_of_last_3_months"
MONTHS_BEFORE_FIRST_FORECAST = 12  # "same month last year" needs a year
FEWEST_PAST_MISSES = 8  # needed before a range can be checked


def analyze(conn: sqlite3.Connection) -> dict:
    _, last = queries.date_range(conn)
    months = complete_months(queries.jobs_by_month(conn), last)
    past = past_forecasts(months)
    misses = past["actual"] - past[BEST]
    low_miss, high_miss = misses.quantile([0.1, 0.9])
    expected = months.iloc[-3:].mean()
    covered, checked = range_check(misses)

    methods = []
    for method in past.columns.drop("actual"):
        method_misses = (past["actual"] - past[method]).abs()
        row = {"method": method, "average_miss": round(float(method_misses.mean()), 1)}
        if method != BEST:
            extra = (method_misses - misses.abs()).tolist()
            low, high = bootstrap_range(extra, lambda months: sum(months) / len(months))
            row["extra_miss_compared_with_best"] = {
                "average": round(sum(extra) / len(extra), 1),
                "low": round(low, 1),
                "high": round(high, 1),
            }
        methods.append(row)

    return {
        "question": "How predictable is demand?",
        "first_forecast": str(past.index[0]),
        "last_forecast": str(past.index[-1]),
        "months_forecast": len(past),
        "methods": sorted(methods, key=lambda row: row["average_miss"]),
        "jobs_per_month": {
            "expected": round(expected),
            "low": round(max(0, expected + low_miss)),
            "high": round(expected + high_miss),
            "range_aims_to_cover": 0.8,
            "range_check": {"covered": covered, "checked": checked},
        },
        "notes": [
            "The last month in the data is left out unless it is complete.",
            "2025 was an unusual year, and about half of these forecasts are for 2025.",
        ],
    }


def finding_holds(result: dict) -> bool:
    """The recent average did best and last year's pattern did worst."""
    methods = [row["method"] for row in result["methods"]]
    return methods[0] == BEST and methods[-1] == "same_month_last_year"


def complete_months(months: pd.Series, last: pd.Timestamp) -> pd.Series:
    return months if last.is_month_end else months.iloc[:-1]


def past_forecasts(months: pd.Series) -> pd.DataFrame:
    """Forecast each month from only the months before it."""
    rows = {}
    for position in range(MONTHS_BEFORE_FIRST_FORECAST, len(months)):
        earlier = months.iloc[:position]
        rows[months.index[position]] = {
            "actual": months.iloc[position],
            "average_of_last_3_months": earlier.iloc[-3:].mean(),
            "average_of_all_earlier_months": earlier.mean(),
            "same_as_last_month": earlier.iloc[-1],
            "same_month_last_year": earlier.iloc[-12],
        }
    return pd.DataFrame.from_dict(rows, orient="index")


def range_check(misses: pd.Series) -> tuple[int, int]:
    """Rebuild each month's range from only the misses before it. Count how many held."""
    covered = checked = 0
    for position in range(FEWEST_PAST_MISSES, len(misses)):
        low, high = misses.iloc[:position].quantile([0.1, 0.9])
        covered += int(low <= misses.iloc[position] <= high)
        checked += 1
    return covered, checked
