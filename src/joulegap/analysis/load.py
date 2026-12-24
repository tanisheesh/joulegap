"""Read a study's run log into one table of usable runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import polars as pl

from joulegap.experiment.store import RunStore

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
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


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
