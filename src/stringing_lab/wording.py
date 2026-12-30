"""Checks that the sentences typed in the report are still true of the results.

Numbers update themselves, but words around them don't: "AB is highest" stays on the page
even if AB isn't. Each entry pairs a typed claim with the test it must pass. When you change
a claim in report/, change it here too.
"""

from collections.abc import Callable

Results = dict[str, dict]


def share(results: Results, year: int, string: str) -> float:
    """A string's share of a year's jobs, or 0 when it is counted in Other."""
    [row] = [row for row in results["stock"]["years"] if row["year"] == year]
    return next((each["share"] for each in row["strings"] if each["string"] == string), 0)


def own(results: Results, details: str) -> float:
    """The share of customers with their own combination of these details."""
    return results["players"]["customers_with_their_own"][details]["rate"]


def most_used_tensions(results: Results) -> list[dict]:
    return sorted(results["players"]["tensions"], key=lambda row: row["customers"], reverse=True)


def tension(results: Results, year: int) -> dict:
    return next(row for row in results["players"]["tension_by_year"] if row["year"] == year)


def extra_miss(results: Results, method: str) -> dict:
    rows = results["demand"]["methods"]
    return next(row["extra_miss_compared_with_best"] for row in rows if row["method"] == method)


def stock_miss(results: Results, method: str) -> float:
    return results["stock"]["past_forecasts"]["average_miss"][method]


def range_held(results: Results) -> float:
    check = results["stock"]["past_forecasts"]["range_check"]
    return check["covered"] / check["checked"]


def first_visit_rate(results: Results, group: str) -> float:
    return results["returning"]["by_first_visit"][group]["rate"]


YEARS = "The yearly comparisons cover 2024, 2025 and 2026"

CLAIMS: dict[str, Callable[[Results], bool]] = {
    "Each detail added to a setup sets more customers apart": lambda r: (
        own(r, "racket") < own(r, "racket_and_string") < own(r, "racket_string_and_tension")
    ),
    "Counting only the latest setup gives nearly the same answer": lambda r: (
        r["players"]["latest_setup_only"]["rate"] >= 0.9
    ),
    "Setups are at least as varied as strings and tensions dealt at random": lambda r: (
        r["players"]["own_setup_if_dealt_at_random"]
        <= r["players"]["customers_with_their_own"]["racket_string_and_tension"]["count"]
    ),
    "26, 27 and 28 pounds are the three most common tensions": lambda r: (
        {row["pounds"] for row in most_used_tensions(r)[:3]} == {26, 27, 28}
    ),
    "The average customer strings looser than in 2024, though the ranges overlap": lambda r: (
        max(tension(r, 2025)["average"], tension(r, 2026)["average"]) < tension(r, 2024)["average"]
        and tension(r, 2026)["high"] >= tension(r, 2024)["low"]
    ),
    "Customers under 28 pounds grew every year": lambda r: (
        tension(r, 2024)["customers_under_28_pounds"]
        < tension(r, 2025)["customers_under_28_pounds"]
        < tension(r, 2026)["customers_under_28_pounds"]
    ),
    "About as many customers string at 28 pounds or more as in 2024": lambda r: (
        abs(
            tension(r, 2026)["customers_at_28_or_more"]
            - tension(r, 2024)["customers_at_28_or_more"]
        )
        <= 3
    ),
    "AB is the string to stock first": lambda r: (
        r["stock"]["stock"]["strings"][0]["string"] == "AB"
    ),
    "Some strings are bought to order, and shown as Other": lambda r: (
        r["stock"]["stock"]["strings"][-1]["string"] == "Other"
    ),
    "AB had fewer than 5 customers in each year before 2026": lambda r: (
        share(r, 2024, "AB") == share(r, 2025, "AB") == 0
    ),
    "BG66U's share has more than halved since 2024": lambda r: (
        0 < share(r, 2026, "BG66U") < share(r, 2024, "BG66U") / 2
    ),
    "Recent use is a good guide to the next string": lambda r: (
        r["stock"]["reuse"]["all_repeat_visits"]["low"] > 0.5
    ),
    "Half of the last 26 weeks is the best stock forecast": lambda r: (
        stock_miss(r, "half_of_last_26_weeks")
        < min(
            stock_miss(r, "same_as_last_13_weeks"),
            stock_miss(r, "average_of_all_earlier_weeks"),
        )
    ),
    "The stock ranges held less often than the 80% they aim for": lambda r: range_held(r) < 0.8,
    "About half of new customers are back within 60 days": lambda r: (
        0.45 <= r["returning"]["returned_within_days"]["60"]["rate"] <= 0.55
    ),
    "Few customers return after 60 days": lambda r: (
        r["returning"]["not_back_by_day_60_but_back_by_180"]["rate"] < 0.25
    ),
    "The return rate is similar for customers from 2024 and later": lambda r: (
        abs(first_visit_rate(r, "2024") - first_visit_rate(r, "2025_and_later")) < 0.1
    ),
    "A customer's own habits don't predict their next visit better": lambda r: (
        r["returning"]["predicting_the_next_visit"]["typical_miss_own_median"]
        >= r["returning"]["predicting_the_next_visit"]["typical_miss_overall_median"]
    ),
    "The recent average isn't clearly better than the average of all earlier months": lambda r: (
        extra_miss(r, "average_of_all_earlier_months")["low"] <= 0
    ),
    "Last year's pattern is clearly the worst monthly forecast": lambda r: (
        extra_miss(r, "same_month_last_year")["low"] > 0
    ),
}


def broken_claims(results: Results) -> list[str]:
    """The claims that are no longer true. Every other claim relies on the first."""
    if [row["year"] for row in results["business_change"]["years"]] != [2024, 2025, 2026]:
        return [YEARS]
    return [claim for claim, is_true in CLAIMS.items() if not is_true(results)]
