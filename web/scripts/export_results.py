"""Write the saved results of the main study to the file that the website reads."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from joulegap.experiment.catalog import BY_NAME, DEFAULT_STATE, SIZES

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "main"
EXAMPLE = ROOT / "results" / "examples" / "compare-primes.txt"
OUTPUT = ROOT / "web" / "src" / "data" / "results.json"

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

Row = dict[str, Any]


def _change(line: dict[str, str]) -> str:
    before, after = line["baseline"], line["variant"]
    if line["pattern"] in ("parallelism", "smt"):
        return f"{before[1:]} to {after[1:]} workers"
    return f"{before} to {after}"


def read_rows(folder: Path) -> list[Row]:
    """All comparisons, those with boost on first. Ratios are new version over old."""
    with (folder / "comparisons.csv").open(encoding="utf-8", newline="") as file:
        rows: list[Row] = [
            {
                "state": line["state"],
                "pattern": line["pattern"],
                "workload": NAMES[line["workload"]],
                "language": BY_NAME[line["workload"]].language.title(),
                "change": _change(line),
                "size": line["size"],
                "speedup": float(line["speedup"]),
                "power": float(line["power_ratio"]),
                "energy": float(line["energy_ratio"]),
                "energyLow": float(line["energy_low"]),
                "energyHigh": float(line["energy_high"]),
                "verdict": line["verdict"],
            }
            for line in csv.DictReader(file)
        ]
    if not rows:
        raise ValueError(f"no comparisons in {folder}")
    return sorted(rows, key=lambda row: row["state"] != DEFAULT_STATE)


def default_rows(rows: list[Row]) -> list[Row]:
    return [row for row in rows if row["state"] == DEFAULT_STATE]


def facts(rows: list[Row], folder: Path) -> dict[str, float]:
    """Every number that appears in a sentence on the page."""
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    study = json.loads((folder / "study.json").read_text(encoding="utf-8"))
    chosen = default_rows(rows)
    waiting = [row for row in chosen if row["pattern"] == "waiting"]
    others = [row for row in chosen if row["pattern"] != "waiting"]
    slower = [row for row in others if row["speedup"] < 1]
    model, rule = summary["predictor"]["model"], summary["predictor"]["baseline"]
    return {
        "total": len(chosen),
        "reducedTotal": len(rows) - len(chosen),
        "runs": study["settings"]["blocks"],
        "agree": sum(row["verdict"] == "agrees" for row in chosen),
        "diverge": sum(row["verdict"] == "diverges" for row in chosen),
        "waitingMaxEnergy": round(max(row["energy"] for row in waiting), 1),
        "powerLow": round(min(row["power"] for row in others), 2),
        "powerHigh": round(max(row["power"] for row in others), 2),
        "slower": len(slower),
        "slowerSmall": sum(row["size"] == SIZES[0] for row in slower),
        "slowerMoreEnergy": sum(row["energy"] > 1 for row in slower),
        "decided": model["decided"],
        "modelCorrect": model["correct"],
        "ruleCorrect": rule["correct"],
    }


def render(folder: Path = RESULTS, example: Path = EXAMPLE) -> str:
    rows = read_rows(folder)
    lines = "".join(f"    {json.dumps(row)},\n" for row in rows).rstrip(",\n")
    numbers = json.dumps(facts(rows, folder))
    output = json.dumps(example.read_text(encoding="utf-8").rstrip().split("\n"))
    return f'{{\n  "facts": {numbers},\n  "example": {output},\n  "rows": [\n{lines}\n  ]\n}}\n'


if __name__ == "__main__":
    OUTPUT.write_text(render(), encoding="utf-8", newline="\n")
