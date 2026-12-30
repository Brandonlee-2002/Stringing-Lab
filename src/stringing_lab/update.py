"""Publishes a new spreadsheet to the live site. Run with `make update`.

Everything is checked on this computer first. Nothing goes online until the person running
it types y. Messages never include a customer's name.
"""

import json
import re
import sqlite3
import subprocess
import sys
import time
import urllib.request
from collections.abc import Callable
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from stringing_lab.analysis.stats import SMALLEST_GROUP
from stringing_lab.db import connect, queries
from stringing_lab.importer.load import build_database
from stringing_lab.importer.report import format_issues
from stringing_lab.report import RESULT_FILES, long_date, report_values

CSV = Path("data/stringing-data.csv")
DATABASE = Path("data/stringing.db")
RESULTS = Path("results")
PUBLISHED = ["results", "README.md", "docs/stock-chart.svg"]  # all that an update may change
SITE = "https://brandonlee-2002.github.io/Stringing-Lab/"


class Stop(Exception):
    """A reason not to publish, in words for the person running the update."""


def run(*command: str) -> str:
    """Run a command quietly. Show its output only if it fails."""
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        output = (done.stdout + done.stderr).strip()
        raise Stop(f"This command failed: {' '.join(command)}\n{output[-3000:]}")
    return done.stdout.strip()


def wait_for(check: Callable[[], str], problem: str, tries: int = 30, pause: float = 5) -> str:
    """Ask again until there is an answer."""
    for _ in range(tries):
        answer = check()
        if answer:
            return answer
        time.sleep(pause)
    raise Stop(problem)


def read_results() -> dict[str, dict]:
    return {name: json.loads((RESULTS / f"{name}.json").read_text()) for name in RESULT_FILES}


def check_repo() -> None:
    if run("git", "branch", "--show-current") != "main":
        raise Stop("Switch to the main branch first: git switch main")
    if run("git", "status", "--porcelain"):
        raise Stop("Some files have changes that aren't committed. Commit or undo them first.")
    run("gh", "auth", "status")
    run("git", "pull", "--ff-only")
    if run("git", "rev-list", "origin/main..HEAD"):
        raise Stop("main has commits that aren't on GitHub yet. Push them first.")


def data_problems(conn: sqlite3.Connection, published: dict, today: date) -> list[str]:
    """Signs that the export is wrong, or too small a change to publish safely."""
    now = queries.latest_jobs(conn, after=published["last_date"])
    before = published["totals"]["jobs"]
    problems = []
    if now["last"] > today.isoformat():
        problems.append("A job is dated in the future. Fix the date in the spreadsheet.")
    if now["jobs"] < before:
        problems.append(
            f"The spreadsheet has {now['jobs']} jobs, but the site already shows {before}."
            " This may be an old export."
        )
    if now["last"] < published["last_date"]:
        problems.append("The newest job is older than the newest one on the site.")
    elif now["new_customers"] < SMALLEST_GROUP:
        problems.append(
            f"Fewer than {SMALLEST_GROUP} customers have jobs dated after"
            f" {long_date(published['last_date'])}. Publishing now could show what one person"
            " had strung. Try again after more jobs."
        )
    return problems


def count_names(names: list[str], text: str) -> int:
    """How many customer names appear in the text as whole words, in any letter case."""
    return sum(
        bool(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text, re.IGNORECASE)) for name in names
    )


def summary(before: dict[str, dict], after: dict[str, dict]) -> str:
    """The main numbers on the site, before and after."""
    old, new = report_values(before), report_values(after)

    def sets(results: dict[str, dict]) -> str:
        rows = results["stock"]["stock"]["strings"]
        return ", ".join(f"{row['string']} {row['expected_sets']}" for row in rows)

    lines = [
        ("Data through", old["data"]["last"], new["data"]["last"]),
        ("Jobs", old["data"]["jobs"], new["data"]["jobs"]),
        ("Customers", old["data"]["customers"], new["data"]["customers"]),
        ("Sets to stock", sets(before), sets(after)),
        (
            "Back within 180 days",
            old["returned"]["by_180"]["rate"],
            new["returned"]["by_180"]["rate"],
        ),
        ("Jobs a month", old["month"]["expected"], new["month"]["expected"]),
    ]
    text = [
        f"  {label:<22}{was}" + ("  (no change)" if was == now else f"  ->  {now}")
        for label, was, now in lines
    ]
    # A name typed in the String column by mistake would show up here.
    added = sorted(string_names(after) - string_names(before))
    if added:
        text.append(f"  {'New string names':<22}{', '.join(added)}")
    return "\n".join(text)


def string_names(results: dict[str, dict]) -> set[str]:
    stock = results["stock"]
    rows = [row for year in stock["years"] for row in year["strings"]] + stock["stock"]["strings"]
    return {row["string"] for row in rows} | set(stock["stock"]["strings_in_other"])


