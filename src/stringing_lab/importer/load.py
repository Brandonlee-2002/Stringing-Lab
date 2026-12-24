"""Saves a parsed spreadsheet to the database."""

import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path

from stringing_lab.db import queries
from stringing_lab.importer.parse import HIDDEN_NAME, Issue, Job, ParsedFile, parse_file


@dataclass
class ImportResult:
    parsed: ParsedFile
    issues: list[Issue]
    added: int = 0
    already_saved: int = 0


def import_file(conn: sqlite3.Connection, path: Path) -> ImportResult:
    """Add the file's new jobs. A job that is already saved is compared, never overwritten.

    It all happens in one transaction, so a failure part way through saves nothing.
    """
    parsed = parse_file(path)
    result = ImportResult(parsed=parsed, issues=list(parsed.issues))
    with conn:
        for job in parsed.jobs:
            saved = queries.find_job(conn, job.job_number)
            if saved is None:
                queries.insert_job(conn, **asdict(job))
                result.added += 1
            else:
                result.issues.extend(differences(job, saved))
                result.already_saved += 1

        queries.clear_import_issues(conn)
        for issue in result.issues:
            queries.insert_import_issue(conn, **asdict(issue))
    return result


def differences(job: Job, saved: sqlite3.Row) -> list[Issue]:
    """Warn about each value in the file that disagrees with the saved job."""
    issues = []
    for field in saved.keys():
        file_value = getattr(job, field)
        if file_value == saved[field]:
            continue
        shown = HIDDEN_NAME if field == "customer" else str(file_value)
        reason = "Differs from the saved job. Kept the saved value"
        issues.append(Issue(job.job_number, field, shown, reason, "warned"))
    return issues
