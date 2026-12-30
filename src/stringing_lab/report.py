"""Turns results/ into the charts and numbers the report pages use. Run with `make report`.

The pages never contain a typed result. They ask for a value by name, such as
{{< var stock.AB.expected >}}, and this file writes those values.
"""

import argparse
import json
import re
import sys
from datetime import date
from html import escape
from pathlib import Path

from stringing_lab import charts
from stringing_lab.wording import broken_claims

SECTIONS = ("players", "stock", "returning", "demand")  # one finding each in the report
RESULT_FILES = (*SECTIONS, "business_change", "data_quality")


def percent(share: float) -> str:
    return f"{share * 100:.0f}%"


def long_date(text: str) -> str:
    day = date.fromisoformat(text)
    return f"{day:%B} {day.day}, {day.year}"


def long_month(text: str) -> str:
    return f"{date.fromisoformat(f'{text}-01'):%B %Y}"


def in_words(names: list[str]) -> str:
    """["AB", "BG65", "BG80"] becomes "AB, BG65 and BG80"."""
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def rate_values(rate: dict) -> dict:
    return {
        "count": rate["count"],
        "total": rate["total"],
        "rate": percent(rate["rate"]),
        "low": percent(rate["low"]),
        "high": percent(rate["high"]),
    }


def report_values(results: dict[str, dict]) -> dict:
    """Every number the pages mention, already formatted."""
    players, stock, returning, demand = (results[name] for name in SECTIONS)
    change, quality = results["business_change"], results["data_quality"]
    years = {
        f"y{row['year']}": {
            "jobs": row["jobs"],
            "customers": row["active_customers"],
            "new": row["new_customers"],
            "per_customer": row["jobs_per_active_customer"],
        }
        for row in change["years"]
    }
    within = returning["returned_within_days"]
    misses = {row["method"]: row["average_miss"] for row in demand["methods"]}
    all_earlier = next(
        row for row in demand["methods"] if row["method"] == "average_of_all_earlier_months"
    )
    past = stock["past_forecasts"]
    own, habits = players["customers_with_their_own"], players["customers_with_5_or_more_jobs"]
    to_stock = [row for row in stock["stock"]["strings"] if row["string"] != "Other"]
    return {
        "data": {
            "jobs": change["totals"]["jobs"],
            "customers": change["totals"]["customers"],
            "dated": change["totals"]["dated_jobs"],
            "first": long_date(change["first_date"]),
            "last": long_date(change["last_date"]),
            "first_month": long_month(change["first_date"][:7]),
            "last_month": long_month(change["last_date"][:7]),
        },
        "quality": {
            "rows": f"{quality['rows']:,}",
            "empty": f"{quality['empty_rows']:,}",
            "found": quality["jobs_found"],
            "rejected": quality["jobs_rejected"],
            "times": f"{quality['rows'] / quality['jobs_found']:.1f}",
        },
        "year": years,
        "setup": {
            **{
                name: {"count": row["count"], "total": row["total"], "rate": percent(row["rate"])}
                for name, row in own.items()
            },
            "latest": players["latest_setup_only"]["count"],
            "random": players["own_setup_if_dealt_at_random"],
            "different": players["different"],
        },
        "tension": {
            f"y{row['year']}": {
                "average": row["average"],
                "low": row["low"],
                "high": row["high"],
                "customers": row["customers"],
                "under": row["customers_under_28_pounds"],
                "tight": row["customers_at_28_or_more"],
            }
            for row in players["tension_by_year"]
        },
        "habits": {
            "customers": habits["customers"],
            "one_pound": habits["customers_within_1_pound"],
            "one_string": habits["customers_with_one_string"],
        },
        "stock": {
            "from": long_date(stock["stock"]["from"]),
            "through": long_date(stock["stock"]["through"]),
            "total": stock["stock"]["expected_sets_in_total"],
            "others": ", ".join(stock["stock"]["strings_in_other"]),
            "names": in_words([row["string"] for row in to_stock]),
            "count": len(to_stock),
            "second": {"name": to_stock[1]["string"], "expected": to_stock[1]["expected_sets"]},
            **{
                row["string"]: {
                    "expected": row["expected_sets"],
                    "low": row["low"],
                    "high": row["high"],
                    "customers": row["customers"],
                }
                for row in stock["stock"]["strings"]
            },
        },
        "share": {
            f"y{year['year']}": {
                row["string"]: {
                    "share": percent(row["share"]),
                    "jobs": row["jobs"],
                    "customers": row["customers"],
                }
                for row in year["strings"]
            }
            for year in stock["years"]
        },
        "reuse": rate_values(stock["reuse"]["all_repeat_visits"])
        | {"customers": stock["reuse"]["all_repeat_visits"]["customers"]},
        "stock_check": {
            "periods": past["periods"],
            "forecasts": past["forecasts"],
            "miss": past["average_miss"]["half_of_last_26_weeks"],
            "miss_last_13": past["average_miss"]["same_as_last_13_weeks"],
            "miss_all": past["average_miss"]["average_of_all_earlier_weeks"],
            "covered": past["range_check"]["covered"],
            "checked": past["range_check"]["checked"],
            "rate": percent(past["range_check"]["covered"] / past["range_check"]["checked"]),
        },
        "returned": {f"by_{days}": rate_values(rate) for days, rate in within.items()}
        | {
            "after_a_week": rate_values(returning["returned_between_8_and_180_days"]),
            "late": rate_values(returning["not_back_by_day_60_but_back_by_180"]),
            "share_by_60": percent(within["60"]["count"] / within["180"]["count"]),
            "first_2024": rate_values(returning["by_first_visit"]["2024"]),
            "first_later": rate_values(returning["by_first_visit"]["2025_and_later"]),
        },
        "gaps": {
            "visits": returning["days_between_visits"]["visits"],
            "median": f"{returning['days_between_visits']['median']:.0f}",
            "over_a_week": f"{returning['days_between_visits']['median_over_7_days']:.0f}",
        },
        "next_visit": {
            "predictions": returning["predicting_the_next_visit"]["predictions"],
            "own": f"{returning['predicting_the_next_visit']['typical_miss_own_median']:.0f}",
            "all": f"{returning['predicting_the_next_visit']['typical_miss_overall_median']:.0f}",
        },
        "month": {
            "expected": demand["jobs_per_month"]["expected"],
            "low": demand["jobs_per_month"]["low"],
            "high": demand["jobs_per_month"]["high"],
            "covered": demand["jobs_per_month"]["range_check"]["covered"],
            "checked": demand["jobs_per_month"]["range_check"]["checked"],
            "forecasts": demand["months_forecast"],
            "first": long_month(demand["first_forecast"]),
            "last": long_month(demand["last_forecast"]),
            "miss": misses["average_of_last_3_months"],
            "miss_all": misses["average_of_all_earlier_months"],
            "miss_year": misses["same_month_last_year"],
            "extra_low": f"{all_earlier['extra_miss_compared_with_best']['low']:.1f}",
            "extra_high": f"{all_earlier['extra_miss_compared_with_best']['high']:.1f}",
        },
    }


