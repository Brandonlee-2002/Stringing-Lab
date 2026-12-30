from pathlib import Path

import pytest

from stringing_lab import auto, update


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """A spreadsheet, and lists of what was published and said."""
    csv = tmp_path / "jobs.csv"
    csv.write_text("first")
    said = []
    monkeypatch.setattr(update, "CSV", tmp_path / "publisher" / "jobs.csv")
    monkeypatch.setattr(update, "run", lambda *command: "")
    monkeypatch.setattr(auto, "HANDLED", tmp_path / "handled.txt")
    monkeypatch.setattr(auto, "notify", said.append)
    monkeypatch.setattr(auto.time, "sleep", lambda _: None)
    return csv, said


def test_a_saved_spreadsheet_is_published_once(desk, monkeypatch):
    csv, said = desk
    runs = []

    def publish(may_publish):
        assert may_publish()
        assert update.CSV.read_text() == "first"
        runs.append(1)
        return "Done."

    monkeypatch.setattr(update, "update", publish)
    assert auto.run(csv) == 0
    assert auto.run(csv) == 0
    assert (len(runs), said) == (1, ["Done."])


def test_a_stopped_update_is_reported_and_tried_again(desk, monkeypatch):
    csv, said = desk

    def stop(may_publish):
        raise update.Stop("Some jobs were rejected.\nMore detail")

    monkeypatch.setattr(update, "update", stop)
    assert auto.run(csv) == 1
    assert said == ["The site was not updated. Some jobs were rejected."]
    assert not auto.HANDLED.exists()


def test_a_save_during_an_update_is_published_next(desk, monkeypatch):
    csv, _ = desk
    allowed = []

    def publish(may_publish):
        if not allowed:
            csv.write_text("second")
        allowed.append(may_publish())
        return "Done." if allowed[-1] else "Nothing was published."

    monkeypatch.setattr(update, "update", publish)
    assert auto.run(csv) == 0
    assert allowed == [False, True]
    assert auto.HANDLED.read_text() == auto.fingerprint(csv)


def test_macos_watches_only_the_spreadsheet():
    settings = auto.agent(Path("/project"), "/usr/bin")
    assert settings["WatchPaths"] == ["/project/data/stringing-data.csv"]
    assert settings["ProgramArguments"][-2:] == ["run", "/project/data/stringing-data.csv"]


def test_updates_run_in_a_separate_copy():
    settings = auto.agent(Path("/project"), "/usr/bin")
    assert settings["WorkingDirectory"] == "/project/data/publisher"
    assert settings["EnvironmentVariables"]["PYTHONPATH"] == "/project/data/publisher/src"
