"""Opens the SQLite database, creating its tables if the file is new."""

import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")


def connect(path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    # SQLite leaves foreign keys off unless every connection asks for them.
    conn.execute("PRAGMA foreign_keys = ON")
    if not conn.execute("SELECT 1 FROM sqlite_schema").fetchone():
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    return conn
