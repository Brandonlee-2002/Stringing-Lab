"""Reads the spreadsheet export and applies the import rules in agent_docs/data.md.

Nothing here touches the database. Each row becomes a job, is counted as filler, or is
rejected with a reason.
"""

import csv
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

# The only columns the importer keeps. Notes and Gender are private and never read.
COLUMNS = (
    "Number",
    "Date Completed",
    "Name",
    "Racket",
    "String",
    "Tension",
    "Paid",
    "Picked up",
)

# A row with none of these is an unused spreadsheet line, even if it has a job number.
# Paid and Picked up don't count, because unused lines have FALSE in them.
JOB_DETAILS = ("Name", "Date Completed", "Racket", "String", "Tension")

DATE_TYPO_JOBS = range(225, 230)
DATE_TYPO = date(2025, 12, 20)
DATE_TYPO_FIXED = date(2024, 12, 20)

STRING_CORRECTIONS = {"NBg95": "NBG95"}

LARGEST_NORMAL_STEP_BACK = 60  # days

HIDDEN_NAME = "(name hidden)"


@dataclass(frozen=True)
class Job:
    job_number: int
    customer: str
    racket: str
    string: str
    tension: float
    status: str
    strung_on: str | None
    is_paid: bool


@dataclass(frozen=True)
class Issue:
    job_number: int | None
    field: str
    original_value: str
    reason: str
    outcome: str  # corrected, warned or rejected
    corrected_value: str | None = None


@dataclass
class ParsedFile:
    rows: int = 0
    filler_rows: int = 0
    jobs: list[Job] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)


class RowRejected(Exception):
    def __init__(self, field: str, original_value: str, reason: str):
        super().__init__(reason)
        self.field = field
        self.original_value = original_value
        self.reason = reason


def parse_file(path: Path) -> ParsedFile:
    parsed = ParsedFile()
    seen_numbers: set[int] = set()
    previous_date: date | None = None

    for line, row in read_rows(path):
        parsed.rows += 1
        if not any(row[column].strip() for column in JOB_DETAILS):
            parsed.filler_rows += 1
            continue

        job_number = None
        try:
            job_number = parse_job_number(row["Number"])
            if job_number in seen_numbers:
                raise RowRejected("job_number", row["Number"], "Job number already used")
            seen_numbers.add(job_number)
            job, issues = parse_job(job_number, row, previous_date)
        except RowRejected as error:
            reason = f"{error.reason} (spreadsheet row {line})"
            parsed.issues.append(
                Issue(job_number, error.field, error.original_value, reason, "rejected")
            )
            continue

        parsed.jobs.append(job)
        parsed.issues.extend(issues)
        if job.strung_on:
            previous_date = date.fromisoformat(job.strung_on)

    return parsed


def read_rows(path: Path):
    """Yield (spreadsheet row number, wanted columns) and leave the other columns behind."""
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        header = next(reader, [])
        missing = [column for column in COLUMNS if column not in header]
        if missing:
            raise ValueError(f"The CSV is missing these columns: {', '.join(missing)}")
        positions = {column: header.index(column) for column in COLUMNS}
        for line, cells in enumerate(reader, start=2):
            yield (
                line,
                {
                    column: cells[position] if position < len(cells) else ""
                    for column, position in positions.items()
                },
            )


def parse_job(
    job_number: int, row: dict[str, str], previous_date: date | None
) -> tuple[Job, list[Issue]]:
    issues: list[Issue] = []

    def correct(field: str, original: str, corrected: str, reason: str) -> None:
        issues.append(Issue(job_number, field, original, reason, "corrected", corrected))

    def warn(field: str, original: str, reason: str) -> None:
        issues.append(Issue(job_number, field, original, reason, "warned"))

    customer = required_text("customer", row["Name"])
    if customer != row["Name"]:
        correct("customer", HIDDEN_NAME, HIDDEN_NAME, "Extra spaces removed")

    racket = required_text("racket", row["Racket"])
    if racket != row["Racket"]:
        correct("racket", row["Racket"], racket, "Extra spaces removed")

    string = required_text("string", row["String"])
    if string != row["String"]:
        correct("string", row["String"], string, "Extra spaces removed")
    if string in STRING_CORRECTIONS:
        misspelled, string = string, STRING_CORRECTIONS[string]
        correct("string", misspelled, string, "Known misspelling")

    tension = parse_tension(row["Tension"])
    is_paid = parse_true_false("is_paid", row["Paid"])
    is_picked_up = parse_true_false("picked_up", row["Picked up"])

    strung_on = parse_date(row["Date Completed"])
    if job_number in DATE_TYPO_JOBS and strung_on == DATE_TYPO:
        strung_on = DATE_TYPO_FIXED
        correct(
            "strung_on",
            row["Date Completed"],
            strung_on.isoformat(),
            "Wrong year, confirmed by Brandon",
        )
    if strung_on is None and is_picked_up:
        warn("strung_on", "", "Picked up but has no date")
    if strung_on and previous_date:
        days_back = (previous_date - strung_on).days
        if days_back > LARGEST_NORMAL_STEP_BACK:
            reason = f"Dated {days_back} days before the previous job"
            warn("strung_on", row["Date Completed"], reason)

    if is_picked_up:
        status = "picked_up"
    elif strung_on:
        status = "strung"
    else:
        status = "received"

    job = Job(
        job_number=job_number,
        customer=customer,
        racket=racket,
        string=string,
        tension=tension,
        status=status,
        strung_on=strung_on.isoformat() if strung_on else None,
        is_paid=is_paid,
    )
    return job, issues


def parse_job_number(text: str) -> int:
    text = text.strip()
    if not (text.isascii() and text.isdigit() and int(text) > 0):
        raise RowRejected("job_number", text, "Job number is not a whole number above 0")
    return int(text)


def required_text(field: str, text: str) -> str:
    text = text.strip()
    if not text:
        raise RowRejected(field, "", f"Missing {field}")
    return text


def parse_tension(text: str) -> float:
    try:
        tension = float(text)
    except ValueError:
        tension = 0
    if not 0 < tension < 100:
        raise RowRejected("tension", text, "Tension is not a number between 0 and 100")
    return tension


def parse_true_false(field: str, text: str) -> bool:
    value = text.strip().upper()
    if value not in ("TRUE", "FALSE"):
        raise RowRejected(field, text, "Expected TRUE or FALSE")
    return value == "TRUE"


def parse_date(text: str) -> date | None:
    """Read M/D/YYYY. An impossible or unclear date is rejected, never guessed."""
    if not text.strip():
        return None
    try:
        return datetime.strptime(text.strip(), "%m/%d/%Y").date()
    except ValueError:
        raise RowRejected("strung_on", text, "Not a real date in M/D/YYYY form") from None
