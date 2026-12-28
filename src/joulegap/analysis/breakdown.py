"""Splits of the headline numbers by pattern and workload. They were not planned in the protocol."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict
from statistics import fmean
from typing import Any

import numpy as np

from joulegap.analysis.outcomes import Outcome
from joulegap.analysis.power_limit import StatePair
from joulegap.analysis.predictor import Prediction, score

WAITING = "waiting"


def patterns(outcomes: Sequence[Outcome]) -> dict[str, Any]:
    """How far power moved outside the waiting pattern, and where it stayed within the margin."""
    others = [o for o in outcomes if o.pair.pattern != WAITING]
    slower = [o for o in others if o.speedup < 1]
    powers = [o.power.value for o in others]
    return {
        "power_ratio_outside_waiting": [min(powers), max(powers)] if powers else [],
        "slower_variants_outside_waiting": len(slower),
        "slower_variants_using_more_energy": sum(o.energy.value > 1 for o in slower),
        "energy_follows_time": dict(
            Counter(o.pair.pattern for o in outcomes if o.energy_follows_time)
        ),
    }


def predictor(predictions: Sequence[Prediction]) -> dict[str, Any]:
    """The predictor's score inside and outside the waiting pattern."""
    groups = {
        WAITING: [p for p in predictions if p.outcome.pair.pattern == WAITING],
        "other patterns": [p for p in predictions if p.outcome.pair.pattern != WAITING],
    }
    return {
        name: {method: asdict(score(group, method)) for method in ("model", "baseline")}
        for name, group in groups.items()
        if group
    }


def power_change(matched: Sequence[StatePair]) -> dict[str, float]:
    """Mean change in log power ratio, reduced minus default, for each workload."""
    changes: dict[str, list[float]] = {}
    for pair in matched:
        change = float(np.log(pair.reduced.power.value / pair.default.power.value))
        changes.setdefault(pair.default.pair.workload, []).append(change)
    return {name: fmean(values) for name, values in changes.items()}
