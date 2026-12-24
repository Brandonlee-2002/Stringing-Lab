# Decisions

Each entry gives the choice, the alternative, why, and what would change our mind.

## SQLite, not a database server

- **Alternative:** PostgreSQL.
- **Why:** the real data stays on one computer and is rebuilt from one file. SQLite is a single file with nothing to run or configure, and it still enforces foreign keys, unique job numbers and valid values.
- **Would change our mind:** several people writing at once, or hosting the real data on a server.

## Hand-written SQL, no ORM

- **Alternative:** SQLAlchemy.
- **Why:** there are five tables and a handful of queries. Plain SQL is shorter and easier to explain. All of it lives in `db/`, and values are always passed as parameters.
- **Would change our mind:** many more tables, or queries built up from optional filters.

## Rules are enforced in the importer and in the database

- **Alternative:** check only in Python.
- **Why:** the importer gives a useful reason for each problem. The database is the safety net: it refuses an impossible date, an unknown status or a repeated job number even if the Python code has a bug.
- **Cost:** some rules are written twice.
- **Would change our mind:** the two copies drifting apart in practice.

## Bad rows are corrected, warned about or rejected, never guessed

- **Alternative:** repair whatever looks wrong.
- **Why:** only confirmed typos are corrected, and the report shows the original beside the new value. `2/29/25` could mean several days, so the row is rejected and reported.
- **Detail:** a job marked picked up with no date is saved with a warning. The pickup is still useful, and only the date is unknown.
- **Would change our mind:** the same rejection appearing often enough to deserve its own confirmed rule.

## Every import rebuilds the database from the spreadsheet

- **Alternative:** add only new jobs and keep whatever is already saved. The first version did this, when the project was going to be an app that edited its own data.
- **Why:** the spreadsheet is the main record. Rebuilding means the database always matches the file, a fix made in the spreadsheet always arrives, and importing twice cannot create duplicates.
- **Detail:** the new database is built beside the old one and swapped in at the end, so a failed import leaves the old one in place.
- **Would change our mind:** anything other than the spreadsheet adding or editing jobs, or a file too large to rebuild in a few seconds.
