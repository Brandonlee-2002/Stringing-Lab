---
name: verify
description: Check a Stringing-Lab change by running the pipeline and looking at the real output. Use before calling any importer, analysis, chart or report work done, but not for edits to notes or docs alone.
---

Passing tests don't count as verification. Look at the real output.

1. Run `make check`. Stop and fix anything that fails.
2. **Importer or schema changes:** run `make import` twice. Totals must match `agent_docs/data.md` both times. Report counts only, never customer names.
3. **Analysis changes:** run `make analyze`, then recompute one headline number per question a second way, such as plain SQL. Compare with `agent_docs/analysis.md` and explain any difference. Check whether removing the busiest customer changes the finding.
4. **Chart or report changes:** run `make report` and open every page in a browser at 1440px and 390px wide.
   - Look for overflow, overlap, clipped labels, missing charts, broken links and console errors.
   - Check that each chart title is true of the chart below it.
   - Check that the numbers in the text match the charts.
5. **Privacy:** search `results/` and the built site for every customer name in the local database, and report only how many matched. It must be 0. No published group may have fewer than 5 customers.
6. If you find a problem, look for it everywhere else, fix all of it, and start again from step 1.
7. **Before a push:** run `git diff --cached --stat`. Nothing from `data/` may be included. After publishing, open the live site and check it too.

Finish by saying what you ran, what you saw, and what you couldn't check. If a command doesn't exist yet, say so instead of skipping the step quietly.