def alt_texts(results: dict[str, dict]) -> dict[str, str]:
    """Each chart in words, for readers who can't see it."""
    players, stock, returning, demand = (results[name] for name in SECTIONS)
    shares = "; ".join(
        f"{year['year']}: "
        + ", ".join(f"{row['string']} {percent(row['share'])}" for row in year["strings"])
        for year in (stock["years"][0], stock["years"][-1])
    )
    return {
        "stock": "Expected sets of string: "
        + ", ".join(
            f"{row['string']} {row['expected_sets']} (range {row['low']} to {row['high']})"
            for row in stock["stock"]["strings"]
        ),
        "own_setups": "Customers with a combination nobody else has used: "
        + ", ".join(
            f"{name.replace('_', ' ')} {percent(row['rate'])}"
            for name, row in players["customers_with_their_own"].items()
        ),
        "tensions": "Customers who have used each tension: "
        + ", ".join(f"{row['pounds']:g} pounds {row['customers']}" for row in players["tensions"]),
        "tension_by_year": "Average tension per customer: "
        + ", ".join(
            f"{row['year']} {row['average']} pounds (range {row['low']} to {row['high']})"
            for row in players["tension_by_year"]
        ),
        "loose_and_tight": "Customers by average tension: "
        + "; ".join(
            f"{row['year']}, {row['customers_under_28_pounds']} under 28 pounds and"
            f" {row['customers_at_28_or_more']} at 28 or more"
            for row in players["tension_by_year"]
        ),
        "string_shares": f"Share of jobs by string. {shares}",
        "returns": "New customers who had returned: "
        + ", ".join(
            f"{percent(rate['rate'])} within {days} days"
            for days, rate in returning["returned_within_days"].items()
        ),
        "forecast_misses": "Average miss in jobs per month: "
        + ", ".join(
            f"{row['method'].replace('_', ' ')} {row['average_miss']}" for row in demand["methods"]
        ),
    }


