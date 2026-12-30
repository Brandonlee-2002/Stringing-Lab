"""Publishes the spreadsheet whenever it is saved. Turn on with `make auto-on`.

macOS starts `run` when the file changes, and once at each login to catch a change made
while the Mac was off. It works in a separate copy of the repo, called the publisher, so it
never touches files someone is editing.
"""

import hashlib
import os
import plistlib
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from stringing_lab import update

LABEL = "com.stringing-lab.update"
AGENT = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"
PUBLISHER = Path("data/publisher")  # inside data/, so git ignores it
LOG = Path("data/update.log")
HANDLED = Path("data/last-published.txt")  # fingerprint of the last spreadsheet dealt with
TOOLS = ("git", "gh", "quarto", "make")


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def settled_fingerprint(path: Path, pause: float = 5) -> str:
    """Wait until the file stops changing, so a half-saved spreadsheet is never read."""
    before = fingerprint(path)
    while True:
        time.sleep(pause)
        now = fingerprint(path)
        if now == before:
            return now
        before = now


def notify(message: str) -> None:
    script = (
        'on run argv\ndisplay notification (item 1 of argv) with title "Stringing Lab"\nend run'
    )
    subprocess.run(["osascript", "-e", script, message], capture_output=True)


def run(spreadsheet: Path) -> int:
    """Publish the spreadsheet if it is new. Repeat if it was saved again meanwhile."""
    while True:
        saved = settled_fingerprint(spreadsheet)
        if not saved or (HANDLED.is_file() and HANDLED.read_text() == saved):
            return 0
        print(f"\n--- {datetime.now():%Y-%m-%d %H:%M}")
        try:
            outcome = publish_copy(spreadsheet, saved)
        except update.Stop as reason:
            print(f"Stopped. {reason}")
            notify(f"The site was not updated. {str(reason).splitlines()[0]}")
            if fingerprint(spreadsheet) == saved:
                return 1
            continue
        print(outcome)
        if fingerprint(spreadsheet) == saved:
            HANDLED.write_text(saved)
            if outcome != update.NO_CHANGE:
                notify(outcome)


def publish_copy(spreadsheet: Path, saved: str) -> str:
    # Nobody works in the publisher, so clear anything left by an update that was cut off.
    update.run("git", "switch", "--discard-changes", "main")
    update.CSV.parent.mkdir(exist_ok=True)
    shutil.copyfile(spreadsheet, update.CSV)
    # Don't publish if the spreadsheet was saved again. The next round handles that version.
    return update.update(may_publish=lambda: fingerprint(spreadsheet) == saved)


def agent(folder: Path, search_path: str) -> dict:
    """What macOS needs to know: what to run, where, and which file to watch."""
    publisher, spreadsheet, log = folder / PUBLISHER, str(folder / update.CSV), str(folder / LOG)
    python = str(folder / ".venv/bin/python")
    return {
        "Label": LABEL,
        "ProgramArguments": [python, "-m", "stringing_lab.auto", "run", spreadsheet],
        "WorkingDirectory": str(publisher),
        "WatchPaths": [spreadsheet],
        "RunAtLoad": True,
        "EnvironmentVariables": {"PATH": search_path, "PYTHONPATH": str(publisher / "src")},
        "StandardOutPath": log,
        "StandardErrorPath": log,
    }


def make_publisher(folder: Path) -> None:
    """A fresh copy of the repo from GitHub that shares the installed packages."""
    publisher = folder / PUBLISHER
    if publisher.exists():
        shutil.rmtree(publisher)
    source = update.run("git", "remote", "get-url", "origin")
    update.run("git", "clone", "--branch", "main", source, str(publisher))
    (publisher / ".venv").symlink_to(folder / ".venv")
    with (publisher / ".git/info/exclude").open("a") as exclude:
        exclude.write(".venv\n")


def turn_off() -> None:
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    AGENT.unlink(missing_ok=True)


def turn_on(folder: Path) -> None:
    found = {tool: shutil.which(tool) for tool in TOOLS}
    missing = [tool for tool, place in found.items() if not place]
    if missing:
        raise update.Stop(f"Install these first: {', '.join(missing)}")
    # macOS starts programs with a short search path, so spell out where the tools are.
    places = [str(Path(place).parent) for place in found.values()]
    search_path = ":".join(dict.fromkeys([*places, "/usr/bin", "/bin", "/usr/sbin", "/sbin"]))
    with update.only_one_update():
        turn_off()
        make_publisher(folder)
    AGENT.parent.mkdir(parents=True, exist_ok=True)
    AGENT.write_bytes(plistlib.dumps(agent(folder, search_path)))
    update.run("launchctl", "bootstrap", f"gui/{os.getuid()}", str(AGENT))


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True)
    try:
        match sys.argv[1:]:
            case ["run", spreadsheet]:
                return run(Path(spreadsheet))
            case ["on"]:
                turn_on(Path.cwd())
                print(f"Automatic updates are on. Saving {update.CSV} now publishes it.")
            case ["off"]:
                turn_off()
                print("Automatic updates are off. Use make update to publish.")
            case _:
                print("Use on or off.", file=sys.stderr)
                return 1
    except update.Stop as reason:
        print(reason, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
