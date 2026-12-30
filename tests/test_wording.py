import json
from pathlib import Path

import pytest

from stringing_lab import report, wording

RESULTS = Path(__file__).parents[1] / "results"


@pytest.fixture
def results():
    return {
        name: json.loads((RESULTS / f"{name}.json").read_text()) for name in report.RESULT_FILES
    }


def test_every_claim_is_true_of_the_published_results(results):
    assert wording.broken_claims(results) == []


def test_only_the_broken_claim_is_reported(results):
    results["returning"]["returned_within_days"]["60"]["rate"] = 0.62
    assert wording.broken_claims(results) == ["About half of new customers are back within 60 days"]


def test_a_string_folded_into_other_breaks_its_claim(results):
    latest = results["stock"]["years"][-1]
    latest["strings"] = [row for row in latest["strings"] if row["string"] != "BG66U"]
    assert wording.broken_claims(results) == ["BG66U's share has more than halved since 2024"]


def test_a_new_year_needs_new_wording(results):
    results["business_change"]["years"].append({"year": 2027})
    assert wording.broken_claims(results) == [wording.YEARS]
