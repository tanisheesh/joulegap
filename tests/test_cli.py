from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from joulegap import compare as comparing
from joulegap import doctor
from joulegap.cli import main, split_commands
from joulegap.compare import render, summarise
from joulegap.doctor import check_background, check_stability, check_updates, examine
from joulegap.meter import Energy, FakeMeter
from joulegap.runner import CommandRun, RunError
from joulegap.validate import Level, assess, worker_levels
from tests.conftest import ManualClock


def nap(seconds: float) -> list[str]:
    return [sys.executable, "-c", f"import time; time.sleep({seconds})"]


def test_two_commands_are_split_at_double_dashes() -> None:
    assert split_commands(["--", "a", "-x", "--", "b"]) == (["a", "-x"], ["b"])


@pytest.mark.parametrize("words", [["--", "a"], ["--", "a", "--"], ["x", "--", "a", "--", "b"]])
def test_other_shapes_are_errors(words: list[str]) -> None:
    with pytest.raises(ValueError, match=r"commands|unexpected"):
        split_commands(words)


def test_compare_prints_ratios_and_marks_the_fake_meter(
    capsys: pytest.CaptureFixture[str],
) -> None:
    options = ["--runs", "3", "--cooldown", "0"]
    assert main(["compare", *options, "--", *nap(0.15), "--", *nap(0.45)]) == 0
    text = capsys.readouterr().out
    assert "FAKE METER" in text
    assert "power ratio 1.000" in text


def test_compare_refuses_failing_and_very_short_commands() -> None:
    arguments = {"runs": 3, "margin": 0.05, "seed": 1, "cooldown_s": 0.0, "timeout_s": 30.0}
    failing = [sys.executable, "-c", "raise SystemExit(4)"]
    with pytest.raises(RunError, match="exited with code 4"):
        comparing.compare(failing, failing, FakeMeter(), **arguments)  # type: ignore[arg-type]


def test_compare_refuses_instant_commands(monkeypatch: pytest.MonkeyPatch) -> None:
    instant = CommandRun(0.01, Energy(0.01, 0.1, ()), 0)
    monkeypatch.setattr(comparing, "measure_command", lambda *_: instant)
    with pytest.raises(RunError, match="too short"):
        comparing.compare(
            ["a"], ["b"], FakeMeter(), runs=3, margin=0.05, seed=1, cooldown_s=0, timeout_s=1
        )


def runs(time_s: float, power_w: float) -> list[CommandRun]:
    return [
        CommandRun(time_s * k, Energy(time_s * k, time_s * k * power_w, ()), 0)
        for k in (1.0, 1.01, 0.99, 1.0, 1.02)
    ]


@pytest.mark.parametrize(
    ("fast", "watts", "expected"),
    [
        (0.5, 10.0, "agree: B is 2.00x faster and uses 50.0% less energy"),
        (0.5, 30.0, "diverge: B is 2.00x faster and uses 50.0% more energy"),
        (0.5, 20.0, "the same as A's within ±5%"),
        (1.0, 20.0, "no speedup"),
    ],
)
def test_verdict_sentences(fast: float, watts: float, expected: str) -> None:
    result = summarise(runs(1.0, 10.0), runs(fast, watts), 0.05, seed=1)
    assert expected in render(result, 0.05)


@pytest.mark.parametrize(("share", "warned"), [(0.4, True), (0.01, False)])
@pytest.mark.parametrize("cooldown", [0.0, 2.0])
def test_compare_warns_when_other_programs_are_busy(
    monkeypatch: pytest.MonkeyPatch, share: float, warned: bool, cooldown: float
) -> None:
    monkeypatch.setattr(comparing, "background_over", lambda _seconds: share)
    monkeypatch.setattr(comparing, "measure_command", lambda *_: runs(1.0, 10.0)[0])
    result = comparing.compare(
        ["a"], ["b"], FakeMeter(), runs=3, margin=0.05, seed=1, cooldown_s=cooldown, timeout_s=9
    )
    assert result.background == pytest.approx(share)
    lines = render(result, 0.05).splitlines()
    assert ("WARNING: other programs used 40% of the CPU" in lines[-2]) is warned


