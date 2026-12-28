"""Read the saved results and turn them into the rows and numbers that the page shows."""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from joulegap.experiment.catalog import BY_NAME, DEFAULT_STATE, SIZES

NAMES = {
    "mandel": "Mandelbrot image",
    "triad": "Memory triad",
    "lock": "Shared lock",
    "primes_py": "Prime search",
    "poll": "Wait loop",
    "poll_py": "Wait loop",
    "dot": "Dot product",
    "dot_py": "Dot product",
    "matsum": "Matrix sum",
    "matsum_py": "Matrix sum",
    "transpose": "Matrix transpose",
    "alloc": "Buffer allocation",
    "alloc_py": "Buffer allocation",
}

VERDICTS = {
    "agrees": "Time and energy agree",
    "diverges": "Faster, but more energy",
    "equivalent": "Same energy within 5%",
    "no speedup": "No speedup",
    "inconclusive": "Undecided",
}

WAITS = {"small": "0.1 ms", "medium": "1 ms", "large": "5 ms"}


@dataclass(frozen=True)
class Row:
    """One comparison. Ratios are new version over old."""

    state: str
    pattern: str
    workload: str
    baseline: str
    variant: str
    size: str
    speedup: float
    power: float
    energy: float
    energy_low: float
    energy_high: float
    verdict: str

    @property
    def language(self) -> str:
        return BY_NAME[self.workload].language.title()

    @property
    def change(self) -> str:
        if self.pattern in ("parallelism", "smt"):
            workers = "worker" if self.baseline == "w1" else "workers"
            return f"{self.baseline[1:]} {workers} → {self.variant[1:]}"
        return f"{self.baseline} → {self.variant}"


def read_rows(folder: Path) -> list[Row]:
    with (folder / "comparisons.csv").open(encoding="utf-8", newline="") as file:
        rows = [
            Row(
                state=line["state"],
                pattern=line["pattern"],
                workload=line["workload"],
                baseline=line["baseline"],
                variant=line["variant"],
                size=line["size"],
                speedup=float(line["speedup"]),
                power=float(line["power_ratio"]),
                energy=float(line["energy_ratio"]),
                energy_low=float(line["energy_low"]),
                energy_high=float(line["energy_high"]),
                verdict=line["verdict"],
            )
            for line in csv.DictReader(file)
        ]
    if not rows:
        raise ValueError(f"no comparisons in {folder}")
    return sorted(rows, key=lambda row: row.state != DEFAULT_STATE)


def default_rows(rows: Sequence[Row]) -> list[Row]:
    return [row for row in rows if row.state == DEFAULT_STATE]


TIMES = "\u00d7"


def number(value: float) -> str:
    """A ratio without an exponent: 0.00492, 1.07, 201."""
    if value >= 100:
        return f"{value:.0f}"
    if value >= 1:
        return f"{value:.2f}"
    return f"{value:.3g}"


def facts(rows: Sequence[Row], folder: Path) -> dict[str, str]:
    """Every number that appears in a sentence on the page."""
    summary: dict[str, Any] = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    study: dict[str, Any] = json.loads((folder / "study.json").read_text(encoding="utf-8"))
    chosen = default_rows(rows)
    diverging = [row for row in chosen if row.verdict == "diverges"]
    waiting = [row for row in chosen if row.pattern == "waiting"]
    others = [row for row in chosen if row.pattern != "waiting"]
    slower = [row for row in others if row.speedup < 1]
    model, rule = summary["predictor"]["model"], summary["predictor"]["baseline"]
    return {
        "total": str(len(chosen)),
        "agree": str(sum(row.verdict == "agrees" for row in chosen)),
        "diverge": str(len(diverging)),
        "waiting_total": str(len(waiting)),
        "waiting_max": f"{max(row.energy for row in waiting):.1f}",
        "power_low": f"{min(row.power for row in others):.2f}",
        "power_high": f"{max(row.power for row in others):.2f}",
        "slower": str(len(slower)),
        "slower_small": str(sum(row.size == SIZES[0] for row in slower)),
        "slower_more": str(sum(row.energy > 1 for row in slower)),
        "runs": str(study["settings"]["blocks"]),
        "workloads": str(len({row.workload for row in chosen})),
        "decided": str(model["decided"]),
        "model_correct": str(model["correct"]),
        "rule_correct": str(rule["correct"]),
        "reduced_total": str(len(rows) - len(chosen)),
    }
