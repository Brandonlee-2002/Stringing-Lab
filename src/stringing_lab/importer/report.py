"""Formats the import report. It never includes a customer name."""

import sqlite3
from itertools import groupby

from stringing_lab.db import queries
from stringing_lab.importer.load import ImportResult
from stringing_lab.importer.parse import Issue


def format_report(conn: sqlite3.Connection, result: ImportResult) -> str:
    parsed = result.parsed
    totals = queries.job_totals(conn)
    rejected = sum(issue.outcome == "rejected" for issue in result.issues)
    years = queries.jobs_per_year(conn)
    used = set(queries.job_numbers(conn))
    unused = sorted(set(range(1, max(used, default=0) + 1)) - used)

    lines = [
        "File",
        total("Data rows", parsed.rows),
        total("Filler rows skipped", parsed.filler_rows),
        total("Real jobs", parsed.rows - parsed.filler_rows),
        "",
        "This import",
        total("Added", result.added),
        total("Already saved", result.already_saved),
        total("Rejected", rejected),
        "",
        "Database",
        total("Jobs", totals["jobs"]),
        total("Customers", totals["customers"]),
        total("With a date", totals["dated"]),
        total("Without a date", totals["undated"]),
        total("Duplicate job numbers", totals["duplicate_numbers"]),
        total("Highest job number", totals["highest_number"] or 0),
        total("Unused job numbers", ", ".join(map(str, unused)) or "none"),
        *(total(f"Dated {row['year']}", row["jobs"]) for row in years),
        total("Received", totals["received"]),
        total("Strung", totals["strung"]),
        total("Picked up", totals["picked_up"]),
        total("Unpaid", totals["unpaid"]),
        "",
        *format_issues(result.issues),
    ]
    return "\n".join(lines)


def total(label: str, value: int | str) -> str:
    shown = f"{value:,}" if isinstance(value, int) else value
    return f"  {label:<24}{shown}"


def format_issues(issues: list[Issue]) -> list[str]:
    """List each problem once, with the job numbers it affects."""
    if not issues:
        return ["Problems found: none"]

    def problem(issue: Issue) -> tuple[str, ...]:
        return (
            issue.outcome,
            issue.field,
            issue.reason,
            issue.original_value,
            issue.corrected_value or "",
        )

    lines = ["Problems found"]
    for key, group in groupby(sorted(issues, key=problem), key=problem):
        outcome, field, reason, original, corrected = key
        numbers = ", ".join(str(issue.job_number or "unknown") for issue in group)
        # Quotes make a trailing space visible.
        change = f'"{original}" -> "{corrected}"' if corrected else f'"{original}"'
        lines.append(f"  {outcome}: {field} {change}. {reason}. Jobs: {numbers}")
    return lines
