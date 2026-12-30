import json
from datetime import date

import pytest

from stringing_lab import update
from stringing_lab.db import queries

TODAY = date(2027, 2, 1)


def published(jobs=1, last="2026-12-22"):
    return {"totals": {"jobs": jobs}, "last_date": last}


@pytest.fixture
def add(conn):
    def add_jobs(*rows):
        for number, (customer, strung_on) in enumerate(rows, start=1):
            queries.insert_job(
                conn,
                job_number=number,
                customer=customer,
                racket="AX99",
                string="AB",
                tension=26,
                status="picked_up",
                strung_on=strung_on,
                is_paid=True,
            )
        return conn

    return add_jobs


def test_new_jobs_from_five_customers_can_be_published(add):
    conn = add(*((name, "2027-01-05") for name in "ABCDE"))
    assert update.data_problems(conn, published(), TODAY) == []


def test_new_jobs_from_four_customers_must_wait(add):
    # E's job is from the last day already published, so it isn't new.
    conn = add(*((name, "2027-01-05") for name in "ABCDA"), ("E", "2026-12-22"))
    [problem] = update.data_problems(conn, published(), TODAY)
    assert "Fewer than 5 customers" in problem


def test_a_future_date_stops_the_update(add):
    conn = add(*((name, "2027-02-02") for name in "ABCDE"))
    [problem] = update.data_problems(conn, published(), TODAY)
    assert "future" in problem


def test_an_old_export_stops_the_update(add):
    conn = add(("A", "2026-12-01"))
    fewer, older = update.data_problems(conn, published(jobs=2), TODAY)
    assert "1 jobs, but the site already shows 2" in fewer
    assert "older" in older


def test_names_are_found_as_whole_words_in_any_case():
    names = ["Customer A", "Bo", "Zed"]
    assert update.count_names(names, 'strings: "AB for customer a"') == 1
    assert update.count_names(names, "Both, Bowl, customer ab") == 0


def test_summary_shows_changes_and_new_strings():
    before = update.read_results()
    after = json.loads(json.dumps(before))
    after["business_change"]["totals"]["jobs"] += 14
    after["stock"]["stock"]["strings_in_other"].append("New String")
    text = update.summary(before, after)
    jobs = before["business_change"]["totals"]["jobs"]
    assert f"{jobs}  ->  {jobs + 14}" in text
    assert "New String" in text
    assert text.count("no change") == 5


def test_a_failed_command_stops_with_its_output():
    with pytest.raises(update.Stop, match="bad news"):
        update.run("sh", "-c", "echo bad news; exit 1")


def test_no_answer_means_no(monkeypatch):
    def no_keyboard(_):
        raise EOFError

    monkeypatch.setattr("builtins.input", no_keyboard)
    assert update.confirmed() is False
    monkeypatch.setattr("builtins.input", lambda _: "")
    assert update.confirmed() is False
    monkeypatch.setattr("builtins.input", lambda _: "y")
    assert update.confirmed() is True


def test_the_pull_request_link_is_found_among_other_lines():
    link = "https://github.com/someone/repo/pull/12"
    output = f"{link}\nhint: to wait for this, use:\n    gh event listen --resource {link}"
    assert update.first_link(output) == link
    with pytest.raises(update.Stop, match="link"):
        update.first_link("hint: nothing here")
