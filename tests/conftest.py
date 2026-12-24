"""Shared fixtures. Every customer here is invented."""

import csv

import pytest

from stringing_lab.db import connect

# Same layout as the real export, including the private and unnamed columns.
HEADER = [
    *("Number", "Date Completed", "Name", "NameID", "Racket", "RacketID", "String", "StringID"),
    *("Tension", "Paid", "Picked up", "Gender", "Notes"),
    *[""] * 9,
    "Stringers",
]

GOOD_ROW = {
    "Number": "1",
    "Date Completed": "1/5/2024",
    "Name": "Customer A",
    "NameID": "1",
    "Racket": "AX99",
    "RacketID": "1",
    "String": "BG80",
    "StringID": "1",
    "Tension": "26",
    "Paid": "TRUE",
    "Picked up": "TRUE",
    "Gender": "PRIVATE-GENDER",
    "Notes": "PRIVATE-NOTE",
}

FILLER_ROW = {
    "NameID": "#N/A",
    "RacketID": "#N/A",
    "StringID": "#N/A",
    "Paid": "FALSE",
    "Picked up": "FALSE",
}


def job_row(number, **changes):
    """A valid row, with any columns changed. Underscores in names stand for spaces."""
    changes = {name.replace("_", " "): value for name, value in changes.items()}
    return GOOD_ROW | {"Number": str(number)} | changes


@pytest.fixture
def write_csv(tmp_path):
    def write(*rows):
        path = tmp_path / "export.csv"
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(HEADER)
            for row in rows:
                writer.writerow([row.get(column, "") for column in HEADER])
        return path

    return write


@pytest.fixture
def make_row():
    return job_row


@pytest.fixture
def filler_row():
    return dict(FILLER_ROW)


@pytest.fixture
def conn(tmp_path):
    connection = connect(tmp_path / "test.db")
    yield connection
    connection.close()


@pytest.fixture
def messy_csv(write_csv):
    """One small export containing every known problem."""
    return write_csv(
        job_row(1, Date_Completed="9/1/2024"),
        job_row(2, Date_Completed="6/1/2024", Name="Customer B"),  # 92 days back
        job_row(3, Date_Completed="2/29/25"),  # impossible
        job_row(4, Date_Completed="9/2/2024", Racket="AX88D Pro "),
        job_row(4, Date_Completed="9/3/2024", Name="Customer C"),  # duplicate
        job_row(5, Date_Completed="9/3/2024", String="NBg95"),
        job_row(225, Date_Completed="12/20/2025", Name="Customer C"),  # wrong year
        job_row(230, Date_Completed="1/2/2025", Racket="AX100ZX", Tension="26.5"),
        job_row(231, Date_Completed="1/3/2025", Picked_up="FALSE"),
        job_row(232, Date_Completed="", Picked_up="FALSE", Paid="FALSE"),
        job_row(233, Date_Completed="", Picked_up="TRUE"),
        FILLER_ROW,
        FILLER_ROW | {"Number": "234"},
    )