CHARTS = {
    "stock": (charts.stock, "stock"),
    "own_setups": (charts.own_setups, "players"),
    "tensions": (charts.tensions, "players"),
    "tension_by_year": (charts.tension_by_year, "players"),
    "loose_and_tight": (charts.loose_and_tight, "players"),
    "string_shares": (charts.string_shares, "stock"),
    "returns": (charts.returns, "returning"),
    "forecast_misses": (charts.forecast_misses, "demand"),
}


def picture(name: str, alt: str) -> str:
    """Raw HTML, so a phone downloads and shows its own version of the chart."""
    return (
        "```{=html}\n"
        f'<picture><source media="(max-width: 600px)" srcset="charts/{name}-phone.svg">'
        f'<img src="charts/{name}-laptop.svg" alt="{escape(alt)}"></picture>\n'
        "```\n"
    )


def update_readme(text: str, values: dict) -> str:
    """Rewrite the two README lines that hold results. GitHub can't fill them in for us."""
    data, stock, own = values["data"], values["stock"], values["setup"]["racket_string_and_tension"]
    lines = {
        r"\*\*\d+ of my \d+ customers .*": (
            f"**{own['count']} of my {own['total']} customers have used a mix of racket, string and"
            " tension that nobody else has.** For stock, AB comes first, with about"
            f" {stock['AB']['expected']} sets for the next three months, then"
            f" {stock['second']['name']} with about {stock['second']['expected']}."
        ),
        r"The data is \d+ jobs from \d+ customers, .*?\.": (
            f"The data is {data['jobs']} jobs from {data['customers']} customers,"
            f" {data['first_month']} to {data['last_month']}."
        ),
    }
    for pattern, line in lines.items():
        text, found = re.subn(f"^{pattern}", lambda _, line=line: line, text, flags=re.MULTILINE)
        if found != 1:
            raise ValueError(f"Expected one README line like: {line}")
    return text


def build(results_folder: Path, report_folder: Path, readme_chart: Path) -> dict:
    """Write everything the pages read, and return the values."""
    results = {
        name: json.loads((results_folder / f"{name}.json").read_text(encoding="utf-8"))
        for name in RESULT_FILES
    }
    changed = [
        name
        for name in SECTIONS
        if not (results[name]["holds"] and results[name]["holds_without_busiest_customer"])
    ]
    if changed:
        raise ValueError(
            "The data no longer supports the wording of the report. "
            f"Rewrite the section for: {', '.join(changed)}"
        )
    broken = broken_claims(results)
    if broken:
        raise ValueError(
            "These sentences in the report are no longer true:\n"
            + "\n".join(f"  - {claim}" for claim in broken)
            + "\nRewrite them in report/, and their checks in src/stringing_lab/wording.py."
        )

    folder = report_folder / "charts"
    folder.mkdir(exist_ok=True)
    alts = alt_texts(results)
    for name, (draw, question) in CHARTS.items():
        charts.save(draw, results[question], name, folder)
        (folder / f"_{name}.qmd").write_text(picture(name, alts[name]), encoding="utf-8")
    charts.save_social_card(results["players"], folder / "social-card.png")
    charts.save_readme_chart(results["players"], readme_chart)
    # Quarto reads this file by name. JSON is valid YAML.
    values = report_values(results)
    text = json.dumps(values, indent=2) + "\n"
    (report_folder / "_variables.yml").write_text(text, encoding="utf-8")
    return values


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare the report's charts and numbers.")
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--report", type=Path, default=Path("report"))
    parser.add_argument("--readme-chart", type=Path, default=Path("docs/setups-chart.svg"))
    parser.add_argument("--readme", type=Path, default=Path("README.md"))
    args = parser.parse_args()
    try:
        values = build(args.results, args.report, args.readme_chart)
        readme = update_readme(args.readme.read_text(encoding="utf-8"), values)
        args.readme.write_text(readme, encoding="utf-8")
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
