import json
from pathlib import Path

from stringing_lab.analysis.__main__ import main
from stringing_lab.analysis.stats import SMALLEST_GROUP
from stringing_lab.db import analysis_queries

RESULTS = Path(__file__).parents[2] / "results"


def customer_counts(value, key=""):
    """Every number in the results that counts customers."""
    if isinstance(value, dict):
        for name, inner in value.items():
            yield from customer_counts(inner, name)
    elif isinstance(value, list):
        for inner in value:
            yield from customer_counts(inner, key)
    elif "customers" in key and isinstance(value, int):
        yield key, value


def test_committed_results_never_describe_fewer_than_5_customers():
    files = sorted(RESULTS.glob("*.json"))
    assert [path.stem for path in files] == [
        "business_change",
        "data_quality",
        "demand",
        "players",
        "returning",
        "stock",
    ]
    counts = [pair for path in files for pair in customer_counts(json.loads(path.read_text()))]
    assert counts
    assert [pair for pair in counts if pair[1] < SMALLEST_GROUP] == []


def test_committed_results_have_no_customer_ids():
    assert all("customer_id" not in path.read_text() for path in RESULTS.glob("*.json"))


def test_busiest_customer_is_removed_with_all_their_jobs(add_jobs):
    conn = add_jobs(
        ("A", "2024-01-01", "BG80"),
        ("B", "2024-01-01", "BG80"),
        ("B", "2024-02-01", "BG80"),
    )
    analysis_queries.remove_busiest_customer(conn)
    assert [row["customer_id"] for row in conn.execute("SELECT customer_id FROM jobs")] == [1]


def test_command_explains_a_missing_database(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["analysis", "--db", str(tmp_path / "none.db")])
    assert main() == 1
    assert "make import" in capsys.readouterr().err
