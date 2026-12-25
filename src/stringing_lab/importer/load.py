"""Builds the database from the spreadsheet export."""

from contextlib import closing
from dataclasses import asdict
from pathlib import Path

from stringing_lab.db import connect, queries
from stringing_lab.importer.parse import ParsedFile, parse_file


def build_database(csv_path: Path, db_path: Path) -> ParsedFile:
    """Replace the database with a fresh one that matches the file.

    The new database is built beside the old one and swapped in at the end, so a failed
    import leaves the old one as it was.
    """
    parsed = parse_file(csv_path)
    building = db_path.with_name(f"building-{db_path.name}")
    building.unlink(missing_ok=True)
    try:
        with closing(connect(building)) as conn, conn:
            queries.insert_import_file(conn, rows=parsed.rows, filler_rows=parsed.filler_rows)
            for job in parsed.jobs:
                queries.insert_job(conn, **asdict(job))
            for issue in parsed.issues:
                queries.insert_import_issue(conn, **asdict(issue))
        building.replace(db_path)
    finally:
        building.unlink(missing_ok=True)
    return parsed
