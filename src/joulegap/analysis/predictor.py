"""Predict the energy change of an optimisation without an energy meter.

Inputs are things any profiler gives: the speedup and how many logical CPUs each version keeps
busy. Package power is modelled as a curve that starts at idle power and levels off:

    P(n) = idle + span * (1 - exp(-n / scale))

`idle` comes from the idle samples. `span` and `scale` are fitted on the training workloads.
The predicted energy ratio is then P(n2) / P(n1) / speedup. The baseline to beat assumes that
energy follows time, so its energy ratio is 1 / speedup and it never predicts a divergence.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy import optimize

from joulegap.analysis.outcomes import Outcome
from joulegap.experiment.catalog import BY_NAME
from joulegap.stats import Verdict

Array = NDArray[np.float64]


@dataclass(frozen=True)
class PowerCurve:
    idle_w: float
    span_w: float
    scale: float

    def power(self, busy_cpus: float) -> float:
        return self.idle_w + self.span_w * (1 - math.exp(-max(busy_cpus, 0.0) / self.scale))


def fit_curve(busy_cpus: Sequence[float], power_w: Sequence[float], idle_w: float) -> PowerCurve:
    """Least-squares fit of the curve to mean power against busy CPUs."""
    if len(busy_cpus) != len(power_w) or len(busy_cpus) < 3:
        raise ValueError("the power curve needs at least three matching points")
    n, watts = np.asarray(busy_cpus, dtype=np.float64), np.asarray(power_w, dtype=np.float64)

    def residuals(parameters: Array) -> Array:
        span, scale = parameters
        return np.asarray(idle_w + span * (1 - np.exp(-n / scale)) - watts, dtype=np.float64)

    start = [max(float(watts.max()) - idle_w, 0.1), 1.0]
    # The start has to lie inside the bounds, also on a machine that draws more than 200 W.
    widest = max(200.0, 2 * start[0])
    fit = optimize.least_squares(residuals, start, bounds=([0.0, 0.05], [widest, 50.0]))
    return PowerCurve(idle_w, float(fit.x[0]), float(fit.x[1]))


@dataclass(frozen=True)
class Prediction:
    """Predictions for one comparison, stated for the faster version over the slower one."""

    outcome: Outcome
    actual: float
    model: float
    baseline: float

    @property
    def decided(self) -> bool:
        """The measurement itself says which way energy went."""
        return self.outcome.verdict in (Verdict.AGREES, Verdict.DIVERGES)


@dataclass(frozen=True)
class Point:
    """Mean power and busy CPUs of one configuration."""

    workload: str
    busy_cpus: float
    power_w: float


def _oriented(value: float, *, flip: bool) -> float:
    return 1 / value if flip else value


def _kernel(workload: str) -> str:
    return BY_NAME[workload].kernel


def leave_one_kernel_out(
    outcomes: Sequence[Outcome], points: Sequence[Point], idle_w: float
) -> list[Prediction]:
    """Predict each kernel's workloads with a curve fitted on all other kernels.

    Some kernels exist in Rust and in Python. Both are held out together, because one would
    give away the behaviour of the other.
    """
    predictions = []
    for held_out in dict.fromkeys(_kernel(outcome.pair.workload) for outcome in outcomes):
        training = [point for point in points if _kernel(point.workload) != held_out]
        curve = fit_curve([p.busy_cpus for p in training], [p.power_w for p in training], idle_w)
        for outcome in outcomes:
            if _kernel(outcome.pair.workload) != held_out:
                continue
            before, after = outcome.busy_cpus
            slower = outcome.speedup < 1
            model = curve.power(after) / curve.power(before) / outcome.speedup
            predictions.append(
                Prediction(
                    outcome=outcome,
                    actual=_oriented(outcome.energy.value, flip=slower),
                    model=_oriented(model, flip=slower),
                    baseline=_oriented(1 / outcome.speedup, flip=slower),
                )
            )
    return predictions


@dataclass(frozen=True)
class Score:
    """How well one method did. Sign scores use only comparisons with a decided sign."""

    decided: int
    correct: int
    divergences: int
    divergences_found: int
    false_alarms: int
    mean_abs_log_error: float

    @property
    def accuracy(self) -> float:
        return self.correct / self.decided if self.decided else float("nan")


def score(predictions: Sequence[Prediction], method: str) -> Score:
    """Score `method`, which is "model" or "baseline"."""
    if method not in ("model", "baseline"):
        raise ValueError(f"unknown method '{method}'")
    if not predictions:
        raise ValueError("nothing to score")
    values = [(p, float(getattr(p, method))) for p in predictions]
    decided = [(p.actual > 1, value > 1) for p, value in values if p.decided]
    errors = [abs(math.log(value / p.actual)) for p, value in values]
    return Score(
        decided=len(decided),
        correct=sum(actual == guess for actual, guess in decided),
        divergences=sum(actual for actual, _ in decided),
        divergences_found=sum(actual and guess for actual, guess in decided),
        false_alarms=sum(guess and not actual for actual, guess in decided),
        mean_abs_log_error=sum(errors) / len(errors),
    )
