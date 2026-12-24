# Stringing-Lab

A job tracker for a badminton stringing business. It replaces a spreadsheet that let bad dates, duplicate job numbers and inconsistent product names build up. Here, those mistakes are either refused or reported.

**Status:** the database and spreadsheet importer work. The job board, customer pages, insights and public demo come next.

## Set up

You need Python 3.12 and `make`.

```
make setup
make check
```

`make check` runs the linter and the tests on invented customers.

## Import

`make import` reads `data/stringing-data.csv`, builds `data/stringing.db`, and prints what was added, corrected, warned about and rejected. Running it again adds nothing.

The real spreadsheet contains customer names, so it is not in this repo and neither is the database.

## Where things are

- `src/stringing_lab/importer/`: reads the CSV and applies the correction rules
- `src/stringing_lab/db/`: tables and SQL
- `docs/DECISIONS.md`: why it is built this way
- `agent_docs/`: the data rules and design notes given to the AI assistant

## How AI was used

Claude Code wrote code from Brandon's written rules, scope and design notes.
