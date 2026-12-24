# Decisions

Each entry gives the choice, the alternative, why, and what would change our mind.

## SQLite, not a database server

- **Alternative:** PostgreSQL.
- **Why:** one person uses this on one computer. SQLite is a single file with nothing to run or configure, and it still enforces foreign keys, unique job numbers and valid values.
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

## Importing again never overwrites a saved job

- **Alternative:** update saved jobs to match the spreadsheet.
- **Why:** once the app is in use, the database is newer than the spreadsheet, and an old export could undo real work. New job numbers are added. If a saved job differs from the file, the saved value stays and the difference is reported.
- **Cost:** changes made in the spreadsheet after the first import must be entered in the app too.
- **Would change our mind:** the spreadsheet staying the main record for longer than planned.

## Import issues describe the latest import only

- **Alternative:** keep every report forever.
- **Why:** the list answers "what is wrong with this file?" Replacing it keeps repeated imports from piling up copies.
- **Would change our mind:** needing to show how the spreadsheet changed over time.