def prepare() -> str:
    """Build the new site on this computer. Returns the summary, or stops with a reason."""
    before = read_results()
    if not CSV.is_file():
        raise Stop(f"No spreadsheet found at {CSV}. Export it there first.")
    print("Importing the spreadsheet...")
    try:
        parsed = build_database(CSV, DATABASE)
    except ValueError as error:
        raise Stop(f"The import failed. {error}") from None
    print("\n".join(format_issues(parsed.issues)))
    if any(issue.outcome == "rejected" for issue in parsed.issues):
        raise Stop("Some jobs were rejected. Fix those rows in the spreadsheet and export again.")

    print("Answering the questions...")
    run("make", "analyze")
    if not run("git", "status", "--porcelain", "--", "results"):
        return ""

    with closing(connect(DATABASE)) as conn:
        problems = data_problems(conn, before["business_change"], date.today())
        names = queries.customer_names(conn)
    text = "".join(path.read_text() for path in RESULTS.glob("*.json"))
    found = count_names(names, text)
    if found:
        problems.append(
            f"{found} customer name(s) appear in results/. Look for a name typed in the"
            " String column."
        )
    if problems:
        raise Stop("\n".join(problems))

    print("Building the site and running the tests...")
    run("make", "report")
    run("make", "check")
    return summary(before, read_results())


def wait_for_run(commit: str) -> None:
    """Wait for GitHub to finish its checks on a commit."""
    query = ("--commit", commit, "--limit", "1", "--json", "databaseId")
    run_id = wait_for(
        lambda: run("gh", "run", "list", *query, "--jq", ".[0].databaseId // empty"),
        "GitHub didn't start its checks. Look at the Actions tab on GitHub.",
    )
    run("gh", "run", "watch", run_id, "--exit-status", "--interval", "10")


def live_page_has(text: str) -> bool:
    try:
        # The changing address skips copies of the page that were saved along the way.
        with urllib.request.urlopen(f"{SITE}?now={time.time()}", timeout=20) as page:
            return text in page.read().decode("utf-8")
    except OSError:
        return False


def first_link(output: str) -> str:
    """The line that is a link. GitHub's tool can print hints around it."""
    for line in output.splitlines():
        if line.startswith("https://"):
            return line.strip()
    raise Stop("GitHub didn't return a link to the pull request. Look for it on GitHub.")


def publish() -> None:
    now = datetime.now()
    last = long_date(read_results()["business_change"]["last_date"])
    branch = f"update-data-{now:%Y%m%d-%H%M%S}"
    title = f"Update the report with data through {last}"
    run("git", "switch", "-c", branch)
    run("git", "add", "--", *PUBLISHED)
    run("git", "commit", "-m", title, "-m", "Written by `make update` from a new spreadsheet.")
    commit = run("git", "rev-parse", "HEAD")
    run("git", "push", "-u", "origin", branch)
    body = "Grouped results from a new spreadsheet, written by `make update`."
    pull_request = ("--base", "main", "--head", branch, "--title", title, "--body", body)
    link = first_link(run("gh", "pr", "create", *pull_request))
    print(f"Opened {link}. Waiting for GitHub's checks...")
    try:
        wait_for_run(commit)
        run("gh", "pr", "merge", link, "--merge", "--match-head-commit", commit)
    except (Stop, KeyboardInterrupt) as error:
        waiting = f"The update was not merged. It is waiting at {link}"
        raise Stop(f"{error}\n{waiting}".strip()) from None

    print("Merged. Waiting for the live site...")
    run("git", "switch", "main")
    run("git", "pull", "--ff-only")
    wait_for_run(run("git", "rev-parse", "HEAD"))
    wait_for(
        lambda: "yes" if live_page_has(f"Data through {last}") else "",
        f"The update was published, but {SITE} doesn't show it yet. Check it in a few minutes.",
    )
    print(f"Done. {SITE} now shows data through {last}.")


def confirmed() -> bool:
    try:
        return input("\nPublish this to the live site? [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def tidy_up() -> None:
    """Return to a clean main. Safe because check_repo found nothing uncommitted."""
    run("git", "restore", "--staged", "--worktree", "--", *PUBLISHED)
    if run("git", "branch", "--show-current") != "main":
        run("git", "switch", "main")


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True)  # keep messages in order when saved to a file
    try:
        check_repo()
        try:
            changes = prepare()
            if not changes:
                print("The site already matches this spreadsheet. Nothing to publish.")
                return 0
            print(f"\nWhat will change:\n{changes}")
            print("\nTo look first, open report/_site/index.html")
            if confirmed():
                publish()
            else:
                print("Nothing was published.")
        finally:
            tidy_up()
    except Stop as reason:
        print(f"\nStopped. {reason}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
