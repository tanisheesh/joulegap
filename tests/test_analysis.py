"""The whole analysis on a synthetic study whose right answers are known."""

from __future__ import annotations

import json
import math
import random
import shutil
from dataclasses import asdict
from pathlib import Path

import polars as pl
import pytest

from joulegap.analysis import breakdown
from joulegap.analysis.load import (
    check_checksums,
    idle_power,
    load_attempts,
    load_study,
    pair_noise,
    usable,
    without_bursts,
)
from joulegap.analysis.outcomes import Outcome, compare_all
from joulegap.analysis.power_limit import limit_effect, match_states
from joulegap.analysis.predictor import (
    Point,
    PowerCurve,
    fit_curve,
    leave_one_kernel_out,
    score,
)
from joulegap.analysis.report import build_report
from joulegap.cli import main
from joulegap.experiment.catalog import DEFAULT_STATE, REDUCED_STATE, Config, configs, variant_of
from joulegap.experiment.execute import Settings
from joulegap.experiment.schedule import plan
from joulegap.experiment.store import write_json
from joulegap.stats import Verdict

IDLE_W = 4.0


def simulated(config: Config, state: str) -> tuple[float, float, float]:
    """Time per unit, power and busy CPUs of a made-up machine.

    `mandel` scales perfectly, `triad` not at all, and spinning keeps one CPU busy.
    """
    if config.workload == "idle":
        return 1.0, IDLE_W, 0.0
    workers = variant_of(config).workers
    busy = float(workers)
    time_s = 1.0 if config.workload == "triad" else 1.0 / workers
    if config.variant == "block":
        busy, time_s = 0.05, 1.3
    elif config.variant in ("numpy", "sse2", "avx2", "row", "blocked", "reuse"):
        time_s = 0.4
    span = 14.0 if state == DEFAULT_STATE else 7.0
    return time_s, IDLE_W + span * (1 - math.exp(-busy / 3)), busy