def test_background_is_averaged_over_all_pauses(monkeypatch: pytest.MonkeyPatch) -> None:
    shares = [0.0, *[0.5] * 8]  # a calm second, then eight busy pauses of one second
    monkeypatch.setattr(comparing, "background_over", lambda _seconds: shares.pop(0))
    monkeypatch.setattr(comparing, "measure_command", lambda *_: runs(1.0, 10.0)[0])
    result = comparing.compare(
        ["a"], ["b"], FakeMeter(), runs=3, margin=0.05, seed=1, cooldown_s=1, timeout_s=9
    )
    assert not shares
    assert result.background == pytest.approx(4 / 9)


def test_missing_command_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as stop:
        main(["compare", "--", "only-one"])
    assert stop.value.code == 2


def test_errors_become_messages_not_tracebacks(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    assert main(["report", "--results", str(tmp_path)]) == 2
    assert "no study" in capsys.readouterr().err


def test_restore_power_without_saved_state(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    assert main(["restore-power"]) == 0
    assert "Nothing to restore" in capsys.readouterr().out


def test_doctor_exit_code_follows_the_checks(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    good = doctor.Check("mains power", True, "plugged in")
    bad = doctor.Check("mains power", False, "running on battery")
    monkeypatch.setattr(doctor, "examine", lambda _meter: [good])
    assert main(["doctor"]) == 0
    monkeypatch.setattr(doctor, "examine", lambda _meter: [good, bad])
    assert main(["doctor"]) == 1
    assert "FAIL  mains power: running on battery" in capsys.readouterr().out


def test_doctor_reports_every_check_on_a_working_meter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "REFERENCE_CODE", "sum(range(10**6))")
    names = [check.name for check in examine(FakeMeter())]
    assert names == [
        "meter found",
        "meter updates",
        "mains power",
        "background CPU",
        "stable readings",
    ]


def test_doctor_notices_a_frozen_counter(clock: ManualClock) -> None:
    check = check_updates(FakeMeter(clock=clock), seconds=0.05)
    assert not check.passed
    assert "0 counter updates" in check.detail


def test_doctor_notices_background_work(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "background_over", lambda _seconds: 0.4)
    assert not check_background(seconds=0.01).passed


def test_doctor_notices_a_failing_reference_job(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "REFERENCE_CODE", "raise SystemExit(1)")
    assert not check_stability(FakeMeter(), runs=2).passed


def level(workers: int, watts: float) -> Level:
    return Level(workers, 0, watts, (), (), 0.0, None, None)


def test_validation_criteria() -> None:
    good = [level(0, 4), level(0, 4.1), level(1, 9), level(1, 9.1), level(12, 18), level(12, 18)]
    assert all(assess(good).values())
    pinned = [level(0, 17), level(0, 18), level(12, 18), level(12, 17.9)]
    assert not assess(pinned)["idle never overlaps load"]
    assert not assess(pinned)["idle well below full load"]
    with pytest.raises(ValueError, match="idle and loaded"):
        assess([level(1, 9)])


def test_equal_idle_and_loaded_power_counts_as_overlap() -> None:
    criteria = assess([level(0, 10), level(1, 10), level(0, 5), level(1, 12)])
    assert criteria["idle never overlaps load"] is False


def test_validation_levels_fit_the_machine() -> None:
    assert worker_levels([[2 * n, 2 * n + 1] for n in range(6)]) == (0, 1, 2, 4, 6, 12)
    assert worker_levels([[2 * n, 2 * n + 1] for n in range(4)]) == (0, 1, 2, 4, 8)
    assert worker_levels([[n] for n in range(16)]) == (0, 1, 2, 4, 16)
    assert worker_levels([[0]]) == (0, 1)


def test_experiment_rejects_runs_that_would_time_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def started(*_arguments: object) -> None:
        pytest.fail("a study was started")

    # A real study takes hours and changes the power plan.
    monkeypatch.setattr("joulegap.experiment.execute.prepare", started)
    monkeypatch.setattr("joulegap.experiment.execute.execute", started)
    assert main(["experiment", "--seconds", "120", "--results", str(tmp_path)]) == 2
    assert "at most 30 seconds" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())


def test_validate_saves_every_level(tmp_path: Path) -> None:
    output = tmp_path / "validation.json"
    options = ["--repeats", "2", "--seconds", "0.3", "--cooldown", "0", "--output", str(output)]
    # A constant fake meter cannot separate idle from load, so the gate must fail.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("joulegap.validate.physical_cores", lambda: [[0]])
        assert main(["validate", *options]) == 1
    document = json.loads(output.read_text())
    assert sorted(item["workers"] for item in document["levels"]) == [0, 0, 1, 1]
    assert document["criteria"]["idle well below full load"] is False
