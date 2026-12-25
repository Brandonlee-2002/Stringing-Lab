from contextlib import closing

from stringing_lab.analysis import data_quality
from stringing_lab.db import connect
from stringing_lab.importer.load import build_database


def test_counts_match_a_hand_count(tmp_path, messy_csv):
    """13 rows: 2 empty, then 11 jobs of which 2 are rejected."""
    build_database(messy_csv, tmp_path / "test.db")
    with closing(connect(tmp_path / "test.db")) as conn:
        result = data_quality.analyze(conn)
    assert result == {
        "question": "How much of the spreadsheet could be used?",
        "rows": 13,
        "empty_rows": 2,
        "jobs_found": 11,
        "jobs_rejected": 2,
        "jobs_kept": 9,
    }
