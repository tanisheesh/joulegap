"""Share out measured energy between functions, and refuse the ones with too little data."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

# About 100 updates of a counter that ticks once per millisecond.
MIN_SECONDS = 0.1

Function = tuple[str, str, int]


@dataclass(frozen=True)
class Sample:
    """What happened between two looks at the program: its stack, innermost first."""

    seconds: float
    joules: float
    stack: tuple[Function, ...]


@dataclass
class Share:
    """Accumulated time and energy of one function."""

    function: Function
    self_s: float = 0.0
    self_j: float = 0.0
    total_s: float = 0.0
    total_j: float = 0.0
    samples: int = 0


def attribute(samples: Iterable[Sample]) -> list[Share]:
    """Give each interval's energy to the innermost function, and its total to all callers.

    A recursive function counts once per sample, so totals never exceed the whole program.
    """
    shares: dict[Function, Share] = {}
    for sample in samples:
        for depth, function in enumerate(dict.fromkeys(sample.stack)):
            share = shares.setdefault(function, Share(function))
            share.total_s += sample.seconds
            share.total_j += sample.joules
            share.samples += 1
            if depth == 0:
                share.self_s += sample.seconds
                share.self_j += sample.joules
    return sorted(shares.values(), key=lambda share: share.total_j, reverse=True)


def split_by_reliability(
    shares: Iterable[Share], min_seconds: float = MIN_SECONDS
) -> tuple[list[Share], list[Share]]:
    """Separate functions with enough accumulated time from those we refuse to report."""
    if min_seconds <= 0:
        raise ValueError(f"minimum time must be positive, got {min_seconds}")
    reported: list[Share] = []
    refused: list[Share] = []
    for share in shares:
        (reported if share.total_s >= min_seconds else refused).append(share)
    return reported, refused
