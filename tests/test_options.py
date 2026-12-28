"""Bad options and unusable files must be refused before anything is measured."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from joulegap import compare as comparing
from joulegap import stats, validate
from joulegap.cli import main
from joulegap.experiment import execute
from joulegap.options import FEWEST_PAIRS, number, whole


def measured(*_arguments: object, **_options: object) -> None:
    pytest.fail("something was measured")


@pytest.fixture(autouse=True)
def nothing_is_measured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comparing, "measure_command", measured)
    monkeypatch.setattr(comparing, "background_over", measured)
    monkeypatch.setattr(validate, "measure_level", measured)
    monkeypatch.setattr(execute, "calibrate_all", measured)


def test_numbers_have_limits() -> None:
    assert number(0, 1)("0") == 0
    for text in ("nan", "inf", "-0.1", "1.1", "x", ""):
        with pytest.raises(argparse.ArgumentTypeError, match="from 0 to 1, got"):
            number(0, 1)(text)
    with pytest.raises(argparse.ArgumentTypeError, match="both excluded"):
        number(0, 1, inside=True)("0")


def test_whole_numbers_have_a_lower_limit() -> None:
    assert whole(3)("3") == 3
    for text in ("2", "3.5", "nan", ""):
        with pytest.raises(argparse.ArgumentTypeError, match="whole number from 3"):
            whole(3)(text)


def test_the_fewest_pairs_match_the_statistics() -> None:
    assert FEWEST_PAIRS == stats.MIN_PAIRS


@pytest.mark.parametrize(
    "words",
    [
        *(
            ["compare", *option, "--", "a", "--", "b"]
            for option in (
                ["--runs", "2"],
                ["--margin", "0"],
                ["--margin", "nan"],
                ["--cooldown", "inf"],
                ["--timeout", "inf"],
                ["--timeout", "0"],
                ["--seed", "-1"],
            )
        ),
        ["validate", "--repeats", "1"],
        ["validate", "--seconds", "nan"],
        ["experiment", "--runs", "0"],
        ["experiment", "--max-background", "nan"],
        ["profile", "--interval", "inf", "script.py"],
        ["profile", "--min-time", "nan", "script.py"],
        ["report", "--margin", "1"],
    ],
)
def test_bad_numbers_are_usage_errors(words: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        main(words)
    assert stop.value.code == 2
    assert "must be a" in capsys.readouterr().err


def test_validate_checks_its_output_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["validate", "--output", str(tmp_path)]) == 2
    assert "is a folder" in capsys.readouterr().err
    (tmp_path / "file").write_text("x")
    assert main(["validate", "--output", str(tmp_path / "file" / "v.json")]) == 2
    assert "file" in capsys.readouterr().err


def test_a_study_folder_that_is_a_file_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "main").write_text("x")
    assert main(["experiment", "--skip-reduced", "--results", str(tmp_path)]) == 2
    assert "main" in capsys.readouterr().err


@pytest.mark.parametrize("text", ["{bad", "[]", "{}", json.dumps({"settings": {}, "units": {}})])
@pytest.mark.parametrize("command", ["report", "experiment"])
def test_a_damaged_study_file_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str, text: str
) -> None:
    path = tmp_path / "main" / "study.json"
    path.parent.mkdir()
    path.write_text(text)
    extra = ["--skip-reduced"] if command == "experiment" else []
    assert main([command, *extra, "--results", str(tmp_path)]) == 2
    assert f"{path} is damaged" in capsys.readouterr().err
