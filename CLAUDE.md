# Stringing-Lab

A job tracker for Brandon's badminton stringing business. It replaces a spreadsheet of 647 real jobs (January 2024 to December 2026) with a validated database, a small web app and a few useful insights.

**Audience:** interviewers and engineers reading the repo for software engineering roles. They may give it five minutes, then ask "why did you do it this way?" Optimize for clear, correct code that Brandon can explain, not for feature count.

**The story:** the spreadsheet let bad dates, duplicate job numbers and inconsistent product names build up. This system makes those mistakes impossible or visible.

**Not this project:** Brandon's separate Stringing-Analysis repo already has the descriptive dashboard, outlier flags and tension-prediction model. Don't rebuild them here.

## Privacy: read before touching data or git

`data/stringing-data.csv` holds real customer names. This repo is meant to be public.

- Never commit the raw CSV or a database built from it. `.gitignore` must cover both before the first `git add`.
- Never put a real name in code, tests, fixtures, docs, screenshots, logs, commits or PRs.
- Tests, screenshots and the public demo use generated customers only.
- Don't import, parse or display the Notes column. It is Brandon's private record and contains names.
- Don't import the Gender column. Nothing here needs it.
- The app on real data runs only on Brandon's computer, bound to `127.0.0.1`. Only the demo is deployed.

## Read when relevant

- `agent_docs/data.md`: columns, known data problems, expected totals. Read before importer, schema or metric work.
- `agent_docs/architecture.md`: tables, job statuses, metric definitions. Read before schema, services or insights work.

## Scope for v1

1. **Import:** load the CSV into SQLite. Every row is imported, corrected by a documented rule, or reported with a reason. Nothing is dropped silently.
2. **Job board:** add a job and move it through received, strung and picked up, with paid tracked separately.
3. **Customers:** job history, usual racket, string and tension, and time between visits.
4. **Insights:** who may be due for a restring, and string usage for reordering.
5. **Demo mode:** the full app running on generated data.

Out of scope unless Brandon asks: customer logins, online payments, prepaid balances, text messages, machine learning.

## Milestones

Work in this order. Each one ends with a merged pull request and a working repo.

1. **Foundation and import.** `.gitignore`, project setup, schema, importer, CI. Done when `make import` matches every total in `agent_docs/data.md`, and running it twice adds nothing.
2. **Job board.** Done when Brandon can log a real job and take it to picked up and paid without opening the spreadsheet.
3. **Customers and insights.** Done when each number on screen has a test against a small hand-worked example.
4. **Demo and deploy.** Generated data, public demo, screenshots. Done when a stranger can try every feature on a phone and no real data is on the server.
5. **Interview polish.** README, decisions, cleanup. Done when the "Done means" list below is true.

## Stack

Python 3.12, Flask with Jinja templates, SQLite, pytest, ruff, GitHub Actions. Write SQL by hand, with parameters and no ORM. Ask before adding a runtime dependency, and say what it replaces.

## Structure

```
src/stringing_lab/
  importer/   CSV parsing, validation, corrections
  db/         schema.sql, migrations, queries
  services/   business rules: job status, customer history, restring flags
  web/        routes and templates, no business logic or SQL
tests/        mirrors src/
data/         local only, never committed
agent_docs/   detail for agents
docs/         DECISIONS.md, screenshots of demo data
```

## Commands

Keep this list accurate.

- `make setup`: install everything from a clean clone
- `make check`: ruff, then pytest. Must pass before every commit
- `make import`: build the local database from the CSV and print the import report
- `make run`: start the app on the local database (not built yet, milestone 2)
- `make demo`: start the app on generated data (not built yet, milestone 4)

## Code rules

- Business rules live in `services/` and have tests. Every data correction has a test named after the problem it fixes.
- Bug fixes start with a failing test.
- CI has no access to the real CSV. Test the importer on a small generated file that contains every known problem, and check the real totals locally with `make import`.
- Enforce rules in the database too: foreign keys on, unique job numbers, valid statuses.
- Pass today's date into functions that need it, so results can be tested.
- Don't state a number in the README or UI unless code in this repo produces it.
- Prefer the simple version. If Brandon couldn't explain a piece of code in an interview, simplify it or explain it to him before merging.

## Interface rules

- Main use is a phone at the stringing machine: large tap targets, and adding a job for a returning customer takes under 30 seconds.
- Use one shared stylesheet and shared templates. Fix layout problems there, not page by page.
- Every page works at 390px and 1440px wide with no sideways scrolling.
- Every list has an empty state, and every form error says what to fix and keeps what was typed.
- Plain, specific labels. No filler text, decorative charts or stock dashboard cards.

## Working style

- Take a goal to a finished, verified result. Don't stop at each step for approval.
- Stop and ask before changing scope, the schema of saved data, or a rule in `agent_docs/`.
- Before calling UI or importer work done, use the `verify` skill. Passing tests are not enough.
- Fix a problem everywhere it occurs, not only where it was reported.
- Work on a branch, one topic per pull request. Commit messages say what changed and why.
- Record real trade-offs in `docs/DECISIONS.md`: the choice, the alternative, why, and what would change our mind. A few lines each. This is Brandon's interview prep.
- When Brandon corrects the same thing twice, suggest a line for this file.

## Done means

- A stranger can clone the repo and have the demo running in under five minutes using only the README.
- The README opens with the problem, a screenshot and a demo link, and says how AI was used.
- CI is green, and the importer matches the totals in `agent_docs/data.md`.
- No real customer data appears anywhere in the git history.
- Brandon can answer from `docs/DECISIONS.md`: why SQLite, why no ORM, how bad data is handled, how restring flags were tested, and what he would do next.
