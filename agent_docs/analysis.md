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

- **Setup:** one racket model, one string and one tension, as written in the spreadsheet. A customer has a setup of their own when no other customer has ever used that exact combination. Uses all jobs, dated or not.

## Main question: how different is each player's setup?

This leads the report. On December 30, 2026, with 649 jobs:

- 34 of 98 customers had a racket nobody else had, 71 a racket and string, and 95 a full setup.
- Counting only each customer's latest setup gives 96 of 98.
- **Watch for:** some variety is chance. Shuffling strings and tensions between jobs still leaves about 83. Say so wherever the finding is explained.
- **Tension by year:** average each customer first, then across customers, so regulars count once. 27.5 pounds in 2024, 26.8 in 2025 and 26.9 in 2026. Customers under 28 pounds went from 15 to 34 to 40, and those at 28 or more from 18 to 11 to 17. Split at 28 because the groups below 26 have fewer than 5 customers.
- **Privacy:** a setup can identify a player, so never publish one. Publish only how many customers have their own.

## 1. How has the business changed?

Not in the report since December 2026, by Brandon's choice. Only the yearly table on the methods page uses it.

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

**When the drop happened:** the yearly table hides this, so show the data by half-year or quarter.

| Half-year | 2024 H1 | 2024 H2 | 2025 H1 | 2025 H2 | 2026 H1 | 2026 H2 |
|---|---|---|---|---|---|---|
| Jobs | 143 | 84 | 79 | 72 | 129 | 135 |

- The big fall came in the second half of 2024, not in 2025.
- Of the 20 customers from 2024 who didn't come back in 2025, 14 had made their last visit of 2024 by May.
- Jobs recovered in early 2026.

The data shows when jobs fell and which customers came less, but not why, so the report gives no cause. Treat 2025 as an unusual year in trends and forecasts.

**Still to ask Brandon:** what changed in the second half of 2024.

## 2. What should the business stock?

- BG66U fell from 31% of jobs in 2024 to 13% in 2026.
- AB had fewer than 5 customers in both 2024 and 2025. In 2026 it had 55 jobs, and it's now the most used string at 21%.
- In 309 of 377 repeat visits (82%), the customer reused a string from their last visit, so recent use is a sensible guide to future demand.
- **Watch for:** some strings depend heavily on one customer. Show how many customers use each string, not only how many jobs. A string with fewer than 5 customers in a period goes into "Other".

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
