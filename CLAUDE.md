# Stringing-Lab

A data analysis of Brandon's badminton stringing business: 647 real jobs from 98 customers, January 2024 to December 2026. It turns a messy spreadsheet into a clean database, shows how different every player's setup is, and publishes the findings as a short report.

**Main question:** how different is each badminton player's setup, and what does that mean for what to stock? Brandon chose this story in December 2026. It replaced one about jobs falling in 2024, which stays out of the report.

**Audience:** hiring managers and analysts. Many will read only the first screen, so lead with the answer. Others will check the method, so every number must be traceable to code.

**Not this project:** Brandon's Stringing-Analysis repo is an interactive dashboard with outlier flags and a tension-prediction model. This one makes an argument and ends in recommendations. Don't rebuild the dashboard here.

## Privacy: read before touching data or git

`data/stringing-data.csv` holds real customer names. This repo is meant to be public.

- Never commit the raw CSV or a database built from it. Leave the data check in CI on.
- Never put a real name in code, tests, results, charts, docs, logs, commits or pull requests.
- Publish grouped results only: no row per customer or per job, even with names replaced by IDs. People in a small badminton community can be recognized by their racket.
- Don't publish a figure about a group of fewer than 5 customers. Combine it into "Other".
- Don't import the Notes or Gender columns.

## Read when relevant

- `agent_docs/data.md`: columns, import rules, expected totals. Read before importer or schema work.
- `agent_docs/analysis.md`: the questions, metric definitions, methods and early findings. Read before any analysis, chart or report work.

## Scope

1. **Import:** done. CSV to a validated SQLite database, with every correction reported.
2. **Analysis:** one module for each of the four questions, with tested calculations.
3. **Report:** one published page with findings, charts, recommendations and limits, plus a methods page.

Out of scope unless Brandon asks: a job board or any app for running the business, logins, payments, live dashboards, and machine learning beyond the simple forecasts in `analysis.md`.

## Milestones

Work in this order. Each one ends with a merged pull request.

1. **Import.** Done.
2. **Refocus.** Update the README and project description to match this file. Make `make import` rebuild the database from the CSV, since the spreadsheet is now the main record, and update that entry in `docs/DECISIONS.md`.
3. **Analysis.** Done when all four questions have results in `results/`, and each metric has a test against a small hand-worked example.
4. **Report.** Done when the published page passes the `verify` skill on a phone and a laptop.
5. **Polish.** Done when the "Done means" list below is true.

## Stack

Python 3.12, SQLite, pandas, matplotlib, Quarto, pytest, ruff, GitHub Actions and GitHub Pages. Use SQL to join, filter and group. Use pandas for what SQL does awkwardly, such as gaps between visits. Ask before adding another dependency.

## Structure

```
src/stringing_lab/
  importer/   CSV parsing, validation, corrections
  db/         schema.sql and all SQL
  analysis/   one module per question, returns tables, draws nothing
  charts.py   shared chart style and chart functions
  report.py   writes the charts and numbers the pages use
  wording.py  checks that typed sentences are still true
  update.py   publishes a new spreadsheet
  auto.py     runs the update when the spreadsheet is saved
results/      grouped results as JSON, safe to publish, committed
report/       Quarto pages that read only from results/
tests/        mirrors src/
data/         local only, never committed
docs/         DECISIONS.md
```

The report reads `results/`, never the database, so CI can build it without private data. Results are JSON so that the ban on committing CSV files needs no exceptions.

## Commands

- `make setup`: install everything from a clean clone
- `make check`: ruff, then pytest. Must pass before every commit
- `make import`: build the local database from the CSV and print the import report
- `make analyze`: write `results/` from the database
- `make report`: build the site from `results/` into `report/_site/`. Needs Quarto
- `make update`: do all of the above for a new spreadsheet, then publish it after Brandon types `y`
- `make auto-on` / `make auto-off`: publish without asking whenever the CSV is saved. While on, saving the CSV changes the live site

## Analysis rules

- State the question and the metric definition before calculating anything.
- Show the count behind every percentage, such as "57% (45 of 79)".
- Give an uncertainty range for rates and forecasts. Call small samples small.
- Check whether one customer drives a result before reporting it. Count customers as well as jobs.
- Compare every forecast with a simple baseline, and report it even when the baseline wins.
- Describe what happened. Don't claim a cause the data can't show. Ask Brandon for business context and label it as his.
- There are no prices, so make no revenue or profit claims.
- Never type a result into the report by hand. Every number comes from `results/`.

## Chart and writing rules

- The title states the finding. The subtitle gives the metric, the period and the count.
- One message per chart. Use gray for context and one accent color for the point.
- Label lines and bars directly where possible, start bar charts at zero, and never rely on color alone.
- Keep one color per string across the whole report.
- Every page works at 390px and 1440px wide with no sideways scrolling. Fix layout in the shared stylesheet, not page by page.
- Write in plain words, and explain stringing terms once for readers who don't play.

## Working style

- Take a goal to a finished, verified result. Don't stop at each step for approval.
- Ask before changing scope, a metric definition or an import rule.
- Before calling report, chart or importer work done, use the `verify` skill. Passing tests are not enough.
- Fix a problem everywhere it occurs, not only where it was reported.
- Bug fixes start with a failing test.
- Prefer code that is easy to read and explain over code that is clever or general.
- Work on a branch, one topic per pull request. Commit messages say what changed and why.
- Record real trade-offs in `docs/DECISIONS.md`: the choice, the alternative, why, and what would change our mind.

## Done means

- The first screen of the report answers the main question in three sentences or fewer.
- Every finding leads to a recommendation, or says plainly why it doesn't.
- The README has the main finding, one chart, a link to the report and a note on how AI was used.
- A stranger can clone the repo and build the report from `results/` using only the README.
- CI is green, and `make import` matches the totals in `agent_docs/data.md`.
- No real customer data appears anywhere in the git history.
