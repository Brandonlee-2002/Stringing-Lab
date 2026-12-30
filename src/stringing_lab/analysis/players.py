"""The main question: how different is each player's setup?

A setup is a racket, a string and a tension. A customer has a setup of their own when no
other customer in the data has ever used that exact combination.
"""

import random
import sqlite3

import pandas as pd

from stringing_lab.analysis.stats import SMALLEST_GROUP, bootstrap_range, has_reached
from stringing_lab.db import analysis_queries as queries

SETUP = ["racket", "string", "tension"]
SHUFFLES = 200
JOBS_TO_JUDGE_HABITS = 5
TIGHT = 28  # pounds


def analyze(conn: sqlite3.Connection) -> dict:
    jobs = queries.setups(conn)
    total = jobs["customer_id"].nunique()
    users = jobs.groupby(SETUP)["customer_id"].nunique()
    latest = jobs.groupby("customer_id").tail(1)  # jobs are sorted oldest first
    regular = jobs.groupby("customer_id").filter(lambda own: len(own) >= JOBS_TO_JUDGE_HABITS)
    habits = regular.groupby("customer_id").agg(
        strings=("string", "nunique"), lowest=("tension", "min"), highest=("tension", "max")
    )
    tensions = jobs.groupby("tension")["customer_id"].nunique()
    return {
        "question": "How different is each player's setup?",
        "different": {
            "rackets": jobs["racket"].nunique(),
            "strings": jobs["string"].nunique(),
            "tensions": jobs["tension"].nunique(),
            "setups": len(users),
            "setups_with_one_user": int((users == 1).sum()),
        },
        "customers_with_their_own": {
            "racket": share(own_choice(jobs, ["racket"]), total),
            "racket_and_string": share(own_choice(jobs, ["racket", "string"]), total),
            "racket_string_and_tension": share(own_choice(jobs, SETUP), total),
        },
        "latest_setup_only": share(own_choice(latest, SETUP), total),
        "own_setup_if_dealt_at_random": round(dealt_at_random(jobs)),
        "tensions": [
            {"pounds": float(pounds), "customers": int(customers)}
            for pounds, customers in tensions.items()
            if customers >= SMALLEST_GROUP
        ],
        "tension_by_year": tension_by_year(jobs),
        "customers_with_5_or_more_jobs": {
            "customers": len(habits),
            "customers_within_1_pound": int((habits["highest"] - habits["lowest"] <= 1).sum()),
            "customers_with_one_string": int((habits["strings"] == 1).sum()),
        },
        "notes": [
            "Someone with more jobs has more chances to use a combination nobody else has."
            " Counting only each customer's latest setup removes that advantage.",
            "Many combinations are possible, so some would be one of a kind by chance. The random"
            " figure deals the same strings and tensions out to the same rackets.",
            "Tension by year averages each customer first, so regulars count once.",
            "A tension used by fewer than 5 customers is not listed.",
        ],
    }


def finding_holds(result: dict) -> bool:
    """At least 9 in 10 customers have a setup of their own."""
    return result["customers_with_their_own"]["racket_string_and_tension"]["rate"] >= 0.9


def tension_by_year(jobs: pd.DataFrame) -> list[dict]:
    """The average customer's tension each year, and how many string at 28 pounds or more."""
    dated = jobs.dropna(subset="strung_on")
    last = dated["strung_on"].max()
    years = []
    for year, group in dated.groupby(dated["strung_on"].dt.year):
        if not has_reached(last, year, 12):
            continue
        own = group.groupby("customer_id")["tension"].mean()
        low, high = bootstrap_range(own.tolist(), lambda drawn: sum(drawn) / len(drawn))
        years.append(
            {
                "year": int(year),
                "customers": len(own),
                "average": round(float(own.mean()), 1),
                "low": round(low, 1),
                "high": round(high, 1),
                "customers_under_28_pounds": int((own < TIGHT).sum()),
                "customers_at_28_or_more": int((own >= TIGHT).sum()),
            }
        )
    return years


def share(count: int, total: int) -> dict:
    return {"count": count, "total": total, "rate": round(count / total, 3)}


def own_choice(jobs: pd.DataFrame, details: list[str]) -> int:
    """How many customers have a combination of these details that nobody else has."""
    users = jobs.groupby(details)["customer_id"].transform("nunique")
    return int(jobs.loc[users == 1, "customer_id"].nunique())


def dealt_at_random(jobs: pd.DataFrame) -> float:
    """The average result when strings and tensions are shuffled between jobs."""
    generator = random.Random(2026)  # fixed, so results/ only changes when the data does
    counts = []
    for _ in range(SHUFFLES):
        shuffled = jobs.assign(
            string=generator.sample(jobs["string"].tolist(), len(jobs)),
            tension=generator.sample(jobs["tension"].tolist(), len(jobs)),
        )
        counts.append(own_choice(shuffled, SETUP))
    return sum(counts) / SHUFFLES
