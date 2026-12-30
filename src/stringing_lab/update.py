"""Publishes a new spreadsheet to the live site. Run with `make update`.

Everything is checked on this computer first, then the person running it types y. After
`make auto-on`, auto.py runs the same steps without asking. Messages never include a
customer's name.
"""

import fcntl
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections.abc import Callable
from contextlib import closing, contextmanager
from datetime import date, datetime
from pathlib import Path

from stringing_lab.db import connect, queries
from stringing_lab.importer.load import build_database
from stringing_lab.importer.report import format_issues
from stringing_lab.report import RESULT_FILES, long_date, report_values

CSV = Path("data/stringing-data.csv")
DATABASE = Path("data/stringing.db")
LOCK = Path(tempfile.gettempdir()) / "stringing-lab-update.lock"  # shared by every copy
RESULTS = Path("results")
PUBLISHED = ["results", "README.md", "docs/setups-chart.svg"]  # all that an update may change
SITE = "https://brandonlee-2002.github.io/Stringing-Lab/"
NO_CHANGE = "The site already matches this spreadsheet. Nothing to publish."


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
    """Signs that the export is wrong."""
    now = queries.latest_jobs(conn)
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
    return problems


def count_names(names: list[str], text: str) -> int:
    """How many customer names appear in the text as whole words, in any letter case."""
    return sum(
        bool(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text, re.IGNORECASE)) for name in names
    )


def strings_like_names(strings: set[str], names: list[str]) -> int:
    """How many string names contain a word from a customer's name, such as "AB for Sam"."""
    words = {word.lower() for name in names for word in re.findall(r"\w{3,}", name)}
    return sum(any(word.lower() in words for word in re.findall(r"\w+", s)) for s in strings)


def summary(before: dict[str, dict], after: dict[str, dict]) -> str:
    """The main numbers on the site, before and after."""
    old, new = report_values(before), report_values(after)

    def sets(results: dict[str, dict]) -> str:
        rows = results["stock"]["stock"]["strings"]
        return ", ".join(f"{row['string']} {row['expected_sets']}" for row in rows)

    def own(values: dict) -> str:
        setup = values["setup"]["racket_string_and_tension"]
        return f"{setup['count']} of {setup['total']}"

    lines = [
        ("Data through", old["data"]["last"], new["data"]["last"]),
        ("Jobs", old["data"]["jobs"], new["data"]["jobs"]),
        ("Customers", old["data"]["customers"], new["data"]["customers"]),
        ("With their own setup", own(old), own(new)),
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
    found = count_names(names, text) + strings_like_names(string_names(read_results()), names)
    if found:
        problems.append(
            f"{found} possible customer name(s) appear in results/. Look for a name typed in the"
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


def publish() -> str:
    """Put the prepared results online. Returns the date the live site now reaches."""
    last = long_date(read_results()["business_change"]["last_date"])
    branch = f"update-data-{datetime.now():%Y%m%d-%H%M%S}"
    run("git", "switch", "-c", branch)
    try:
        merge_update(branch, f"Update the report with data through {last}")
    finally:
        undo_local_changes()
        run("git", "switch", "main")

    print("Merged. Waiting for the live site...")
    run("git", "pull", "--ff-only")
    wait_for_run(run("git", "rev-parse", "HEAD"))
    wait_for(
        lambda: "yes" if live_page_has(f"Data through {last}") else "",
        f"The update was published, but {SITE} doesn't show it yet. Check it in a few minutes.",
    )
    return last


def merge_update(branch: str, title: str) -> None:
    """Commit the results, open a pull request, and merge it once GitHub's checks pass."""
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


def confirmed() -> bool:
    try:
        return input("\nPublish this to the live site? [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def undo_local_changes() -> None:
    """Put the published files back. Safe because check_repo found nothing uncommitted."""
    run("git", "restore", "--staged", "--worktree", "--", *PUBLISHED)


@contextmanager
def only_one_update():
    """Two updates at once would switch branches under each other."""
    with LOCK.open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("Another update is already running. Wait for it to finish.") from None
        yield


def update(may_publish: Callable[[], bool]) -> str:
    """Prepare the new site, ask if it may be published, and say how it ended."""
    with only_one_update():
        check_repo()
        approved = False
        try:
            changes = prepare()
            if not changes:
                return NO_CHANGE
            print(f"\nWhat will change:\n{changes}")
            print("\nTo look first, open report/_site/index.html")
            approved = may_publish()
            if not approved:
                return "Nothing was published."
        finally:
            if not approved:
                undo_local_changes()
        # Nothing is undone after the merge, so work started meanwhile is left alone.
        return f"Done. {SITE} now shows data through {publish()}."


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True)  # keep messages in order when saved to a file
    try:
        print(update(confirmed))
    except Stop as reason:
        print(f"\nStopped. {reason}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
