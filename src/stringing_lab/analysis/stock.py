"""Question 2: what should the business stock?

The forecast for each string is half of what was used in the last 26 weeks, because the
next 13 weeks are half as long. One job uses one set of string.
"""

import sqlite3
from math import sqrt

import pandas as pd

from stringing_lab.analysis.stats import OTHER, bootstrap_range, group_strings, has_reached
from stringing_lab.db import analysis_queries as queries

AHEAD = pd.Timedelta(weeks=13)
RECENT = pd.Timedelta(weeks=26)
ONE_DAY = pd.Timedelta(days=1)
SAME_DROP_OFF = 7  # days
FEWEST_PAST_MISSES = 5  # needed before a range can be checked


def analyze(conn: sqlite3.Connection) -> dict:
    _, last = queries.date_range(conn)
    past = past_forecasts(conn)
    low_miss, high_miss = scaled_misses(past).quantile([0.1, 0.9])

    recent = queries.string_use(conn, last - RECENT, last)
    table = group_strings(recent)
    strings = []
    for string, row in table.iterrows():
        expected = row["jobs"] / 2
        strings.append(
            {
                "string": string,
                "customers": int(row["customers"]),
                "expected_sets": whole(expected),
                "low": whole(max(0, expected + low_miss * spread(expected))),
                "high": whole(expected + high_miss * spread(expected)),
            }
        )
    covered, checked = range_check(past)
    return {
        "question": "What should the business stock?",
        "years": use_by_year(conn),
        "reuse": reuse(conn),
        "stock": {
            "from": (last + ONE_DAY).date().isoformat(),
            "through": (last + AHEAD).date().isoformat(),
            "expected_sets_in_total": whole(recent["jobs"].sum() / 2),
            "strings": strings,
            "strings_in_other": sorted(set(recent["string"]) - set(table.index)),
        },
        "past_forecasts": {
            "periods": int(past["cutoff"].nunique()),
            "forecasts": len(past),
            "average_miss": {
                "half_of_last_26_weeks": average_miss(past, "half_of_last_26_weeks"),
                "same_as_last_13_weeks": average_miss(past, "same_as_last_13_weeks"),
                "average_of_all_earlier_weeks": average_miss(past, "average_of_all_earlier_weeks"),
            },
            "range_aims_to_cover": 0.8,
            "range_check": {"covered": covered, "checked": checked},
        },
        "notes": [
            "A string used by fewer than 5 customers in a period is counted in Other.",
            "Stock figures are rounded to whole sets.",
            "The ranges learn from past misses, which include the rebound after the unusually"
            " slow 2025, so they lean high.",
        ],
    }


def finding_holds(result: dict) -> bool:
    """AB is now the most used string, and BG66U has a smaller share than in 2024."""

    def share(year: dict, string: str) -> float:
        # A string with fewer than 5 customers is in Other, with no share of its own.
        return next((row["share"] for row in year["strings"] if row["string"] == string), 0)

    first, latest = result["years"][0], result["years"][-1]
    return latest["strings"][0]["string"] == "AB" and share(latest, "BG66U") < share(first, "BG66U")


def use_by_year(conn: sqlite3.Connection) -> list[dict]:
    first, last = queries.date_range(conn)
    years = []
    for year in range(first.year, last.year + 1):
        if not has_reached(last, year, 12):
            continue
        use = queries.string_use(
            conn, pd.Timestamp(year - 1, 12, 31), min(last, pd.Timestamp(year, 12, 31))
        )
        jobs = int(use["jobs"].sum())
        strings = [
            {
                "string": string,
                "jobs": int(row["jobs"]),
                "customers": int(row["customers"]),
                "share": round(float(row["jobs"] / jobs), 3),
            }
            for string, row in group_strings(use).iterrows()
        ]
        years.append({"year": year, "jobs": jobs, "strings": strings})
    return years


