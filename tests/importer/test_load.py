import sqlite3
import sys

import pytest

from stringing_lab.importer import __main__ as command
from stringing_lab.importer.load import import_file
from stringing_lab.importer.report import format_report


def dump(conn):
    return list(conn.iterdump())


def test_every_row_is_imported_skipped_or_rejected(conn, messy_csv):
    result = import_file(conn, messy_csv)
    rejected = [i.job_number for i in result.issues if i.outcome == "rejected"]
    assert rejected == [3, 4]
    assert result.added == 9
    assert result.parsed.rows == result.added + result.parsed.filler_rows + len(rejected) == 13


def test_second_import_adds_nothing(conn, messy_csv):
    import_file(conn, messy_csv)
    before = dump(conn)
    again = import_file(conn, messy_csv)
    assert (again.added, again.already_saved) == (0, 9)
    assert dump(conn) == before


def test_reimport_keeps_the_saved_job_and_reports_the_difference(conn, write_csv, make_row):
    import_file(conn, write_csv(make_row(1)))
    result = import_file(conn, write_csv(make_row(1, Tension="28", Name="Customer B")))
    assert conn.execute("SELECT tension FROM jobs").fetchone()["tension"] == 26
    assert conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 1
    assert [(i.field, i.original_value, i.outcome) for i in result.issues] == [
        ("customer", "(name hidden)", "warned"),
        ("tension", "28.0", "warned"),
    ]


def test_reimport_adds_only_the_new_job(conn, write_csv, make_row):
    import_file(conn, write_csv(make_row(1)))
    result = import_file(conn, write_csv(make_row(1), make_row(2)))
    assert (result.added, result.already_saved) == (1, 1)


def test_failed_import_saves_nothing(conn, write_csv, make_row, monkeypatch):
    def fail(*args, **kwargs):
        raise sqlite3.OperationalError("disk full")

    before = dump(conn)
    monkeypatch.setattr("stringing_lab.db.queries.clear_import_issues", fail)
    with pytest.raises(sqlite3.OperationalError):
        import_file(conn, write_csv(make_row(1)))
    assert dump(conn) == before


def test_notes_and_gender_never_reach_the_database(conn, messy_csv):
    import_file(conn, messy_csv)
    assert "PRIVATE" in messy_csv.read_text()
    assert "PRIVATE" not in "\n".join(dump(conn))


def test_corrections_are_saved_with_both_values(conn, messy_csv):
    import_file(conn, messy_csv)
    rows = conn.execute(
        "SELECT job_number, original_value, corrected_value FROM import_issues"
        " WHERE outcome = 'corrected' ORDER BY job_number"
    )
    assert [tuple(row) for row in rows] == [
        (4, "AX88D Pro ", "AX88D Pro"),
        (5, "NBg95", "NBG95"),
        (225, "12/20/2025", "2024-12-20"),
    ]


def test_report_totals_match_a_hand_count(conn, messy_csv):
    report = format_report(conn, import_file(conn, messy_csv))
    totals = dict(line.strip().rsplit("  ", 1) for line in report.splitlines() if "   " in line)
    totals = {label.strip(): value.strip() for label, value in totals.items()}
    assert totals == {
        "Data rows": "13",
        "Filler rows skipped": "2",
        "Real jobs": "11",
        "Added": "9",
        "Already saved": "0",
        "Rejected": "2",
        "Jobs": "9",
        "Customers": "3",
        "With a date": "7",
        "Without a date": "2",
        "Duplicate job numbers": "0",
        "Highest job number": "233",
        "Unused job numbers": ", ".join(map(str, [3, *range(6, 225), *range(226, 230)])),
        "Dated 2024": "5",
        "Dated 2025": "2",
        "Received": "1",
        "Strung": "1",
        "Picked up": "7",
        "Unpaid": "1",
    }


def test_report_never_shows_a_customer_name(conn, messy_csv):
    report = format_report(conn, import_file(conn, messy_csv))
    for name in ("Customer A", "Customer B", "Customer C"):
        assert name not in report


def test_command_explains_a_missing_file(tmp_path, monkeypatch, capsys):
    database = tmp_path / "new.db"
    arguments = ["importer", "--csv", str(tmp_path / "none.csv"), "--db", str(database)]
    monkeypatch.setattr(sys, "argv", arguments)
    assert command.main() == 1
    assert "No spreadsheet found" in capsys.readouterr().err
    assert not database.exists()
