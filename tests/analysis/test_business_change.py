from stringing_lab.analysis.business_change import analyze, finding_holds


def jobs(customer, year, count):
    return [(customer, f"{year}-12-{day:02}", "BG80") for day in range(1, count + 1)]


def test_yearly_figures_match_a_hand_count(add_jobs):
    # 2024: A 6, B 3, C 1. 2025: A 1, D 1, and one undated job for E.
    conn = add_jobs(
        *jobs("A", 2024, 6),
        *jobs("B", 2024, 3),
        *jobs("C", 2024, 1),
        *jobs("A", 2025, 1),
        *jobs("D", 2025, 1),
        ("E", None, "BG80"),
    )
    result = analyze(conn)
    assert result["totals"] == {"jobs": 13, "customers": 5, "dated_jobs": 12}
    first, second = result["years"]
    assert first == {
        "year": 2024,
        "jobs": 10,
        "active_customers": 3,
        "new_customers": 3,
        "jobs_per_active_customer": 3.3,
        "top_10_share": 1.0,
        "busiest_30_percent_customers": 1,
        "busiest_30_percent_share": 0.6,
    }
    assert (second["jobs"], second["active_customers"], second["new_customers"]) == (2, 2, 1)
    assert result["quarters"] == [
        {"quarter": "2024 Q4", "jobs": 10, "customers": 3},
        {"quarter": "2025 Q4", "jobs": 2, "customers": 2},
    ]


def test_quarters_split_at_the_right_month(add_jobs):
    dates = ["2024-03-31", "2024-04-01", "2024-09-30", "2024-10-01", "2024-12-31"]
    result = analyze(add_jobs(*(("A", date, "BG80") for date in dates)))
    assert [(row["quarter"], row["jobs"]) for row in result["quarters"]] == [
        ("2024 Q1", 1),
        ("2024 Q2", 1),
        ("2024 Q3", 1),
        ("2024 Q4", 2),
    ]


def test_half_years_split_between_june_and_july(add_jobs):
    dates = ["2024-01-15", "2024-06-30", "2024-07-01", "2025-12-31"]
    result = analyze(add_jobs(*(("A", date, "BG80") for date in dates)))
    assert result["half_years"] == [
        {"half_year": "2024 H1", "jobs": 2, "customers": 1},
        {"half_year": "2024 H2", "jobs": 1, "customers": 1},
        {"half_year": "2025 H2", "jobs": 1, "customers": 1},
    ]


def test_customers_absent_in_2025(add_jobs):
    conn = add_jobs(
        ("A", "2024-02-01", "BG80"),  # one visit, two rackets
        ("A", "2024-02-01", "BG80"),
        ("B", "2024-02-01", "BG80"),  # last seen on May 31
        ("B", "2024-05-31", "BG80"),
        ("C", "2024-06-01", "BG80"),  # one visit, in June, then back in 2026
        ("C", "2026-01-01", "BG80"),
        ("D", "2024-02-01", "BG80"),  # came in 2025
        ("D", "2025-02-01", "BG80"),
        ("E", "2025-02-01", "BG80"),  # new in 2025
    )
    assert analyze(conn)["absent_in_2025"] == {
        "customers": 3,
        "customers_last_seen_by_end_of_may_2024": 2,
        "customers_with_one_visit_in_2024": 2,
    }


def test_top_10_share_leaves_out_the_eleventh_customer(add_jobs):
    # Ten customers with 2 jobs and one with 1: 20 of 21.
    rows = [row for customer in "ABCDEFGHIJ" for row in jobs(customer, 2024, 2)]
    result = analyze(add_jobs(*rows, *jobs("K", 2024, 1)))
    assert result["years"][0]["top_10_share"] == 0.952


def test_year_to_year_follows_the_same_customers(add_jobs):
    # Ten regulars drop from 2 jobs to 1. K strings once and leaves. L is new in 2025.
    regulars = "ABCDEFGHIJ"
    conn = add_jobs(
        *(row for customer in regulars for row in jobs(customer, 2024, 2)),
        *jobs("K", 2024, 1),
        *(row for customer in regulars for row in jobs(customer, 2025, 1)),
        *jobs("L", 2025, 4),
    )
    assert analyze(conn)["year_to_year"] == [
        {
            "year": 2024,
            "customers": 11,
            "customers_active_next_year": 10,
            "jobs": 21,
            "jobs_next_year": 10,
            "top_10": {"jobs": 20, "jobs_next_year": 10},
        }
    ]


def test_finding_fails_when_customers_did_not_grow(add_jobs):
    conn = add_jobs(*jobs("A", 2024, 2), *jobs("B", 2024, 1), *jobs("A", 2025, 1))
    assert finding_holds(analyze(conn)) is False


def test_unfinished_periods_are_left_out_until_their_final_month(add_jobs):
    # The data ends in May 2025: Q1 is finished, but Q2, the first half and the year aren't.
    conn = add_jobs(
        *jobs("A", 2024, 2),
        ("A", "2025-02-01", "BG80"),
        ("B", "2025-05-31", "BG80"),
    )
    result = analyze(conn)
    assert [row["year"] for row in result["years"]] == [2024]
    assert result["year_to_year"] == []
    assert [row["half_year"] for row in result["half_years"]] == ["2024 H2"]
    assert [row["quarter"] for row in result["quarters"]] == ["2024 Q4", "2025 Q1"]
    assert result["totals"]["jobs"] == 4


def test_a_half_year_counts_from_its_final_month(add_jobs):
    result = analyze(add_jobs(*jobs("A", 2024, 1), ("A", "2025-06-01", "BG80")))
    assert [row["half_year"] for row in result["half_years"]] == ["2024 H2", "2025 H1"]
