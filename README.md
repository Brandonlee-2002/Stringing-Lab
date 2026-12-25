# Stringing-Lab

What should a badminton stringing business stock next, and how much does it still depend on a few regulars?

**Stock AB first: about 20 sets for the next three months, then Ex65 with about 12.** The business still depends on its regulars: in 2026, 17 of 57 customers brought 69% of jobs.

![Sets of each string to expect using in the next three months, with likely ranges. AB is highest.](docs/stock-chart.svg)

**[Read the report](https://brandonlee-2002.github.io/Stringing-Lab/)**

The data is 647 jobs from 98 customers, January 2024 to December 2026. This project turns a messy spreadsheet of real stringing jobs into a clean database, answers four questions about the business, and publishes the findings as a short report:

1. How has the business changed?
2. What should it stock?
3. Do new customers come back?
4. How predictable is demand?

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

Install [Quarto](https://quarto.org/docs/get-started/), then run `make report`. It builds the site in `report/_site/` from `results/`, so it works without the private data. It also redraws the chart above. GitHub Actions publishes the site after each merge to `main`.

## Where things are

- `src/stringing_lab/importer/`: reads the CSV and applies the correction rules
- `src/stringing_lab/db/`: tables and SQL
- `src/stringing_lab/analysis/`: one module per question
- `results/`: the answers
- `report/`: the report pages
- `docs/DECISIONS.md`: why it is built this way
- `agent_docs/`: the data rules and analysis plan given to the AI assistant

## How AI was used

Brandon chose the questions, definitions and rules, supplied the business context, and reviewed the results. Claude Code wrote the code, tests and first draft of the report from his written plan.
