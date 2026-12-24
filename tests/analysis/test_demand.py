import pandas as pd

from stringing_lab.analysis import demand
from stringing_lab.db import analysis_queries


def months(*counts, start="2024-01"):
    return pd.Series(counts, index=pd.period_range(start, periods=len(counts), freq="M"))


def test_each_method_forecasts_from_earlier_months_only():
    # January is 8, the next eight months are 4, then 1, 2, 3. The month to forecast is 10.
    past = demand.past_forecasts(months(8, *[4] * 8, 1, 2, 3, 10))
    assert past.to_dict("records") == [
        {
            "actual": 10,
            "average_of_last_3_months": 2,
            "average_of_all_earlier_months": 46 / 12,
            "same_as_last_month": 3,
            "same_month_last_year": 8,
        }
    ]
    assert str(past.index[0]) == "2025-01"


def test_unfinished_last_month_is_left_out():
    counts = months(5, 6)
    assert len(demand.complete_months(counts, pd.Timestamp("2024-02-28"))) == 1
    assert len(demand.complete_months(counts, pd.Timestamp("2024-02-29"))) == 2


def test_month_with_no_jobs_counts_as_zero(add_jobs):
    conn = add_jobs(("A", "2024-01-31", "BG80"), ("A", "2024-03-01", "BG80"))
    assert analysis_queries.jobs_by_month(conn).tolist() == [1, 0, 1]


def test_range_check_uses_only_earlier_misses():
    # Eight misses from -4 to 3 give a range of -3.3 to 2.3. Then 2 holds.
    # With that 2 included the range is -3.2 to 2.2, so 9 does not.
    assert demand.range_check(pd.Series([-4, -3, -2, -1, 0, 1, 2, 3, 2, 9])) == (1, 2)


def test_average_miss_and_expected_jobs(add_jobs):
    # Two jobs a month for 14 months, so every method is exactly right.
    rows = [
        ("A", f"{month}-{day}", "BG80")
        for month in pd.period_range("2024-01", periods=14, freq="M")
        for day in ("05", "28")
    ]
    result = demand.analyze(add_jobs(*rows))
    assert result["months_forecast"] == 2
    assert {row["average_miss"] for row in result["methods"]} == {0}
    assert result["jobs_per_month"]["expected"] == 2
