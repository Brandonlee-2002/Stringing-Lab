# Source data: data/stringing-data.csv

A spreadsheet export, checked December 23, 2026 after Brandon's corrections. If the file is replaced, recount before trusting these numbers.

## Expected totals

| Check | Value |
|---|---|
| Data rows in the file | 2,898 |
| Real jobs (rows with a name) | 647, all at the top |
| Filler rows to skip | 2,251 |
| Distinct customers | 98 |
| Valid dates | 642 |
| Blank dates | 5 |
| Duplicate job numbers | 0 |
| Highest job number | 650 (174, 176 and 268 are unused) |
| Jobs dated 2024 / 2025 / 2026 | 227 / 151 / 264 |
| Status: received / strung / picked up | 5 / 8 / 634 |
| Unpaid | 3 |

## Columns

| Column | Meaning | Import |
|---|---|---|
| Number | Job number, unique | Yes. Matching on it keeps re-imports from adding duplicates |
| Date Completed | Date strung, `M/D/YYYY`. Blank means not strung yet | Yes |
| Name | Customer name, **private** | Local database only |
| NameID, RacketID, StringID | Spreadsheet lookups, `#N/A` on filler rows. Unreliable: `Gosen` and `Ex68` share an ID | No, rebuild them |
| Racket, String | Free text product names | Yes, trimmed |
| Tension | Average of mains and crosses in pounds, 22 to 30. One value is 26.5 | Yes, as is, as a decimal |
| Paid, Picked up | `TRUE` / `FALSE`. Filler rows are `FALSE` too | Yes |
| Gender | Not needed | No |
| Notes | Brandon's private records. **Some contain names** | No, ignore completely |
| 9 unnamed columns, Stringers | Empty | No |

## Import rules

The spreadsheet can be exported again at any time and bring old mistakes back, so the importer must handle them itself.

| Problem | Rule |
|---|---|
| Jobs 225 to 229 dated 12/20/2025 | Correct to 12/20/2024. Brandon confirmed the typo. It has already come back once in a new export |
| String `NBg95` | Correct to `NBG95` |
| Impossible date, such as `2/29/25` | Reject the row and report it. Never guess a date |
| Duplicate job number | Reject the later row and report it |
| Blank date, not picked up | Import as received. Not an error. Brandon confirmed jobs 641 to 645 are waiting to be strung |
| Blank date but picked up | Report it. None today |
| Date more than 60 days earlier than the job before it | Import, with a warning. Expect 1 today: job 137 |
| Racket `AX100ZX` (job 603) | Import as written, no warning. Brandon confirmed it is correct and not a typo for `AX100ZZ` |

Small steps backwards in date are normal, so don't "fix" them. Keep the original value next to every correction so the import report can show both.

## Limits to state honestly

- No prices, so no revenue.
- No drop-off or pickup dates, so no historical turnaround time. Record both for new jobs.
- One stringer and 98 customers. The 10 most frequent account for about 52% of jobs, so averages mostly describe regulars.
