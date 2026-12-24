"""RQ2: does the divergence change when the processor runs below its power limit?"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from joulegap.analysis.outcomes import Outcome
from joulegap.experiment.catalog import DEFAULT_STATE, REDUCED_STATE


@dataclass(frozen=True)
class StatePair:
    """The same comparison at the default and at the reduced processor limit."""

    default: Outcome
    reduced: Outcome


def match_states(outcomes: Sequence[Outcome]) -> list[StatePair]:
    """Comparisons made in both power states."""
    reduced = {(o.pair, o.size): o for o in outcomes if o.state == REDUCED_STATE}
    return [
        StatePair(o, reduced[o.pair, o.size])
        for o in outcomes
        if o.state == DEFAULT_STATE and (o.pair, o.size) in reduced
    ]


@dataclass(frozen=True)
class LimitEffect:
    """Mean change in log power ratio and log energy ratio, reduced minus default.

    Positive means the variant's extra power or energy is larger below the power limit.
    Intervals resample whole workloads, because sizes of one workload are not independent.
    """

    comparisons: int
    power_change: float
    power_low: float
    power_high: float
    energy_change: float
    energy_low: float
    energy_high: float


def limit_effect(matched: Sequence[StatePair], seed: int, resamples: int = 10_000) -> LimitEffect:
    if not matched:
        raise ValueError("no comparison was made in both power states")
    names = list(dict.fromkeys(pair.default.pair.workload for pair in matched))
    groups = []
    for name in names:
        rows = [
            (
                np.log(pair.reduced.power.value / pair.default.power.value),
                np.log(pair.reduced.energy.value / pair.default.energy.value),
            )
            for pair in matched
            if pair.default.pair.workload == name
        ]
        groups.append(np.asarray(rows, dtype=np.float64))
    everything = np.concatenate(groups).mean(axis=0)
    rng = np.random.default_rng(seed)
    means = np.empty((resamples, 2))
    for i in range(resamples):
        picks = rng.integers(0, len(groups), size=len(groups))
        means[i] = np.concatenate([groups[pick] for pick in picks]).mean(axis=0)
    low, high = np.quantile(means, [0.025, 0.975], axis=0)
    return LimitEffect(
        comparisons=len(matched),
        power_change=float(everything[0]),
        power_low=float(low[0]),
        power_high=float(high[0]),
        energy_change=float(everything[1]),
        energy_low=float(low[1]),
        energy_high=float(high[1]),
    )
