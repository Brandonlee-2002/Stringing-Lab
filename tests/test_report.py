import json
import re
from pathlib import Path

import pytest

from stringing_lab import report

ROOT = Path(__file__).parents[1]
PAGES = sorted((ROOT / "report").glob("*.qmd"))


@pytest.fixture
def results():
    return {
        name: json.loads((ROOT / "results" / f"{name}.json").read_text())
        for name in report.RESULT_FILES
    }


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_every_number_a_page_asks_for_exists(page, results):
    values = report.report_values(results)
    names = re.findall(r"{{< var (\S+) >}}", page.read_text())
    assert names
    for name in names:
        value = values
        for part in name.split("."):
            assert not part[0].isdigit(), f"Quarto can't look up {name}"
            assert part in value, f"{page.name} asks for {name}"
            value = value[part]


def test_page_values_match_the_results(results):
    values = report.report_values(results)
    results["business_change"]["year_to_year"][0]["top_10"] = {"jobs": 200, "jobs_next_year": 50}
    changed = report.report_values(results)
    assert changed["busiest"]["after_2024"]["fall"] == "75%"
    assert values["data"]["jobs"] == results["business_change"]["totals"]["jobs"]


def test_every_chart_is_drawn_for_phones_and_laptops_with_alt_text(tmp_path):
    report.build(ROOT / "results", tmp_path, tmp_path / "readme.svg")
    assert (tmp_path / "readme.svg").exists()
    assert (tmp_path / "charts" / "social-card.png").exists()
    for name in report.CHARTS:
        for size in ("phone", "laptop"):
            assert (tmp_path / "charts" / f"{name}-{size}.svg").stat().st_size > 1000
        assert 'alt=""' not in (tmp_path / "charts" / f"_{name}.qmd").read_text()


def test_report_stops_when_a_finding_no_longer_holds(tmp_path, results):
    results["stock"]["holds"] = False
    for name, result in results.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(result))
    with pytest.raises(ValueError, match="stock"):
        report.build(tmp_path, tmp_path, tmp_path / "readme.svg")


def test_readme_finding_matches_the_results(results):
    """The README can't ask for values by name. `make report` rewrites it, so it must match."""
    readme = (ROOT / "README.md").read_text()
    assert report.update_readme(readme, report.report_values(results)) == readme


def test_readme_numbers_follow_the_results(results):
    results["business_change"]["totals"] |= {"jobs": 700, "customers": 105}
    results["business_change"]["last_date"] = "2027-02-03"
    results["stock"]["stock"]["strings"][1] |= {"string": "BG65", "expected_sets": 14}
    readme = (ROOT / "README.md").read_text()
    changed = report.update_readme(readme, report.report_values(results))
    assert "The data is 700 jobs from 105 customers, January 2024 to February 2027." in changed
    assert "then BG65 with about 14.**" in changed
    assert len(changed.splitlines()) == len(readme.splitlines())


def test_readme_update_stops_when_a_line_is_missing(results):
    with pytest.raises(ValueError, match="README"):
        report.update_readme("Nothing here", report.report_values(results))


def test_names_are_joined_in_words():
    assert report.in_words(["AB"]) == "AB"
    assert report.in_words(["AB", "BG65", "BG80"]) == "AB, BG65 and BG80"


def test_report_stops_when_a_typed_sentence_is_no_longer_true(tmp_path, results):
    results["stock"]["stock"]["strings"][0]["string"] = "BG65"
    for name, result in results.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(result))
    with pytest.raises(ValueError, match="AB is the string to stock first"):
        report.build(tmp_path, tmp_path, tmp_path / "readme.svg")
