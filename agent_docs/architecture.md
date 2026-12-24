# Architecture

This is the starting design. Change it when there's a good reason, update this file in the same pull request, and record why in `docs/DECISIONS.md`.

## Tables

- **customers:** id, name
- **rackets:** id, name (unique)
- **strings:** id, name (unique)
- **jobs:** id, job_number (unique), customer_id, racket_id, string_id, tension, status, received_on, strung_on, picked_up_on, is_paid
- **import_issues:** job_number, field, original value, corrected value, reason, outcome (corrected, warned, rejected)

The dates can be empty, because imported jobs only have `strung_on`. Racket and string names are picked from the lists, with an explicit "add new", so spelling variants can't creep back in.

## Job status

`received` → `strung` → `picked_up`. Moving forward records the date. Moving back is allowed to fix a mistake and clears the later dates.

Paid is separate from status: job 650 was picked up before it was paid for.

For imported jobs: no date is `received`, a date without pickup is `strung`, and picked up is `picked_up`.

## Metric definitions

- **Visit:** one customer on one date. Several rackets on the same day are one visit. The data has 475 visits.
- **Gap:** days between two visits in a row. The median across all customers is 19 days.
- **Usual setup:** the customer's most common racket, string and tension combination. Ties go to the most recent.
- **May be due:** at least 4 visits, and the time since the last one is between 1 and 3 times the customer's own median gap.
- **Lapsed:** same minimum, more than 3 times their median gap.
- **Not enough history:** fewer than 4 visits. Say so in the UI instead of guessing.

On December 23, 2026 these rules give 34 customers with enough history: 7 may be due and 16 have lapsed.

## Why a flag and not a predicted date

A quick check predicted each next visit from the customer's own median gap (241 predictions, at least 4 earlier visits). The typical miss was 13 days. Using the overall median gap for everyone missed by 11. Personal history did not beat the simple baseline, so the app says "may be due" and never shows a predicted date.

Rebuild this check as a script in the repo during milestone 3. Until then, don't quote these numbers in the README.
