# Stringing-Lab

How different is every badminton player's setup, and what does that mean for the string I keep in stock?

**95 of my 98 customers have used a mix of racket, string and tension that nobody else has.** For stock, AB comes first, with about 20 sets for the next three months, then Ex65 with about 12.

![Share of customers with a combination of racket, string and tension that no other customer has used. It rises with each detail.](docs/setups-chart.svg)

**[Read the report](https://brandonlee-2002.github.io/Stringing-Lab/)**

The data is 649 jobs from 98 customers, January 2024 to December 2026. It comes from the spreadsheet I keep for the business. The code loads it into SQLite, looks at how different the players are, what to stock, who comes back and how many jobs to expect, then builds the report.

The spreadsheet has customer names in it, so it isn't in this repo. The grouped results are, in `results/`, and they're enough to rebuild the site.

## Build it

You need Python 3.12, `make` and [Quarto](https://quarto.org/docs/get-started/).

```
make setup
make check     # linter and tests, on invented customers
make report    # builds report/_site/ from results/
```

GitHub Actions publishes the site on each merge to `main`.

## With the spreadsheet

These need `data/stringing-data.csv`, which only I have.

```
make import    # build the database and list every correction
make analyze   # write results/
make update    # all of the above, then ask before publishing
make auto-on   # publish every time the spreadsheet is saved (Mac only)
make auto-off
```

An update stops before publishing if a job is rejected, a date is in the future, the export looks old, a customer's name shows up in the results, a test fails, or a main sentence in the report is no longer true. Automatic updates run in their own copy of the repo, in `data/publisher/`, and write to `data/update.log`.

## Code

The Python is in `src/stringing_lab/`: `importer/`, `db/`, one file per question in `analysis/`, and `wording.py`, which checks the report's sentences against the results. The pages are in `report/`. [docs/DECISIONS.md](docs/DECISIONS.md) explains the choices, and `agent_docs/` is what I gave the AI assistant to work from.

## AI

I chose the questions, definitions and rules, and reviewed the results. Claude Code wrote the code, the tests and the drafts of the report from my plan.
