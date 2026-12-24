"""Ratios with intervals, equivalence tests and the verdict on a comparison.

All tests work on log ratios. Runs are paired by block: run i of the baseline and run i of the
variant were made close together in time, so slow drift cancels inside each pair.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from scipy import stats

MIN_PAIRS = 3
RESAMPLES = 10_000

Array = NDArray[np.float64]
Side = Literal["two-sided", "greater", "less"]


class Verdict(StrEnum):
    """What happened to energy when the variant changed the running time."""

    AGREES = "agrees"
    DIVERGES = "diverges"
    EQUIVALENT = "equivalent"
    NO_SPEEDUP = "no speedup"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True)
class Ratio:
    """Variant divided by baseline: geometric mean, 95% interval and two p-values.

    `p_different` tests for any change. `p_equivalent` is the TOST p-value: small means the
    ratio is inside the margin.
    """

    value: float
    low: float
    high: float
    p_different: float
    p_equivalent: float


def paired_log_ratios(baseline: Sequence[float], variant: Sequence[float]) -> Array:
    if len(baseline) != len(variant):
        raise ValueError(f"unpaired runs: {len(baseline)} baseline, {len(variant)} variant")
    if len(baseline) < MIN_PAIRS:
        raise ValueError(f"need at least {MIN_PAIRS} pairs, got {len(baseline)}")
    a, b = np.asarray(baseline, dtype=np.float64), np.asarray(variant, dtype=np.float64)
    if not (np.all(np.isfinite(a)) and np.all(np.isfinite(b)) and np.all(a > 0) and np.all(b > 0)):
        raise ValueError("ratios need positive, finite values")
    return np.log(b) - np.log(a)


def bootstrap_interval(logs: Array, seed: int, confidence: float = 0.95) -> tuple[float, float]:
    """Percentile bootstrap interval for the mean, resampling whole pairs."""
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(logs), size=(RESAMPLES, len(logs)))
    means = logs[picks].mean(axis=1)
    tail = (1 - confidence) / 2
    low, high = np.quantile(means, [tail, 1 - tail])
    return float(low), float(high)


def _t_test(logs: Array, centre: float, side: Side) -> float:
    if np.ptp(logs) < 1e-12:
        # Without spread beyond rounding error, the comparison is exact.
        mean = float(logs[0])
        holds = {"two-sided": mean != centre, "greater": mean > centre, "less": mean < centre}
        return 0.0 if holds[side] else 1.0
    return float(stats.ttest_1samp(logs.tolist(), centre, alternative=side).pvalue)


def ratio(baseline: Sequence[float], variant: Sequence[float], margin: float, seed: int) -> Ratio:
    """Summarise variant / baseline. `margin` is the equivalence margin, such as 0.05."""
    if not 0 < margin < 1:
        raise ValueError(f"margin must be between 0 and 1, got {margin}")
    logs = paired_log_ratios(baseline, variant)
    low, high = bootstrap_interval(logs, seed)
    bound = math.log1p(margin)
    return Ratio(
        value=math.exp(float(logs.mean())),
        low=math.exp(low),
        high=math.exp(high),
        p_different=_t_test(logs, 0.0, "two-sided"),
        p_equivalent=max(_t_test(logs, -bound, "greater"), _t_test(logs, bound, "less")),
    )


def holm(p_values: Sequence[float]) -> list[float]:
    """Holm-adjusted p-values, in the order given."""
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(p_values) - rank) * p_values[index])
        adjusted[index] = min(running, 1.0)
    return adjusted


def judge(time: Ratio, energy: Ratio, alpha: float = 0.05) -> Verdict:
    """Turn a time ratio and an energy ratio into one verdict.

    Equivalence comes first: an energy change shown to be inside the margin is called
    equivalent even when it is also statistically detectable. Two non-significant results are
    never read as "equal"; they are inconclusive.
    """
    if energy.p_equivalent < alpha:
        return Verdict.EQUIVALENT
    if time.p_equivalent < alpha:
        return Verdict.NO_SPEEDUP
    if time.p_different >= alpha or energy.p_different >= alpha:
        return Verdict.INCONCLUSIVE
    same_direction = (time.value < 1) == (energy.value < 1)
    return Verdict.AGREES if same_direction else Verdict.DIVERGES


def coefficient_of_variation(values: Sequence[float]) -> float:
    """Sample standard deviation divided by the mean."""
    if len(values) < 2:
        raise ValueError("variation needs at least two values")
    data = np.asarray(values, dtype=np.float64)
    return float(data.std(ddof=1) / data.mean())
