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

## Small groups are folded into "Other"

- **Alternative:** publish every string's yearly count.
- **Why:** many strings have only one or two users in a year, and people in a small badminton community can be recognized by their equipment. A string needs 5 customers in a period to be shown. If "Other" itself has fewer than 5, it takes in the next smallest string.
- **Cost:** some of a string's history is missing, such as AB before 2026.
- **Detail:** the code reruns each question without the busiest customer, but publishes only whether the finding still holds. The two sets of numbers side by side would reveal that customer's jobs.
- **Would change our mind:** a much larger customer base.

## Dependence on regulars is measured two ways

- **Alternative:** only the share of jobs from the 10 busiest customers.
- **Why:** 10 customers were 30% of the customer base in 2024 but a much smaller part of it by 2026, so their share falls even if habits stay the same. The share from the busiest 30% compares like with like.
- **Would change our mind:** a stable number of customers, where both measures say the same thing.

## Stock is forecast as half of the last 26 weeks

- **Alternatives:** repeat the last 13 weeks, or use the average of all earlier weeks.
- **Why:** it had the smallest average miss when tested on past 13-week periods, using only jobs from before each one. It is also easy to explain.
- **Detail:** the range comes from those past misses. Drawing random months was tried first, but its ranges held too rarely. Testing the final range on past periods, using only what was known at the time, shows it still holds a little less often than the 80% it aims for.
- **Would change our mind:** another method winning over a longer history.

## The first week is left out of a second return rate

- **Alternative:** report only returns within 1 to 180 days.
- **Why:** the date is when a racket was strung. Two rackets dropped off together but strung on different days look like a return visit. The report can show both rates.
- **Would change our mind:** recording drop-off dates, which would settle it.

## The report fills in numbers without running code in the pages

- **Alternative:** Quarto pages with Python cells, which need Jupyter.
- **Why:** `report.py` writes every number to one file, and the pages ask for them by name. That avoids another dependency, keeps the pages easy to read, and lets a test check that every name exists.
- **Detail:** the build stops if a finding no longer holds, because the wording around a number can become wrong even when the number is right.
- **Would change our mind:** readers wanting to see code beside each result.

## Every chart is drawn twice

- **Alternative:** one picture that shrinks to fit a phone.
- **Why:** shrinking a laptop chart to phone width makes its labels about half size. The phone version keeps the same text size in a narrower layout.
- **Would change our mind:** needing interactive charts.

## The number of corrections is not published

- **Alternative:** a full data-quality table with rows corrected and warned about.
- **Why:** in the current file those rows belong to fewer than 5 customers. The methods page gives the rules and the file-level totals instead. `make import` still prints everything locally.
- **Would change our mind:** corrections spread across 5 or more customers.

## GitHub Actions publishes the site

- **Alternative:** commit the built site, or publish it from Brandon's computer.
- **Why:** the site is always built from the `results/` on `main`, after the checks pass, on a machine that has never held the private data.
- **Would change our mind:** needing a private preview of each pull request.

## The heading font is stored in the repo

- **Alternative:** load it from Google Fonts, or use only fonts already on the reader's device.
- **Why:** the headings look the same everywhere, and opening the report contacts no other company. Archivo's license allows this and is kept beside the font.
- **Cost:** one 93 KB file.
- **Would change our mind:** needing several more fonts.

## One command publishes a new spreadsheet

- **Alternatives:** publish whenever the file changes, or have GitHub build from the spreadsheet.
- **Why:** the spreadsheet holds real names, so the work has to happen on Brandon's computer. Publishing can't be fully undone, so the command shows what will change and waits for a `y`. Brandon can turn that question off, as the next entry explains.
- **Detail:** numbers update themselves, but sentences don't. `wording.py` lists the claims typed in the report, and the build stops when one is no longer true.
- **Detail:** any number of new jobs can be published. The first version waited for 5 customers with new jobs, because comparing two versions of the site can hint at what one person had strung. Brandon chose to accept that, since no name is ever published and each version still shows only groups of 5 or more.
- **Cost:** a changed finding needs someone to rewrite a sentence before the site can update.
- **Would change our mind:** never wanting to look before publishing.

## Saving the spreadsheet can publish it without asking

- **Alternative:** always wait for a `y`.
- **Why:** Brandon asked for updates that need no steps. macOS watches the file with its own tool, launchd, so there is no program to leave open and no new dependency.
- **Cost:** a believable mistake in the spreadsheet can go live before anyone looks, and old versions stay in the git history.
- **Detail:** it works in its own copy of the repo. An update switches branches, and doing that in the main folder once undid an edit that was in progress.
- **Detail:** every other check still stops an update. A string name containing any part of a customer's name also stops it, because nobody will be there to notice one.
- **Would change our mind:** a mistake going live that a person would have caught.

## Unfinished periods are left out of comparisons

- **Alternative:** show the current year as soon as it has a job.
- **Why:** a year with one week of jobs looks like a collapse next to a full year, and can describe a few customers. A year, half or quarter is listed once the data reaches its final month. Totals, stock, return rates and monthly forecasts still use every job.
- **Cost:** 2027 stays out of the yearly tables until December 2027.
- **Would change our mind:** comparing the same months of each year instead.

## The report leads with how different players are

- **Alternative:** lead with what to stock and how much the business depends on regulars, as the first version did.
- **Why:** Brandon wants the data to show how individual each player is. It is also the strongest result: nearly every customer has a setup nobody else has used.
- **Detail:** variety is partly chance when there are many options, so the report also gives the figure for strings and tensions dealt at random. Setups themselves are never published, because one can identify a player.
- **Would change our mind:** enough customers that setups start to repeat.
