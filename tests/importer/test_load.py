import sqlite3
import sys
from contextlib import closing

import pytest

from stringing_lab.db import connect
from stringing_lab.importer import __main__ as command
from stringing_lab.importer.load import build_database
from stringing_lab.importer.report import format_report


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test.db"


def dump(path):
    with closing(connect(path)) as conn:
        return list(conn.iterdump())


def test_every_row_is_imported_skipped_or_rejected(db_path, messy_csv):
    parsed = build_database(messy_csv, db_path)
    rejected = [i.job_number for i in parsed.issues if i.outcome == "rejected"]
    assert rejected == [3, 4]
    assert len(parsed.jobs) == 9
    assert parsed.rows == len(parsed.jobs) + parsed.filler_rows + len(rejected) == 13


def test_importing_twice_gives_the_same_database(db_path, messy_csv):
    build_database(messy_csv, db_path)
    before = dump(db_path)
    build_database(messy_csv, db_path)
    assert dump(db_path) == before


def test_import_replaces_the_old_database(db_path, write_csv, make_row):
    build_database(write_csv(make_row(1), make_row(2, Name="Customer B")), db_path)
    build_database(write_csv(make_row(1, Tension="28")), db_path)
    with closing(connect(db_path)) as conn:
        assert [row["tension"] for row in conn.execute("SELECT tension FROM jobs")] == [28]
        assert conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 1


def test_failed_import_keeps_the_old_database(db_path, write_csv, make_row, monkeypatch):
    def fail(*args, **kwargs):
        raise sqlite3.OperationalError("disk full")

    build_database(write_csv(make_row(1)), db_path)
    before = dump(db_path)
    monkeypatch.setattr("stringing_lab.db.queries.insert_job", fail)
    with pytest.raises(sqlite3.OperationalError):
        build_database(write_csv(make_row(2)), db_path)
    assert dump(db_path) == before
    assert [path.name for path in db_path.parent.glob("*.db")] == ["test.db"]


def test_notes_and_gender_never_reach_the_database(db_path, messy_csv):
    build_database(messy_csv, db_path)
    assert "PRIVATE" in messy_csv.read_text()
    assert "PRIVATE" not in "\n".join(dump(db_path))


def test_corrections_are_saved_with_both_values(db_path, messy_csv):
    build_database(messy_csv, db_path)
    with closing(connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT job_number, original_value, corrected_value FROM import_issues"
            " WHERE outcome = 'corrected' ORDER BY job_number"
        ).fetchall()
    assert [tuple(row) for row in rows] == [
        (4, "AX88D Pro ", "AX88D Pro"),
        (5, "NBg95", "NBG95"),
        (225, "12/20/2025", "2024-12-20"),
    ]


def report_for(csv_path, db_path):
    parsed = build_database(csv_path, db_path)
    with closing(connect(db_path)) as conn:
        return format_report(conn, parsed)


def test_report_totals_match_a_hand_count(db_path, messy_csv):
    report = report_for(messy_csv, db_path)
    totals = dict(line.strip().rsplit("  ", 1) for line in report.splitlines() if "   " in line)
    totals = {label.strip(): value.strip() for label, value in totals.items()}
    assert totals == {
        "Data rows": "13",
        "Filler rows skipped": "2",
        "Real jobs": "11",
        "Rejected jobs": "2",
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


def test_report_never_shows_a_customer_name(db_path, messy_csv):
    report = report_for(messy_csv, db_path)
    for name in ("Customer A", "Customer B", "Customer C"):
        assert name not in report


def test_command_explains_a_missing_file(tmp_path, db_path, monkeypatch, capsys):
    arguments = ["importer", "--csv", str(tmp_path / "none.csv"), "--db", str(db_path)]
    monkeypatch.setattr(sys, "argv", arguments)
    assert command.main() == 1
    assert "No spreadsheet found" in capsys.readouterr().err
    assert not db_path.exists()