@pytest.fixture(scope="module")
def study(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("results") / "synthetic"
    write_json(folder / "study.json", {"settings": asdict(Settings(5, 1)), "meter": "fake"})
    rng = random.Random(4)
    design = {DEFAULT_STATE: configs(), REDUCED_STATE: configs(REDUCED_STATE)}
    lines = []
    for segment in plan(dict(design), 5, seed=1):
        for run in segment.runs:
            time_s, power, busy = simulated(run.config, run.state)
            time_s *= math.exp(rng.gauss(0, 0.005))
            power *= math.exp(rng.gauss(0, 0.005))
            lines.append(
                {
                    "key": run.key,
                    "block": run.block,
                    "state": run.state,
                    **asdict(run.config),
                    "units": 2,
                    "attempt": 1,
                    "status": "ok",
                    "time_s": 2 * time_s,
                    "energy_j": 2 * time_s * power,
                    "power_w": power,
                    "cpu_s": 2 * time_s * busy,
                    "background": 0.01,
                    "clock_pct": 150.0,
                    "checksum": 2**63 + 5,
                }
            )
    lines.append({**lines[-1], "status": "disturbed", "energy_j": 1e9})
    (folder / "runs.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))
    return folder


@pytest.fixture(scope="module")
def outcomes(study: Path) -> list[Outcome]:
    runs = usable(load_attempts(study))
    return [o for s in (DEFAULT_STATE, REDUCED_STATE) for o in compare_all(runs, s, 0.05, seed=1)]


def find(outcomes: list[Outcome], label: str, state: str = DEFAULT_STATE) -> Outcome:
    return next(o for o in outcomes if o.label == label and o.state == state)


def test_warm_up_and_disturbed_runs_are_left_out(study: Path) -> None:
    attempts = load_attempts(study)
    kept = usable(attempts)
    assert kept["block"].min() == 1
    assert kept["energy_j"].max() < 1e6  # type: ignore[operator]
    assert len(attempts) > len(kept)
    assert idle_power(kept, DEFAULT_STATE) == pytest.approx(IDLE_W, rel=0.02)


def test_bursts_are_judged_against_the_same_configuration() -> None:
    same = {"state": "default", "workload": "lock", "size": "small"}
    busy = [{**same, "variant": "w12", "background": share} for share in (0.09, 0.1, 0.3)]
    quiet = [{**same, "variant": "w1", "background": share} for share in (0.01, 0.01, 0.09)]
    kept = without_bursts(pl.DataFrame(busy + quiet), 0.05)
    assert kept["background"].to_list() == [0.09, 0.1, 0.01, 0.01]
    assert len(without_bursts(pl.DataFrame(quiet[:1]), 0.05)) == 1


def test_pair_noise_matches_the_simulated_spread(study: Path) -> None:
    attempts = load_attempts(study)
    noise = pair_noise(attempts, DEFAULT_STATE)
    assert noise["comparisons"] == 90
    # Time and power each vary by 0.5% on both sides of a ratio.
    assert noise["median_sd"] == pytest.approx(0.01, rel=0.3)
    assert noise["median_sd"] < noise["p90_sd"]
    assert pair_noise(attempts.head(0), DEFAULT_STATE)["comparisons"] == 0


def test_known_cases_get_the_right_verdict(outcomes: list[Outcome]) -> None:
    assert find(outcomes, "mandel w1→w6 large").verdict == Verdict.AGREES
    assert find(outcomes, "triad w1→w6 large").verdict == Verdict.NO_SPEEDUP
    assert find(outcomes, "poll block→spin small").verdict == Verdict.DIVERGES
    row = find(outcomes, "matsum column→row small")
    assert row.verdict == Verdict.AGREES
    assert row.energy_follows_time


def test_energy_ratio_is_power_ratio_over_speedup(outcomes: list[Outcome]) -> None:
    for outcome in outcomes:
        expected = outcome.power.value / outcome.speedup
        assert outcome.energy.value == pytest.approx(expected, rel=1e-6)


def test_power_limit_effect_has_the_simulated_sign(outcomes: list[Outcome]) -> None:
    matched = match_states(outcomes)
    assert len(matched) == 33
    assert limit_effect(matched, seed=1).power_change < 0
    with pytest.raises(ValueError, match="both power states"):
        limit_effect([], seed=1)


def test_breakdown_separates_waiting_from_the_rest(outcomes: list[Outcome]) -> None:
    default = [o for o in outcomes if o.state == DEFAULT_STATE]
    split = breakdown.patterns(default)
    low, high = split["power_ratio_outside_waiting"]
    assert low <= find(outcomes, "mandel w1→w12 large").power.value <= high
    assert split["energy_follows_time"]["access order"] == 9
    assert "waiting" not in split["energy_follows_time"]
    changes = breakdown.power_change(match_states(outcomes))
    assert set(changes) == {"mandel", "triad", "poll"}
    assert changes["poll"] < 0


def test_breakdown_of_nothing_is_empty() -> None:
    assert breakdown.patterns([])["power_ratio_outside_waiting"] == []
    assert breakdown.predictor([]) == {}
    assert breakdown.power_change([]) == {}


def test_curve_fit_recovers_its_parameters() -> None:
    truth = PowerCurve(5.0, 12.0, 2.5)
    busy = [0.1, 1, 2, 4, 6, 12]
    fitted = fit_curve(busy, [truth.power(n) for n in busy], 5.0)
    assert fitted.span_w == pytest.approx(12, rel=1e-3)
    assert fitted.scale == pytest.approx(2.5, rel=1e-3)
    with pytest.raises(ValueError, match="three"):
        fit_curve([1, 2], [3, 4], 5.0)


def test_curve_fits_a_machine_that_draws_a_lot() -> None:
    truth = PowerCurve(40, 400, 3.0)
    busy = [1, 4, 12, 24]
    fitted = fit_curve(busy, [truth.power(n) for n in busy], 40)
    assert fitted.span_w == pytest.approx(400, rel=1e-3)
    assert fitted.scale == pytest.approx(3, rel=1e-3)


def test_report_writes_everything_and_model_beats_baseline(study: Path, tmp_path: Path) -> None:
    summary = build_report(study, tmp_path / "figures", 0.05, seed=1)
    for name in ("comparisons.csv", "predictions.csv", "summary.json"):
        assert (study / name).stat().st_size > 0
    for name in ("map.png", "predictor.png", "power-limit.png"):
        assert (tmp_path / "figures" / name).stat().st_size > 0
    assert summary["burst_sensitivity"] == {"runs_left_out": 0, "changed_verdicts": []}
    model, baseline = summary["predictor"]["model"], summary["predictor"]["baseline"]
    assert baseline["divergences_found"] == 0 < baseline["divergences"]
    assert model["accuracy"] > baseline["accuracy"]


def test_wrong_checksums_stop_the_report(study: Path, tmp_path: Path) -> None:
    copy = tmp_path / "copy"
    shutil.copytree(study, copy)
    path = copy / "runs.jsonl"
    records = [json.loads(line) for line in path.read_text().splitlines()]
    for record in records:
        record["checksum"] = 7
    broken = next(r for r in records if r["workload"] == "dot" and r["block"] > 0)

    def save() -> None:
        path.write_text("".join(json.dumps(record) + "\n" for record in records))

    save()
    check_checksums(usable(load_attempts(copy)))
    broken["checksum"] = 8
    save()
    with pytest.raises(ValueError, match=f"different checksums: dot {broken['size']}$"):
        build_report(copy, tmp_path / "figures", 0.05, seed=1)


def test_an_output_that_cannot_be_written_is_a_message(
    study: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "figures").write_text("x")
    options = ["--results", str(study.parent), "--study", study.name]
    assert main(["report", *options, "--figures", str(tmp_path / "figures")]) == 2
    assert "figures" in capsys.readouterr().err


def test_the_python_twin_of_a_held_out_kernel_is_held_out_too(outcomes: list[Outcome]) -> None:
    poll = [find(outcomes, "poll block→spin medium")]
    others = [Point("mandel", n, 5 + 12 * (1 - math.exp(-n))) for n in (1.0, 2.0, 4.0, 6.0)]

    def predicted(twin_power: float) -> float:
        points = [*others, Point("poll_py", 1.0, twin_power)]
        return leave_one_kernel_out(poll, points, idle_w=5.0)[0].model

    assert predicted(6.0) == predicted(60.0)


def test_missing_study_and_unknown_method_are_errors(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no study"):
        load_study(tmp_path)
    with pytest.raises(ValueError, match="no runs"):
        load_attempts(tmp_path)
    with pytest.raises(ValueError, match="unknown method"):
        score([], "guess")
