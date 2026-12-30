import pytest

from stringing_lab.analysis import players
from stringing_lab.db import queries


@pytest.fixture
def add_setups(conn):
    """Add jobs from (customer, racket, string, tension) rows, one a day."""

    def add(*rows):
        for number, (customer, racket, string, tension) in enumerate(rows, start=1):
            queries.insert_job(
                conn,
                job_number=number,
                customer=customer,
                racket=racket,
                string=string,
                tension=tension,
                status="picked_up",
                strung_on=f"2024-01-{number:02}",
                is_paid=True,
            )
        return conn

    return add


def test_own_setups_match_a_hand_count(add_setups):
    # A and B share a setup. A also has one of its own. C differs from them only in tension.
    result = players.analyze(
        add_setups(
            ("A", "R1", "AB", 27),
            ("B", "R1", "AB", 27),
            ("A", "R1", "BG80", 26),
            ("A", "R1", "BG80", 26),
            ("C", "R1", "AB", 25),
        )
    )
    own = result["customers_with_their_own"]
    assert own["racket"]["count"] == 0
    assert own["racket_and_string"]["count"] == 1  # A, with BG80
    assert own["racket_string_and_tension"] == {"count": 2, "total": 3, "rate": 0.667}
    assert result["different"] == {
        "rackets": 1,
        "strings": 2,
        "tensions": 3,
        "setups": 3,
        "setups_with_one_user": 2,
    }


def test_latest_setup_ignores_earlier_ones(add_setups):
    # A had a setup of its own once, but its latest is the same as B's.
    result = players.analyze(
        add_setups(("A", "R2", "AB", 25), ("A", "R1", "AB", 27), ("B", "R1", "AB", 27))
    )
    assert result["customers_with_their_own"]["racket_string_and_tension"]["count"] == 1
    assert result["latest_setup_only"]["count"] == 0


def test_habits_count_only_customers_with_5_jobs(add_setups):
    result = players.analyze(
        add_setups(
            *[("A", "R1", "AB", 26)] * 4,
            ("A", "R1", "AB", 27),
            *[("B", "R1", "AB", 24)] * 4,
            ("B", "R1", "BG80", 26),
            *[("C", "R1", "AB", 26)] * 4,
        )
    )
    assert result["customers_with_5_or_more_jobs"] == {
        "customers": 2,
        "customers_within_1_pound": 1,
        "customers_with_one_string": 1,
    }


def test_tensions_leave_out_small_groups(add_setups):
    everyone = [(customer, "R1", "AB", 27) for customer in "ABCDE"]
    result = players.analyze(add_setups(*everyone, ("A", "R1", "AB", 22)))
    assert result["tensions"] == [{"pounds": 27.0, "customers": 5}]


def test_random_dealing_changes_nothing_when_every_job_is_the_same_string(add_setups):
    # Only the racket differs, so shuffling can't change who has their own.
    result = players.analyze(
        add_setups(("A", "R1", "AB", 27), ("B", "R2", "AB", 27), ("C", "R2", "AB", 27))
    )
    assert result["own_setup_if_dealt_at_random"] == 1


def test_tension_by_year_counts_each_customer_once(conn):
    # 2024: A averages 27 over three jobs, B is at 28. 2025 stops in March, so it is left out.
    rows = [
        ("A", "2024-01-01", 26),
        ("A", "2024-02-01", 27),
        ("A", "2024-03-01", 28),
        ("B", "2024-12-01", 28),
        ("B", "2025-03-01", 20),
        ("C", None, 20),
    ]
    for number, (customer, strung_on, tension) in enumerate(rows, start=1):
        queries.insert_job(
            conn,
            job_number=number,
            customer=customer,
            racket="R1",
            string="AB",
            tension=tension,
            status="picked_up",
            strung_on=strung_on,
            is_paid=True,
        )
    [year] = players.analyze(conn)["tension_by_year"]
    assert (year["year"], year["customers"], year["average"]) == (2024, 2, 27.5)
    assert (year["low"], year["high"]) == (27.0, 28.0)
    assert (year["customers_under_28_pounds"], year["customers_at_28_or_more"]) == (1, 1)
