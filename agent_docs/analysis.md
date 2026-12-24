# Analysis plan

Early figures below come from a one-off check on December 23, 2026 of the 642 dated jobs. They show the questions are worth asking. Reproduce each one in code before it appears in the README or report, and trust the code if they differ.

## Definitions

- **Job:** one racket strung. Use `strung_on` as its date. The 5 undated jobs count toward totals but not toward anything over time.
- **Visit:** one customer on one date, however many rackets. There are 475.
- **Gap:** days between a customer's consecutive visits. The median is 19 days.
- **Active customer:** at least one job in the period.
- **New customer:** first job falls in the period.
- **Returned within 180 days:** a second visit 1 to 180 days after the first. Only count customers whose first visit was at least 180 days before the last date in the data.
- **Top 10 share:** jobs from the 10 busiest customers in that period, divided by all jobs in it.

Data starts January 15, 2024 and ends December 22, 2026, so neither end year is complete.

## 1. How has the business changed?

| | 2024 | 2025 | 2026 |
|---|---|---|---|
| Jobs | 227 | 151 | 264 |
| Active customers | 33 | 45 | 57 |
| New customers | 33 | 32 | 33 |
| Top 10 share | 82% | 59% | 55% |

Jobs fell in 2025 and recovered, while the customer base widened every year.

**What the data shows about 2025:** the drop came from existing customers, not from a lack of new ones.

- New customers held steady: 33, 32 and 33 a year.
- Only 13 of the 33 customers from 2024 came back in 2025.
- The 10 busiest customers of 2024 went from 186 jobs that year to 56 in 2025. That is a fall of 130, more than the whole drop of 76.
- Jobs per active customer went from 6.9 to 3.4, then back up to 4.6 in 2026.
- The slowdown started before 2025: 71 jobs in the second quarter of 2024, then 35 in the third.

**Brandon's account:** his machine's clamps began failing in January 2025 and got much worse by December 2025, when strings would pop at random. He was also focused on other things that year. Present this as the owner's account. The data has no record of machine problems or of jobs turned away.

**How the account fits the data:** only partly, so don't say the clamps caused the drop.

| Half-year | 2024 H1 | 2024 H2 | 2025 H1 | 2025 H2 | 2026 H1 | 2026 H2 |
|---|---|---|---|---|---|---|
| Jobs | 143 | 84 | 79 | 72 | 129 | 135 |

- The big fall came in the second half of 2024, before the clamps began failing.
- Of the 20 customers from 2024 who didn't come back in 2025, 14 had made their last visit of 2024 by May, at least seven months before the clamp trouble.
- The clamps may have helped keep 2025 low. Six of the 10 busiest customers of 2024 still came in 2025, but their jobs halved from 112 to 56. Brandon's reduced focus could explain that equally well, and the data can't separate the two.
- Jobs recovered in early 2026, soon after the clamps were at their worst.

Shade January to December 2025 on the jobs-over-time chart as "clamps failing (owner's account)". Show the data by half-year or quarter, because the yearly table hides when the fall happened. Treat 2025 as an unusual year in trends and forecasts.

**Still to ask Brandon:** when the clamps were repaired or replaced, and what changed in the second half of 2024.

## 2. What should the business stock?

- BG66U fell from 31% of jobs in 2024 to 13% in 2026.
- AB grew from 2 jobs in 2024 to 9 in 2025 and 55 in 2026, now the most used string at 21%.
- In 309 of 377 repeat visits (82%), the customer reused a string from their last visit, so recent use is a sensible guide to future demand.
- **Watch for:** a single customer accounts for about half of the BG65Ti jobs, and the same is true of NBG95. Show how many customers use each string, not only how many jobs. Gosen has 3 customers, so it goes into "Other".

Output: suggested stock per string for the next three months, as a range.

## 3. Do new customers come back?

- 45 of 79 (57%) returned within 180 days. For 90 days it was 42 of 84 (50%), so most who return do it early.
- **Watch for:** yearly groups are small (14 to 33 customers), so differences between years may be noise.
- Don't predict individual return dates. Using a customer's own median gap typically missed by 13 days, against 11 for the overall median (241 predictions).

Output: when to follow up with new customers.

## 4. How predictable is demand?

Forecasting each month from January 2025 to November 2026 using only earlier months, the average miss was:

| Method | Jobs per month |
|---|---|
| Average of the last 3 months | 5.7 |
| Average of all earlier months | 6.6 |
| Same as last month | 7.2 |
| Same month last year | 11.7 |

Last year's pattern did worst, so there's no sign yet of a dependable season. Three years is too short to rule one out.

Output: a jobs-per-month range to plan around, which feeds question 2.

## Report outline

1. The answer: three sentences and one chart
2. The four findings, one section each
3. Recommendations: what to stock, when to follow up, how to keep regulars, what to start recording
4. Limits: no prices, no drop-off dates, one business, small groups
5. Methods page: data cleaning, definitions, tests, link to the code

Recommend recording drop-off date, pickup date, price, machine downtime and jobs turned away from now on, because those would answer the questions this data can't.
