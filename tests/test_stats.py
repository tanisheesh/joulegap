from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

from joulegap.stats import (
    Ratio,
    Verdict,
    bootstrap_interval,
    coefficient_of_variation,
    holm,
    judge,
    paired_log_ratios,
    ratio,
)

RNG = np.random.default_rng(7)
SAME = Ratio(1.0, 0.99, 1.01, p_different=0.8, p_equivalent=0.001)
UNCLEAR = Ratio(1.02, 0.9, 1.2, p_different=0.6, p_equivalent=0.3)
LOWER = Ratio(0.5, 0.48, 0.52, p_different=1e-6, p_equivalent=1.0)
HIGHER = Ratio(1.5, 1.4, 1.6, p_different=1e-6, p_equivalent=1.0)


def noisy(level: float, runs: int = 30, spread: float = 0.02) -> list[float]:
    return list(level * np.exp(RNG.normal(0, spread, runs)))


def test_ratio_recovers_a_known_change() -> None:
    result = ratio(noisy(10), noisy(15), 0.05, seed=1)
    assert result.value == pytest.approx(1.5, rel=0.02)
    assert result.low < 1.5 < result.high
    assert result.p_different < 1e-6
    assert result.p_equivalent > 0.99


def test_equal_samples_are_shown_equivalent() -> None:
    result = ratio(noisy(10), noisy(10), 0.05, seed=1)
    assert result.p_equivalent < 0.001


def test_noise_is_neither_different_nor_equivalent() -> None:
    result = ratio([10, 13, 8, 12], [11, 9, 13, 10], 0.05, seed=1)
    assert result.p_different > 0.05
    assert result.p_equivalent > 0.05


def test_shared_drift_cancels_inside_pairs() -> None:
    drift = np.linspace(1, 3, 20)
    result = ratio(list(10 * drift), list(12 * drift), 0.05, seed=1)
    assert result.low == pytest.approx(1.2)
    assert result.high == pytest.approx(1.2)


def test_bootstrap_repeats_with_the_same_seed() -> None:
    logs = np.log(np.asarray(noisy(2)))
    assert bootstrap_interval(logs, 5) == bootstrap_interval(logs, 5)
    assert bootstrap_interval(logs, 5) != bootstrap_interval(logs, 6)


def test_constant_ratio_has_exact_tests() -> None:
    result = ratio([1, 1, 1], [1, 1, 1], 0.05, seed=1)
    assert result.p_different == 1
    assert result.p_equivalent == 0


@pytest.mark.parametrize(
    ("baseline", "variant", "message"),
    [
        ([1, 2, 3], [1, 2], "unpaired"),
        ([1, 2], [1, 2], "at least 3"),
        ([1, 2, 0], [1, 2, 3], "positive"),
        ([1, 2, math.nan], [1, 2, 3], "positive"),
    ],
)
def test_unusable_samples_are_errors(
    baseline: list[float], variant: list[float], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        paired_log_ratios(baseline, variant)


@pytest.mark.parametrize("margin", [0, 1, -0.1])
def test_margin_must_be_a_fraction(margin: float) -> None:
    with pytest.raises(ValueError, match="margin"):
        ratio([1, 2, 3], [1, 2, 3], margin, seed=1)


def test_holm_matches_a_worked_example() -> None:
    assert holm([0.01, 0.04, 0.03, 0.005]) == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert holm([0.9, 0.8]) == [1.0, 1.0]
    assert holm([]) == []


def test_verdicts() -> None:
    assert judge(LOWER, LOWER) == Verdict.AGREES
    assert judge(HIGHER, HIGHER) == Verdict.AGREES
    assert judge(LOWER, HIGHER) == Verdict.DIVERGES
    assert judge(LOWER, SAME) == Verdict.EQUIVALENT
    assert judge(SAME, HIGHER) == Verdict.NO_SPEEDUP


def test_unclear_results_are_never_called_equal() -> None:
    assert judge(LOWER, UNCLEAR) == Verdict.INCONCLUSIVE
    assert judge(UNCLEAR, LOWER) == Verdict.INCONCLUSIVE


def test_small_but_detectable_change_inside_the_margin_is_equivalent() -> None:
    detectable = replace(SAME, value=1.01, p_different=0.001)
    assert judge(LOWER, detectable) == Verdict.EQUIVALENT


def test_coefficient_of_variation() -> None:
    assert coefficient_of_variation([9, 10, 11]) == pytest.approx(0.1)
    with pytest.raises(ValueError, match="two values"):
        coefficient_of_variation([1])