def repeat_visits(conn: sqlite3.Connection) -> pd.DataFrame:
    """Every visit after a customer's first: days since the last one, and if a string repeated."""
    visits = (
        queries.visit_strings(conn)
        .groupby(["customer_id", "visit_on"])["string"]
        .agg(set)
        .reset_index()
    )
    by_customer = visits.groupby("customer_id")
    visits["days"] = by_customer["visit_on"].diff().dt.days
    visits["last_strings"] = by_customer["string"].shift()
    visits = visits.dropna(subset="days")
    visits["reused"] = [
        bool(now & before)
        for now, before in zip(visits["string"], visits["last_strings"], strict=True)
    ]
    return visits[["customer_id", "days", "reused"]]


def reuse(conn: sqlite3.Connection) -> dict:
    """How often a repeat visit reuses a string from the visit before."""
    visits = repeat_visits(conn)
    later = visits[visits["days"] > SAME_DROP_OFF]
    return {
        "all_repeat_visits": reuse_rate(visits),
        "more_than_7_days_apart": reuse_rate(later),
    }


def reuse_rate(visits: pd.DataFrame) -> dict:
    per_customer = [
        (int(group.sum()), len(group)) for _, group in visits.groupby("customer_id")["reused"]
    ]

    def share(customers: list[tuple[int, int]]) -> float:
        return sum(reused for reused, _ in customers) / sum(total for _, total in customers)

    low, high = bootstrap_range(per_customer, share)
    return {
        "count": int(visits["reused"].sum()),
        "total": len(visits),
        "customers": len(per_customer),
        "rate": round(share(per_customer), 3),
        "low": low,
        "high": high,
    }


def past_forecasts(conn: sqlite3.Connection) -> pd.DataFrame:
    """Forecast each earlier 13-week period from only the jobs before it.

    The periods are back to back and don't overlap. The strings shown separately are the
    ones that would have been shown at the time.
    """
    first, last = queries.date_range(conn)
    before_data = first - ONE_DAY
    rows = []
    cutoff = last - AHEAD
    while cutoff - RECENT >= before_data:
        recent = queries.string_use(conn, cutoff - RECENT, cutoff)
        shown = group_strings(recent).index
        recent_quarter = queries.string_use(conn, cutoff - AHEAD, cutoff)
        earlier = queries.string_use(conn, before_data, cutoff)
        actual = queries.string_use(conn, cutoff, cutoff + AHEAD)
        periods_so_far = (cutoff - before_data) / AHEAD
        for string in shown:
            rows.append(
                {
                    "cutoff": cutoff,
                    "string": string,
                    "actual": jobs_with(actual, string, shown),
                    "half_of_last_26_weeks": jobs_with(recent, string, shown) / 2,
                    "same_as_last_13_weeks": jobs_with(recent_quarter, string, shown),
                    "average_of_all_earlier_weeks": jobs_with(earlier, string, shown)
                    / periods_so_far,
                }
            )
        cutoff -= AHEAD
    return pd.DataFrame(rows).sort_values("cutoff", kind="stable", ignore_index=True)


def jobs_with(use: pd.DataFrame, string: str, shown: pd.Index) -> int:
    matches = ~use["string"].isin(shown) if string == OTHER else use["string"] == string
    return int(use.loc[matches, "jobs"].sum())


def average_miss(past: pd.DataFrame, method: str) -> float:
    return round(float((past["actual"] - past[method]).abs().mean()), 1)


def spread(expected: float) -> float:
    """Busier strings miss by more jobs, but not in proportion. Square root fits counts."""
    return sqrt(max(expected, 1))


def scaled_misses(past: pd.DataFrame) -> pd.Series:
    expected = past["half_of_last_26_weeks"]
    return (past["actual"] - expected) / expected.map(spread)


def range_check(past: pd.DataFrame) -> tuple[int, int]:
    """Rebuild each range from only the misses known at the time. Count how many held."""
    misses = scaled_misses(past)
    covered = checked = 0
    for cutoff in past["cutoff"].unique():
        known = misses[past["cutoff"] < cutoff]
        if len(known) < FEWEST_PAST_MISSES:
            continue
        low, high = known.quantile([0.1, 0.9])
        now = misses[past["cutoff"] == cutoff]
        covered += int(now.between(low, high).sum())
        checked += len(now)
    return covered, checked


def whole(value: float) -> int:
    """Round halves up. Python's round() would turn 4.5 into 4."""
    return int(value + 0.5)
