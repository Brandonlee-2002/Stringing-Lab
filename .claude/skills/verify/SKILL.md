---
name: verify
description: Check a Stringing-Lab change by running the app and trying to break it. Use before calling any change to the app, importer or styling done, but not for docs-only edits.
---

Passing tests don't count as verification. Run the real thing.

1. Run `make check`. Stop and fix anything that fails.
2. **Importer or schema changes:** run `make import` twice. Totals must match `agent_docs/data.md`, and the second run must add nothing. Report counts only, never customer names.
3. **App changes:** run `make demo` and use a browser, never the real database.
   - Add a job, move it to strung, then to picked up, and mark it paid.
   - Open a customer and check that the history and usual setup match the jobs shown.
   - Open every page at 1440px and 390px wide. Look for overflow, overlap, misalignment, missing images and console errors.
   - Try to break what changed: empty fields, a very long name, 2/29 in a non-leap year, a tension of 0, submitting twice, refreshing after submit.
4. If you find a problem, look for it on every other page, fix them all, and start again from step 1.
5. **Before a push:** run `git status` and `git diff --cached --stat`. Nothing from `data/` and no database file may be included.

Finish by saying what you ran, what you saw, and what you couldn't check. If a command doesn't exist yet, say so instead of skipping the step quietly.
