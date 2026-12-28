"""Read a study's run log into one table of usable runs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import polars as pl

from joulegap.experiment.catalog import SIZES, pairs
from joulegap.experiment.store import RunStore, read_json

KEEP = [
    "block",
    "state",
    "workload",
    "variant",
    "size",
    "units",
    "attempt",
    "status",
    "started_at",
    "time_s",
    "energy_j",
    "power_w",
    "cpu_s",
    "background",
    "background_before",
    "on_mains",
    "temperature_before_c",
    "temperature_after_c",
    "clock_pct",
    "checksum",
    "error",
]


def load_study(folder: Path) -> dict[str, Any]:
    path = folder / "study.json"
    if not path.exists():
        raise ValueError(f"no study in {folder}; run 'joulegap experiment' first")
    return read_json(path, "settings", "meter")


def load_attempts(folder: Path) -> pl.DataFrame:
    """Every attempt, including failed and disturbed ones, with energy per unit of work."""
    records = [
        {name: record.get(name) for name in KEEP}
        for record in RunStore(folder / "runs.jsonl").records()
    ]
    if not records:
        raise ValueError(f"no runs saved in {folder}")
    # Checksums use all 64 bits, which does not fit a signed column.
    for record in records:
        if record["checksum"] is not None:
            record["checksum"] = str(record["checksum"])
    frame = pl.DataFrame(records, infer_schema_length=None)
    return frame.with_columns(
        (pl.col("time_s") / pl.col("units")).alias("time_per_unit_s"),
        (pl.col("energy_j") / pl.col("units")).alias("energy_per_unit_j"),
        (pl.col("cpu_s") / pl.col("time_s")).alias("busy_cpus"),
    )


def usable(attempts: pl.DataFrame) -> pl.DataFrame:
    """Runs that enter the analysis: good status and past the warm-up block."""
    return attempts.filter((pl.col("status") == "ok") & (pl.col("block") > 0))


def check_checksums(runs: pl.DataFrame) -> None:
    """Fail when equal work gave different answers, because its energy cannot be compared."""
    work = ["workload", "size", "units"]
    wrong = (
        runs.filter(pl.col("checksum").is_not_null())
        .group_by(work)
        .agg(pl.col("checksum").n_unique())
        .filter(pl.col("checksum") > 1)
        .sort(work)
    )
    if len(wrong):
        names = ", ".join(f"{row['workload']} {row['size']}" for row in wrong.to_dicts())
        raise ValueError(f"runs of the same work returned different checksums: {names}")


def without_bursts(runs: pl.DataFrame, excess: float) -> pl.DataFrame:
    """Drop runs with more background CPU than usual for their own configuration."""
    usual = pl.col("background").median().over("state", "workload", "variant", "size")
    return runs.filter(pl.col("background") - usual <= excess)


def pair_noise(attempts: pl.DataFrame, state: str) -> dict[str, float]:
    """Spread of the paired log energy ratios behind the comparisons of one power state.

    Uses the first attempt of every run, disturbed or not, so that exclusions cannot hide noise.
    """
    first = attempts.filter(
        (pl.col("state") == state)
        & (pl.col("block") > 0)
        & (pl.col("attempt") == 1)
        & pl.col("energy_per_unit_j").is_not_null()
    )
    spreads = []
    for pair in pairs():
        for size in SIZES:
            here = first.filter((pl.col("workload") == pair.workload) & (pl.col("size") == size))
            base = here.filter(pl.col("variant") == pair.baseline)
            other = here.filter(pl.col("variant") == pair.variant)
            both = base.join(other, on="block", suffix="_v")
            if len(both) >= 3:
                logs = (both["energy_per_unit_j_v"] / both["energy_per_unit_j"]).log()
                spreads.append(logs.std())
    values = pl.Series(spreads, dtype=pl.Float64)
    return {
        "comparisons": len(values),
        "median_sd": float(values.quantile(0.5, "linear") or 0.0),
        "p90_sd": float(values.quantile(0.9, "linear") or 0.0),
    }


def exclusions(attempts: pl.DataFrame) -> pl.DataFrame:
    """How many attempts were kept or dropped, by reason."""
    return (
        attempts.with_columns(
            pl.when(pl.col("block") == 0)
            .then(pl.lit("warm-up"))
            .otherwise(pl.col("status"))
            .alias("outcome")
        )
        .group_by("state", "outcome")
        .len("attempts")
        .sort("state", "outcome")
    )


def idle_power(runs: pl.DataFrame, state: str) -> float:
    """Median package power of the idle samples made in this power state."""
    idle = runs.filter((pl.col("workload") == "idle") & (pl.col("state") == state))
    value = idle["power_w"].median()
    if not isinstance(value, float):
        raise ValueError(f"no idle samples for power state '{state}'")
    return value
