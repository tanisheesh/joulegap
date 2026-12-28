"""Design, order, storage and resuming, without real workloads."""

from __future__ import annotations

import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest

from joulegap.experiment import execute as executing
from joulegap.experiment.calibrate import calibrate
from joulegap.experiment.catalog import (
    BY_NAME,
    DEFAULT_STATE,
    REDUCED_STATE,
    Config,
    configs,
    kernels_binary,
    pairs,
    variant_of,
)
from joulegap.experiment.execute import (
    Settings,
    Study,
    execute,
    finished_attempts,
    prepare,
)
from joulegap.experiment.schedule import IDLE, plan
from joulegap.experiment.store import RunStore
from joulegap.runner import Measurement, RunError
from joulegap.system import background_over

QUICK = Settings(
    blocks=2, seed=3, target_s=0.01, cooldown_s=0, settle_s=0, attempts=2, include_reduced=False
)


def measurement(background: float = 0.0, time_s: float = 1.0) -> Measurement:
    return Measurement(
        time_s=time_s,
        energy_j=10.0,
        power_w=10.0,
        cores_j=(1.0,),
        cpu_s=time_s,
        background=background,
        on_mains=True,
        temperature_before_c=None,
        temperature_after_c=None,
        clock_pct=None,
        checksum=1,
    )


def test_all_six_patterns_have_pairs_that_exist() -> None:
    found = pairs()
    assert {pair.pattern for pair in found} == {
        "parallelism",
        "smt",
        "waiting",
        "vectorisation",
        "access order",
        "allocation",
    }
    for pair in found:
        labels = {variant.label for variant in BY_NAME[pair.workload].variants}
        assert {pair.baseline, pair.variant} <= labels


def test_reduced_state_is_a_subset() -> None:
    assert set(configs(REDUCED_STATE)) < set(configs(DEFAULT_STATE))
    with pytest.raises(ValueError, match="unknown power state"):
        configs("turbo")


def test_unknown_variant_is_an_error() -> None:
    with pytest.raises(ValueError, match="no variant"):
        variant_of(Config("dot", "avx512", "small"))


