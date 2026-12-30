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


def test_one_new_job_is_enough_to_publish(add):
    conn = add(("A", "2026-12-22"), ("B", "2027-01-05"))
    assert update.data_problems(conn, published(), TODAY) == []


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


def test_a_string_containing_part_of_a_name_is_caught():
    names = ["Zedd Example", "Bo Sample"]
    assert update.strings_like_names({"AB for zedd", "BG80 P", "Ti"}, names) == 1
    assert update.strings_like_names({"AB", "BG65Ti"}, names) == 0


def test_two_updates_cannot_run_at_once(tmp_path, monkeypatch):
    monkeypatch.setattr(update, "LOCK", tmp_path / "lock")
    with update.only_one_update():
        with pytest.raises(update.Stop, match="already running"):
            with update.only_one_update():
                pass
