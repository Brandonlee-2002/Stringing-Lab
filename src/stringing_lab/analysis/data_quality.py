"""How much of the spreadsheet could be used?

Corrections and warnings are left out on purpose. They can all belong to one or two
customers, and results/ never describes a group that small.
"""

import sqlite3

from stringing_lab.db import analysis_queries


def analyze(conn: sqlite3.Connection) -> dict:
    file = analysis_queries.import_file(conn)
    totals = analysis_queries.totals(conn)
    found = file["rows"] - file["filler_rows"]
    return {
        "question": "How much of the spreadsheet could be used?",
        "rows": file["rows"],
        "empty_rows": file["filler_rows"],
        "jobs_found": found,
        "jobs_rejected": found - totals["jobs"],
        "jobs_kept": totals["jobs"],
    }
