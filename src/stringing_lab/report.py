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

QUESTIONS = ("business_change", "stock", "returning", "demand")
RESULT_FILES = (*QUESTIONS, "data_quality")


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
    change, stock, returning, demand = (results[name] for name in QUESTIONS)
    quality = results["data_quality"]
    years = {
        f"y{row['year']}": {
            "jobs": row["jobs"],
            "customers": row["active_customers"],
            "new": row["new_customers"],
            "per_customer": row["jobs_per_active_customer"],
            "top_10": percent(row["top_10_share"]),
            "busiest": percent(row["busiest_30_percent_share"]),
            "busiest_count": row["busiest_30_percent_customers"],
        }
        for row in change["years"]
    }
    pairs = {}
    for row in change["year_to_year"]:
        before, after = row["top_10"]["jobs"], row["top_10"]["jobs_next_year"]
        pairs[f"after_{row['year']}"] = {
            "before": before,
            "after": after,
            "fall": percent(1 - after / before),
            "customers": row["customers"],
            "returned": row["customers_active_next_year"],
        }
    within = returning["returned_within_days"]
    misses = {row["method"]: row["average_miss"] for row in demand["methods"]}
    all_earlier = next(
        row for row in demand["methods"] if row["method"] == "average_of_all_earlier_months"
    )
    past = stock["past_forecasts"]
    absent = change["absent_in_2025"]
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
        "half": {
            f"y{row['half_year']}".replace(" ", "_"): row["jobs"] for row in change["half_years"]
        },
        "busiest": pairs,
        "absent": {
            "total": absent["customers"],
            "by_may": absent["customers_last_seen_by_end_of_may_2024"],
            "one_visit": absent["customers_with_one_visit_in_2024"],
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
    change, stock, returning, demand = (results[name] for name in QUESTIONS)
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
        "jobs_over_time": "Jobs per half-year: "
        + ", ".join(f"{row['half_year']} {row['jobs']}" for row in change["half_years"]),
        "dependence": "Share of jobs: "
        + "; ".join(
            f"{row['year']}, busiest 30% of customers {percent(row['busiest_30_percent_share'])},"
            f" top 10 {percent(row['top_10_share'])}"
            for row in change["years"]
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
    "jobs_over_time": (charts.jobs_over_time, "business_change"),
    "dependence": (charts.dependence, "business_change"),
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
    data, stock, latest = values["data"], values["stock"], values["year"]["y2026"]
    lines = {
        r"\*\*Stock AB first: .*": (
            f"**Stock AB first: about {stock['AB']['expected']} sets for the next three months,"
            f" then {stock['second']['name']} with about {stock['second']['expected']}.**"
            " The business still depends on its regulars: in 2026,"
            f" {latest['busiest_count']} of {latest['customers']} customers brought"
            f" {latest['busiest']} of jobs."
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
        for name in QUESTIONS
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
    charts.save_social_card(results["stock"], folder / "social-card.png")
    charts.save_readme_chart(results["stock"], readme_chart)
    # Quarto reads this file by name. JSON is valid YAML.
    values = report_values(results)
    text = json.dumps(values, indent=2) + "\n"
    (report_folder / "_variables.yml").write_text(text, encoding="utf-8")
    return values


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare the report's charts and numbers.")
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--report", type=Path, default=Path("report"))
    parser.add_argument("--readme-chart", type=Path, default=Path("docs/stock-chart.svg"))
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
