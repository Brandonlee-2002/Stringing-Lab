import pandas as pd
import pytest

from stringing_lab.analysis import returning


@pytest.fixture
def result(add_jobs):
    # The last date is December 27, 2025, so a first visit counts through June 30.
    return returning.analyze(
        add_jobs(
            ("A", "2024-12-01", "BG80"),
            ("A", "2024-12-31", "BG80"),  # day 30
            ("B", "2024-12-01", "BG80"),
            ("B", "2024-12-04", "BG80"),  # day 3, probably the same drop-off
            ("C", "2025-01-01", "BG80"),
            ("C", "2025-06-30", "BG80"),  # day 180
            ("D", "2025-01-01", "BG80"),
            ("D", "2025-07-01", "BG80"),  # day 181, too late
            ("E", "2025-06-30", "BG80"),  # never returned, exactly 180 days of data
            ("F", "2025-07-01", "BG80"),  # only 179 days of data, not counted
            ("F", "2025-07-02", "BG80"),
            ("G", "2025-12-27", "BG80"),
        )
    )


def counts(rate):
    return rate["count"], rate["total"]


def test_return_rate_counts_only_customers_with_180_days_of_data(result):
    within = result["returned_within_days"]
    assert {days: counts(rate) for days, rate in within.items()} == {
        "30": (2, 5),
        "60": (2, 5),
        "180": (3, 5),
    }


def test_return_in_the_first_week_is_left_out_of_the_second_rate(result):
    assert counts(result["returned_between_8_and_180_days"]) == (2, 5)


def test_late_returns_are_counted_among_those_not_back_by_day_60(result):
    assert counts(result["not_back_by_day_60_but_back_by_180"]) == (1, 3)


def test_customers_are_grouped_by_the_year_of_their_first_visit(result):
    groups = {years: counts(rate) for years, rate in result["by_first_visit"].items()}
    assert groups == {"2024": (2, 2), "2025_and_later": (1, 3)}


def test_two_rackets_on_one_day_are_one_visit(add_jobs):
    conn = add_jobs(
        ("A", "2024-01-01", "BG80"),
        ("A", "2024-01-01", "AB"),
        ("A", "2024-01-11", "AB"),
        ("A", "2024-01-14", "AB"),
    )
    assert returning.gap_summary(returning.visit_dates(conn)) == {
        "visits": 3,
        "gaps": 2,
        "median": 6.5,
        "median_over_7_days": 10,
        "gaps_of_7_days_or_less": 1,
    }


def test_next_visit_prediction_needs_4_earlier_visits_and_uses_only_the_past():
    # A's gaps are 10, 10, 10 then 30. B's one gap of 2 ends before A's fourth visit.
    # Own median 10 misses by 20. Everyone's median of 10, 10, 10, 2 also misses by 20.
    # C's gap of 100 ends after the prediction, so it must not count.
    visits = pd.DataFrame(
        [
            ("A", "2024-01-01", None),
            ("A", "2024-01-11", 10),
            ("A", "2024-01-21", 10),
            ("A", "2024-01-31", 10),
            ("A", "2024-03-01", 30),
            ("B", "2024-01-01", None),
            ("B", "2024-01-03", 2),
            ("C", "2024-01-01", None),
            ("C", "2024-04-10", 100),
        ],
        columns=["customer_id", "visit_on", "days"],
    )
    visits["visit_on"] = pd.to_datetime(visits["visit_on"])
    assert returning.prediction_check(visits) == {
        "predictions": 1,
        "customers": 1,
        "typical_miss_own_median": 20,
        "typical_miss_overall_median": 20,
        "average_miss_own_median": 20,
        "average_miss_overall_median": 20,
    }
