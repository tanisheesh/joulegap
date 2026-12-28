"""Regenerate every table, figure and headline number from the saved runs."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

import polars as pl

from joulegap.analysis import breakdown, figures
from joulegap.analysis.load import (
    exclusions,
    idle_power,
    load_attempts,
    load_study,
    pair_noise,
    usable,
    without_bursts,
)
from joulegap.analysis.outcomes import Outcome, compare_all, in_state, to_frame
from joulegap.analysis.power_limit import limit_effect, match_states
from joulegap.analysis.predictor import Point, Prediction, leave_one_kernel_out, score
from joulegap.experiment.catalog import DEFAULT_STATE
from joulegap.experiment.store import write_json

BURST = 0.05


def power_points(runs: pl.DataFrame, state: str) -> list[Point]:
    """Mean busy CPUs and power of every configuration in one power state."""
    means = (
        runs.filter((pl.col("state") == state) & (pl.col("workload") != "idle"))
        .group_by("workload", "variant", "size", maintain_order=True)
        .agg(pl.col("busy_cpus").mean(), pl.col("power_w").mean())
    )
    return [
        Point(str(row["workload"]), float(row["busy_cpus"]), float(row["power_w"]))
        for row in means.iter_rows(named=True)
    ]


def variation(runs: pl.DataFrame) -> pl.DataFrame:
    """Spread of time and energy per configuration, used to size the main run."""
    return (
        runs.group_by("state", "workload", "variant", "size", maintain_order=True)
        .agg(
            pl.len().alias("runs"),
            pl.col("time_s").median().alias("median_time_s"),
            pl.col("power_w").median().alias("median_power_w"),
            (pl.col("time_per_unit_s").std() / pl.col("time_per_unit_s").mean()).alias("time_cv"),
            (pl.col("energy_per_unit_j").std() / pl.col("energy_per_unit_j").mean()).alias(
                "energy_cv"
            ),
            pl.col("background").median().alias("median_background"),
        )
        .sort("state", "workload", "variant", "size")
    )


def _predictions_frame(predictions: Sequence[Prediction]) -> pl.DataFrame:
    return pl.DataFrame(
        [
            {
                "comparison": p.outcome.label,
                "workload": p.outcome.pair.workload,
                "verdict": str(p.outcome.verdict),
                "measured_energy_ratio": p.actual,
                "model_energy_ratio": p.model,
                "baseline_energy_ratio": p.baseline,
            }
            for p in predictions
        ]
    )


def _verdict_counts(outcomes: Sequence[Outcome]) -> dict[str, dict[str, int]]:
    counts: dict[str, Counter[str]] = {}
    for outcome in outcomes:
        counts.setdefault(outcome.pair.pattern, Counter())[str(outcome.verdict)] += 1
    return {pattern: dict(counter) for pattern, counter in counts.items()}


def burst_sensitivity(
    runs: pl.DataFrame, outcomes: Sequence[Outcome], margin: float, seed: int
) -> dict[str, Any]:
    """Which verdicts change when runs with a burst of background CPU are left out."""
    calm = without_bursts(runs, BURST)
    states = runs["state"].unique(maintain_order=True).to_list()
    again = {
        (o.state, o.label): o.verdict for s in states for o in compare_all(calm, s, margin, seed)
    }
    changed = [
        f"{o.state} {o.label}: {o.verdict} to {again.get((o.state, o.label), 'too few runs')}"
        for o in outcomes
        if again.get((o.state, o.label)) != o.verdict
    ]
    return {"runs_left_out": len(runs) - len(calm), "changed_verdicts": changed}


def build_report(folder: Path, figure_folder: Path, margin: float, seed: int) -> dict[str, Any]:
    """Write tables beside the runs, figures to `figure_folder`, and return the summary."""
    study = load_study(folder)
    attempts = load_attempts(folder)
    runs = usable(attempts)
    attempts.write_parquet(folder / "runs.parquet")
    variation(runs).write_csv(folder / "variation.csv", float_precision=5)
    exclusions(attempts).write_csv(folder / "exclusions.csv")

    states = runs["state"].unique(maintain_order=True).to_list()
    outcomes = [o for state in states for o in compare_all(runs, state, margin, seed)]
    if not outcomes:
        raise ValueError("no comparison has three complete blocks yet")
    to_frame(outcomes).write_csv(folder / "comparisons.csv", float_precision=6)

    default = in_state(outcomes)
    idle_w = idle_power(runs, DEFAULT_STATE)
    predictions = leave_one_kernel_out(default, power_points(runs, DEFAULT_STATE), idle_w)
    _predictions_frame(predictions).write_csv(folder / "predictions.csv", float_precision=5)
    figures.draw_map(default, figure_folder / "map.png")
    figures.draw_predictor(predictions, figure_folder / "predictor.png")

    summary: dict[str, Any] = {
        "margin": margin,
        "meter": study["meter"],
        "usable_runs": len(runs),
        "pair_noise": {state: pair_noise(attempts, state) for state in states},
        "idle_w": {state: idle_power(runs, state) for state in states},
        "verdicts": {state: _verdict_counts(in_state(outcomes, state)) for state in states},
        "energy_follows_time": {
            state: sum(o.energy_follows_time for o in in_state(outcomes, state)) for state in states
        },
        "comparisons": {state: len(in_state(outcomes, state)) for state in states},
        "predictor": {
            method: {**asdict(result), "accuracy": result.accuracy}
            for method in ("model", "baseline")
            for result in [score(predictions, method)]
        },
    }
    summary["burst_sensitivity"] = burst_sensitivity(runs, outcomes, margin, seed)
    summary["breakdown"] = {
        "patterns": {state: breakdown.patterns(in_state(outcomes, state)) for state in states},
        "predictor": breakdown.predictor(predictions),
    }
    matched = match_states(outcomes)
    if matched:
        summary["power_limit"] = asdict(limit_effect(matched, seed))
        summary["breakdown"]["power_change"] = breakdown.power_change(matched)
        figures.draw_power_limit(matched, figure_folder / "power-limit.png")
    write_json(folder / "summary.json", summary)
    return summary


def draw_validation_figure(source: Path, figure_folder: Path) -> None:
    levels = json.loads(source.read_text(encoding="utf-8"))["levels"]
    figures.draw_validation(levels, figure_folder / "validation.png")
