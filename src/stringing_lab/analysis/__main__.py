"""Run with `make analyze`."""

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from stringing_lab.analysis import business_change, data_quality, demand, players, returning, stock
from stringing_lab.db import analysis_queries, connect

QUESTIONS = {
    "players": players,
    "business_change": business_change,
    "stock": stock,
    "returning": returning,
    "demand": demand,
}


def run(conn: sqlite3.Connection) -> dict[str, dict]:
    """Answer every question, then check each finding without the busiest customer.

    Only a yes or no is published from that check. The numbers would reveal how much one
    person strings.
    """
    results = {name: module.analyze(conn) for name, module in QUESTIONS.items()}
    with closing(connect(":memory:")) as copy:
        conn.backup(copy)
        analysis_queries.remove_busiest_customer(copy)
        for name, module in QUESTIONS.items():
            results[name]["holds"] = module.finding_holds(results[name])
            results[name]["holds_without_busiest_customer"] = module.finding_holds(
                module.analyze(copy)
            )
    return results


def write(path: Path, result: dict) -> None:
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Write the grouped results.")
    parser.add_argument("--db", type=Path, default=Path("data/stringing.db"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()

    if not args.db.is_file():
        print(f"No database found at {args.db}. Run `make import` first.", file=sys.stderr)
        return 1

    with closing(connect(args.db)) as conn:
        results = run(conn)
        quality = data_quality.analyze(conn)

    args.out.mkdir(exist_ok=True)
    for name, result in results.items():
        path = args.out / f"{name}.json"
        write(path, result)
        without = "yes" if result["holds_without_busiest_customer"] else "NO"
        print(f"{path}: finding holds without the busiest customer: {without}")
    path = args.out / "data_quality.json"
    write(path, quality)
    print(f"{path}: {quality['jobs_kept']} of {quality['jobs_found']} jobs kept")
    return 0


if __name__ == "__main__":
    sys.exit(main())
