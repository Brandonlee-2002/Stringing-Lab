# Stringing-Lab

What should a badminton stringing business stock next, and how much does it still depend on a few regulars?

This project turns a messy spreadsheet of real stringing jobs into a clean database, answers four questions about the business, and will publish the findings as a short report:

1. How has the business changed?
2. What should it stock?
3. Do new customers come back?
4. How predictable is demand?

**Status:** the import, analysis and report are built. Publishing the report comes next.

## Set up

You need Python 3.12 and `make`.

```
make setup
make check
```

`make check` runs the linter and the tests on invented customers.

## Import

`make import` builds `data/stringing.db` from `data/stringing-data.csv` and prints what was corrected, warned about and rejected. Each run rebuilds the database, so it always matches the spreadsheet.

## Analyze

`make analyze` answers the four questions and writes the answers to `results/` as JSON. Those files are in this repo. They hold grouped numbers only, and no figure describes fewer than 5 customers.

The real spreadsheet contains customer names, so it is not in this repo and neither is the database.

## Build the report

Install [Quarto](https://quarto.org/docs/get-started/), then run `make report`. It builds the site in `report/_site/` from `results/`, so it works without the private data.

## Where things are

- `src/stringing_lab/importer/`: reads the CSV and applies the correction rules
- `src/stringing_lab/db/`: tables and SQL
- `src/stringing_lab/analysis/`: one module per question
- `results/`: the answers
- `report/`: the report pages
- `docs/DECISIONS.md`: why it is built this way
- `agent_docs/`: the data rules and analysis plan given to the AI assistant

## How AI was used

Claude Code wrote code from Brandon's written rules, scope and analysis plan.
