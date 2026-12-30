"""Uncertainty ranges, and the privacy rule for small groups."""

import random
from collections.abc import Callable, Sequence
from math import sqrt

import pandas as pd

SMALLEST_GROUP = 5  # customers
OTHER = "Other"


def has_reached(last: pd.Timestamp, year: int, month: int) -> bool:
    """Does the data run at least into this month?

    A year, half or quarter joins the comparisons once the data reaches its final month.
    Before that it would look like a collapse, and could describe only a few customers.
    """
    return (last.year, last.month) >= (year, month)


def rate(count: int, total: int) -> dict:
    """A rate with its count and 95% Wilson interval, which stays sensible in small samples."""
    z = 1.96
    share = count / total
    center = (share + z**2 / (2 * total)) / (1 + z**2 / total)
    margin = z * sqrt(share * (1 - share) / total + z**2 / (4 * total**2)) / (1 + z**2 / total)
    return {
        "count": count,
        "total": total,
        "rate": round(share, 3),
        "low": round(center - margin, 3),
        "high": round(center + margin, 3),
    }


def bootstrap_range(
    groups: Sequence, statistic: Callable[[list], float], draws: int = 5000
) -> tuple[float, float]:
    """The 95% range of a statistic when the groups are redrawn at random with repeats.

    Redrawing whole customers, not single visits, keeps one regular's many visits from
    looking like many independent pieces of evidence.
    """
    generator = random.Random(2026)  # fixed, so results/ only changes when the data does
    results = [statistic(generator.choices(groups, k=len(groups))) for _ in range(draws)]
    low, high = pd.Series(results).quantile([0.025, 0.975])
    return round(float(low), 3), round(float(high), 3)


def group_strings(use: pd.DataFrame) -> pd.DataFrame:
    """Total jobs and customers per string, busiest first, with small groups in "Other".

    `use` has one row per string and customer.
    """
    customers = use.groupby("string")["customer_id"].nunique()
    shown = customers[customers >= SMALLEST_GROUP].sort_values(ascending=False)

    while True:
        names = use["string"].where(use["string"].isin(shown.index), OTHER)
        table = (
            use.assign(string=names)
            .groupby("string")
            .agg(jobs=("jobs", "sum"), customers=("customer_id", "nunique"))
        )
        # "Other" must be big enough too. If it isn't, it takes in the next smallest string.
        if OTHER not in table.index or table.loc[OTHER, "customers"] >= SMALLEST_GROUP:
            break
        if shown.empty:
            raise ValueError("Fewer than 5 customers in total, so nothing can be published")
        shown = shown.iloc[:-1]

    table["is_other"] = table.index == OTHER
    table = table.sort_values(["is_other", "jobs", "string"], ascending=[True, False, True])
    return table.drop(columns="is_other")
