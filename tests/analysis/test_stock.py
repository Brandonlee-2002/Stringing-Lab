import pandas as pd
import pytest

from stringing_lab.analysis import stock

EVERYONE = "ABCDE"


def test_reuse_compares_each_visit_with_the_one_before(add_jobs):
    conn = add_jobs(
        ("A", "2024-01-01", "BG80"),
        ("A", "2024-01-03", "BG80"),  # reused, 2 days later
        ("A", "2024-02-01", "AB"),  # changed
        ("A", "2024-03-01", "AB"),  # one of two strings reused
        ("A", "2024-03-01", "BG65"),
        ("B", "2024-01-01", "AB"),
        ("B", "2024-02-01", "BG80"),  # changed
        ("C", "2024-01-01", "AB"),  # never returned
    )
    result = stock.reuse(conn)
    everything, later = result["all_repeat_visits"], result["more_than_7_days_apart"]
    assert (everything["count"], everything["total"], everything["customers"]) == (2, 4, 2)
    assert everything["rate"] == 0.5
    assert (later["count"], later["total"]) == (1, 3)


def test_string_shares_by_year(add_jobs):
    conn = add_jobs(
        *((customer, "2024-05-01", "BG80") for customer in EVERYONE),
        *((customer, "2024-12-31", "AB") for customer in EVERYONE),
        *((customer, "2025-12-01", "AB") for customer in EVERYONE),
    )
    first, second = stock.use_by_year(conn)
    assert first == {
        "year": 2024,
        "jobs": 10,
        "strings": [
            {"string": "AB", "jobs": 5, "customers": 5, "share": 0.5},
            {"string": "BG80", "jobs": 5, "customers": 5, "share": 0.5},
        ],
    }
    assert second["strings"] == [{"string": "AB", "jobs": 5, "customers": 5, "share": 1.0}]


def test_an_unfinished_year_has_no_string_shares(add_jobs):
    # One customer in January would otherwise stop the whole analysis.
    conn = add_jobs(
        *((customer, "2024-12-31", "AB") for customer in EVERYONE),
        ("A", "2025-01-02", "AB"),
    )
    assert [year["year"] for year in stock.use_by_year(conn)] == [2024]


def test_finding_can_be_checked_when_a_string_is_folded_into_other():
    def year(**shares):
        return {"strings": [{"string": name, "share": share} for name, share in shares.items()]}

    result = {"years": [year(BG66U=0.3, Other=0.7), year(AB=0.4, Other=0.6)]}
    assert stock.finding_holds(result) is True


def weekly_jobs(weeks, string="BG80"):
    """Five jobs every week, ending December 28, 2026. Two sets of customers take turns."""
    last = pd.Timestamp("2026-12-28")
    return [
        (customer, (last - pd.Timedelta(weeks=week)).date().isoformat(), string)
        for week in range(weeks)
        for customer in ("ABCDE" if week % 2 else "FGHIJ")
    ]


def test_steady_demand_is_forecast_exactly(add_jobs):
    # 5 jobs a week for a year. 13 weeks need 65 sets, and no past forecast missed.
    conn = add_jobs(*weekly_jobs(53))
    past = stock.past_forecasts(conn)
    assert past["half_of_last_26_weeks"].tolist() == past["actual"].tolist() == [65, 65]
    assert past["same_as_last_13_weeks"].tolist() == [65, 65]


def test_past_forecasts_never_see_later_jobs(add_jobs):
    # 27 quiet weeks at 5 a week, then 13 busy weeks at 10 a week.
    rows = weekly_jobs(40) + weekly_jobs(13)
    past = stock.past_forecasts(add_jobs(*rows))
    [latest] = past.to_dict("records")
    assert latest["actual"] == 130
    assert latest["half_of_last_26_weeks"] == 65
    assert stock.average_miss(past, "half_of_last_26_weeks") == 65


def test_stock_period_is_the_13_weeks_after_the_data(add_jobs):
    conn = add_jobs(*weekly_jobs(53))
    result = stock.analyze(conn)["stock"]
    assert (result["from"], result["through"]) == ("2026-12-29", "2027-03-29")
    assert result["strings"] == [
        {"string": "BG80", "customers": 10, "expected_sets": 65, "low": 65, "high": 65}
    ]


def test_scaled_misses_divide_by_the_square_root():
    past = pd.DataFrame({"actual": [15, 0], "half_of_last_26_weeks": [9, 4]})
    assert stock.scaled_misses(past).tolist() == [2, -2]  # 6 / 3 and -4 / 2


def test_range_check_uses_only_earlier_periods():
    # Five known misses from -2 to 2 give a range of -1.6 to 1.6. Then 1 holds and 3 does not.
    past = pd.DataFrame(
        {
            "cutoff": [1] * 5 + [2] * 2,
            "half_of_last_26_weeks": [1] * 7,
            "actual": [-1, 0, 1, 2, 3, 2, 4],
        }
    )
    assert stock.range_check(past) == (1, 2)


@pytest.mark.parametrize(("value", "expected"), [(4.5, 5), (4.4, 4), (0, 0)])
def test_whole_rounds_halves_up(value, expected):
    assert stock.whole(value) == expected
