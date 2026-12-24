import pytest

from stringing_lab.importer.parse import parse_file


@pytest.fixture
def parse(write_csv):
    return lambda *rows: parse_file(write_csv(*rows))


def outcomes(parsed):
    return [(issue.job_number, issue.field, issue.outcome) for issue in parsed.issues]


def test_clean_row_imports_with_no_issues(parse, make_row):
    parsed = parse(make_row(1, Tension="26.5"))
    [job] = parsed.jobs
    assert parsed.issues == []
    assert (job.job_number, job.customer, job.racket, job.string) == (
        1,
        "Customer A",
        "AX99",
        "BG80",
    )
    assert job.tension == 26.5
    assert job.strung_on == "2024-01-05"
    assert job.status == "picked_up"
    assert job.is_paid is True


def test_wrong_year_on_jobs_225_to_229_is_corrected(parse, make_row):
    parsed = parse(*(make_row(n, Date_Completed="12/20/2025") for n in range(224, 231)))
    dates = {job.job_number: job.strung_on for job in parsed.jobs}
    assert dates == {
        224: "2025-12-20",
        225: "2024-12-20",
        226: "2024-12-20",
        227: "2024-12-20",
        228: "2024-12-20",
        229: "2024-12-20",
        230: "2025-12-20",
    }
    corrected = [issue for issue in parsed.issues if issue.outcome == "corrected"]
    assert [issue.job_number for issue in corrected] == [225, 226, 227, 228, 229]
    assert corrected[0].original_value == "12/20/2025"
    assert corrected[0].corrected_value == "2024-12-20"


def test_already_fixed_year_is_left_alone(parse, make_row):
    parsed = parse(make_row(225, Date_Completed="12/20/2024"))
    assert parsed.jobs[0].strung_on == "2024-12-20"
    assert parsed.issues == []


def test_misspelled_string_nbg95_is_corrected(parse, make_row):
    parsed = parse(make_row(1, String="NBg95"))
    assert parsed.jobs[0].string == "NBG95"
    [issue] = parsed.issues
    assert (issue.original_value, issue.corrected_value) == ("NBg95", "NBG95")


def test_extra_spaces_in_product_names_are_removed_and_reported(parse, make_row):
    parsed = parse(make_row(1, Racket="AX88D Pro ", String=" BG65"))
    assert (parsed.jobs[0].racket, parsed.jobs[0].string) == ("AX88D Pro", "BG65")
    assert [(i.original_value, i.corrected_value) for i in parsed.issues] == [
        ("AX88D Pro ", "AX88D Pro"),
        (" BG65", "BG65"),
    ]


def test_extra_spaces_in_a_customer_name_are_reported_without_the_name(parse, make_row):
    parsed = parse(make_row(1, Name="Customer A "))
    assert parsed.jobs[0].customer == "Customer A"
    assert outcomes(parsed) == [(1, "customer", "corrected")]
    assert "Customer" not in repr(parsed.issues)


@pytest.mark.parametrize("text", ["2/29/25", "2/29/2025", "13/1/2024", "1/5/24", "soon"])
def test_impossible_date_is_rejected_not_guessed(parse, make_row, text):
    parsed = parse(make_row(1, Date_Completed=text), make_row(2))
    assert [job.job_number for job in parsed.jobs] == [2]
    [issue] = parsed.issues
    assert (issue.outcome, issue.original_value) == ("rejected", text)
    assert "spreadsheet row 2" in issue.reason


def test_real_leap_day_is_accepted(parse, make_row):
    assert parse(make_row(1, Date_Completed="2/29/2024")).jobs[0].strung_on == "2024-02-29"


def test_duplicate_job_number_rejects_the_later_row(parse, make_row):
    parsed = parse(make_row(7, Racket="AX99"), make_row(7, Racket="NF800"))
    assert [job.racket for job in parsed.jobs] == ["AX99"]
    assert outcomes(parsed) == [(7, "job_number", "rejected")]


def test_blank_date_not_picked_up_is_received_without_an_issue(parse, make_row):
    parsed = parse(make_row(641, Date_Completed="", Picked_up="FALSE"))
    assert (parsed.jobs[0].status, parsed.jobs[0].strung_on) == ("received", None)
    assert parsed.issues == []


def test_blank_date_but_picked_up_is_imported_with_a_warning(parse, make_row):
    parsed = parse(make_row(1, Date_Completed="", Picked_up="TRUE"))
    assert (parsed.jobs[0].status, parsed.jobs[0].strung_on) == ("picked_up", None)
    assert outcomes(parsed) == [(1, "strung_on", "warned")]


def test_date_without_pickup_is_strung(parse, make_row):
    assert parse(make_row(1, Picked_up="FALSE")).jobs[0].status == "strung"


def test_date_more_than_60_days_back_is_imported_with_a_warning(parse, make_row):
    parsed = parse(
        make_row(1, Date_Completed="3/2/2024"),
        make_row(2, Date_Completed="1/1/2024"),  # 61 days back
        make_row(3, Date_Completed="1/1/2024"),  # same as the job before it
    )
    assert len(parsed.jobs) == 3
    assert outcomes(parsed) == [(2, "strung_on", "warned")]


def test_date_exactly_60_days_back_is_normal(parse, make_row):
    parsed = parse(
        make_row(1, Date_Completed="3/1/2024"),
        make_row(2, Date_Completed="", Picked_up="FALSE"),
        make_row(3, Date_Completed="1/1/2024"),
    )
    assert parsed.issues == []


def test_racket_ax100zx_is_kept_without_a_warning(parse, make_row):
    parsed = parse(make_row(603, Racket="AX100ZX"))
    assert parsed.jobs[0].racket == "AX100ZX"
    assert parsed.issues == []


def test_filler_rows_are_counted_and_skipped(parse, make_row, filler_row):
    parsed = parse(make_row(1), filler_row, filler_row | {"Number": "2"})
    assert (parsed.rows, parsed.filler_rows, len(parsed.jobs)) == (3, 2, 1)
    assert parsed.issues == []


def test_job_with_a_missing_name_is_reported_not_treated_as_filler(parse, make_row):
    parsed = parse(make_row(1, Name=""))
    assert parsed.filler_rows == 0
    assert outcomes(parsed) == [(1, "customer", "rejected")]


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"Number": ""}, "job_number"),
        ({"Number": "12a"}, "job_number"),
        ({"Number": "0"}, "job_number"),
        ({"Racket": " "}, "racket"),
        ({"String": ""}, "string"),
        ({"Tension": ""}, "tension"),
        ({"Tension": "0"}, "tension"),
        ({"Tension": "nan"}, "tension"),
        ({"Paid": "yes"}, "is_paid"),
        ({"Picked_up": ""}, "picked_up"),
    ],
)
def test_unreadable_value_is_rejected_with_its_field(parse, make_row, changes, field):
    row = make_row(1, **{key: value for key, value in changes.items() if key != "Number"})
    row["Number"] = changes.get("Number", "1")
    parsed = parse(row)
    assert parsed.jobs == []
    assert [(issue.field, issue.outcome) for issue in parsed.issues] == [(field, "rejected")]


def test_missing_column_stops_the_import(tmp_path):
    path = tmp_path / "export.csv"
    path.write_text("Number,Name\n1,Customer A\n")
    with pytest.raises(ValueError, match="Date Completed"):
        parse_file(path)