def test_missing_kernels_say_how_to_build(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("JOULEGAP_KERNELS", str(tmp_path / "absent"))
    with pytest.raises(ValueError, match="cargo build"):
        kernels_binary()


def test_plan_is_repeatable_and_complete() -> None:
    design = {DEFAULT_STATE: configs()}
    first, second = plan(dict(design), 3, seed=1), plan(dict(design), 3, seed=1)
    assert first == second != plan(dict(design), 3, seed=2)
    assert [segment.block for segment in first] == [0, 1, 2, 3]
    for segment in first:
        assert {run.config for run in segment.runs} == {*configs(), IDLE}
    assert first[1].runs != first[2].runs


def test_plan_rejects_empty_studies() -> None:
    with pytest.raises(ValueError, match="at least one block"):
        plan({DEFAULT_STATE: configs()}, 0, seed=1)
    with pytest.raises(ValueError, match="default"):
        plan({REDUCED_STATE: configs(REDUCED_STATE)}, 1, seed=1)


def test_store_survives_a_line_cut_short(tmp_path: Path) -> None:
    store = RunStore(tmp_path / "runs.jsonl")
    assert list(store.records()) == []
    store.append({"key": "a"})
    with store.path.open("a", encoding="utf-8") as file:
        file.write('{"key": "b", "tim')
    store.append({"key": "c"})
    assert [record["key"] for record in store.records()] == ["a", "c"]


def test_store_drops_lines_that_are_not_runs(tmp_path: Path) -> None:
    store = RunStore(tmp_path / "runs.jsonl")
    store.path.write_text('5\n[]\n"x"\nnull\n{}\n{"key": "a"}\n')
    assert list(store.records()) == [{"key": "a"}]


def test_only_one_study_writes_to_a_log(tmp_path: Path) -> None:
    store = RunStore(tmp_path / "study" / "runs.jsonl")
    with store.only_writer():
        store.append({"key": "a"})
        assert [record["key"] for record in store.records()] == ["a"]
        with (
            pytest.raises(ValueError, match="in use by another"),
            RunStore(store.path).only_writer(),
        ):
            pass
    with store.only_writer():
        store.append({"key": "b"})
    assert store.path.read_text().count("\n") == 2


def test_calibration_hits_the_target() -> None:
    assert calibrate(lambda units: units * 1e-4, 2.0) == pytest.approx(20_000, rel=0.01)


def test_calibration_never_goes_below_one_unit() -> None:
    assert calibrate(lambda units: units * 9.0, 2.0) == 1
    with pytest.raises(ValueError, match="positive"):
        calibrate(lambda units: 1.0, 0)


def study_in(tmp_path: Path, settings: Settings = QUICK) -> Study:
    study = Study(tmp_path / "study", settings)
    prepare(study, lambda _config, units: measurement(time_s=units * 0.01), "fake")
    return study


def test_interrupted_study_resumes_without_repeats(tmp_path: Path) -> None:
    study = study_in(tmp_path)
    calls = 0

    def stops_early(_config: Config, _units: int) -> Measurement:
        nonlocal calls
        calls += 1
        if calls > 50:
            raise KeyboardInterrupt
        return measurement()

    with pytest.raises(KeyboardInterrupt):
        execute(study, stops_early, calm)
    assert len(list(study.store.records())) == 50

    execute(study_in(tmp_path), lambda _config, _units: measurement(), calm)
    keys = [record["key"] for record in study.store.records()]
    assert len(keys) == len(set(keys)) == 3 * (len(configs()) + 1)


def calm(_seconds: float) -> float:
    return 0.0


def test_a_run_that_never_got_a_quiet_start_repeats_and_stays_on_record(tmp_path: Path) -> None:
    settings = replace(QUICK, quiet_checks=3)
    study = study_in(tmp_path, settings)
    shares = [0.5] * settings.quiet_checks

    execute(
        study,
        lambda _config, _units: measurement(),
        lambda _seconds: shares.pop() if shares else 0.01,
    )
    records = list(study.store.records())
    assert [r["status"] for r in records].count("disturbed") == 1
    assert records[0]["background_before"] == 0.5
    repeated = [r for r in records if r["key"] == records[0]["key"]]
    assert [r["status"] for r in repeated] == ["disturbed", "ok"]


def test_a_study_on_battery_pauses_until_the_charger_is_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plugged = [False, False]
    pauses: list[float] = []
    monkeypatch.setattr(
        psutil,
        "sensors_battery",
        lambda: SimpleNamespace(power_plugged=plugged.pop() if plugged else True),
    )
    monkeypatch.setattr(time, "sleep", pauses.append)
    study = study_in(tmp_path)
    execute(study, lambda _config, _units: measurement(), calm)
    assert pauses.count(executing.MAINS_POLL_S) == 2
    assert capsys.readouterr().out.count("On battery") == 1
    assert {record["status"] for record in study.store.records()} == {"ok"}


def test_a_run_waits_for_other_programs_to_finish(tmp_path: Path) -> None:
    study = study_in(tmp_path)
    shares = [0.02, 0.4, 0.3]
    execute(
        study,
        lambda _config, _units: measurement(),
        lambda _seconds: shares.pop() if shares else 0.0,
    )
    records = list(study.store.records())
    assert records[0]["background_before"] == 0.02
    assert {r["status"] for r in records} == {"ok"}


def test_work_the_system_does_for_a_workload_does_not_drop_its_runs(tmp_path: Path) -> None:
    study = study_in(tmp_path)
    execute(study, lambda _config, _units: measurement(background=0.5), calm)
    assert {r["status"] for r in study.store.records()} == {"ok"}


def test_background_over_is_a_share() -> None:
    assert 0 <= background_over(0.05) <= 1


def test_failures_are_recorded_and_given_up_after_the_last_attempt(tmp_path: Path) -> None:
    study = study_in(tmp_path)

    def broken(config: Config, _units: int) -> Measurement:
        if config.workload == "lock":
            raise RunError("timed out")
        return measurement()

    execute(study, broken, calm)
    failed = [r for r in study.store.records() if r["status"] == "failed"]
    assert len(failed) == 3 * 15 * QUICK.attempts
    assert failed[0]["error"] == "timed out"
    done, _ = finished_attempts(study)
    assert len(done) == 3 * (len(configs()) + 1)


def test_changed_settings_are_refused(tmp_path: Path) -> None:
    study_in(tmp_path)
    changed = Settings(blocks=9, seed=3, include_reduced=False)
    with pytest.raises(ValueError, match="different settings"):
        study_in(tmp_path, changed)


def test_resuming_with_another_meter_is_refused(tmp_path: Path) -> None:
    study = study_in(tmp_path)
    with pytest.raises(ValueError, match="measured with the 'fake' meter"):
        prepare(study, lambda _config, _units: measurement(), "windows-emi")


@pytest.mark.parametrize("seconds", [0, 31])
def test_run_length_must_fit_the_timeout(seconds: float) -> None:
    with pytest.raises(ValueError, match="at most 30 seconds"):
        Settings(blocks=1, seed=1, target_s=seconds)
