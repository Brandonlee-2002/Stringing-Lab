"""Run with `make import`."""

import argparse
import sys
from contextlib import closing
from pathlib import Path

from stringing_lab.db import connect
from stringing_lab.importer.load import build_database
from stringing_lab.importer.report import format_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Import the stringing spreadsheet.")
    parser.add_argument("--csv", type=Path, default=Path("data/stringing-data.csv"))
    parser.add_argument("--db", type=Path, default=Path("data/stringing.db"))
    args = parser.parse_args()

    if not args.csv.is_file():
        print(f"No spreadsheet found at {args.csv}. Export it there first.", file=sys.stderr)
        return 1

    try:
        parsed = build_database(args.csv, args.db)
    except ValueError as error:
        print(f"Import failed. The database was not changed. {error}", file=sys.stderr)
        return 1

    with closing(connect(args.db)) as conn:
        print(format_report(conn, parsed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
