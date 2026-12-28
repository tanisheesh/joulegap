"""Check command line numbers before anything is measured."""

from __future__ import annotations

import argparse
import math
from collections.abc import Callable

# The statistics need this many paired runs. Kept here because importing them is slow.
FEWEST_PAIRS = 3
# About eleven days. The operating system refuses to wait much longer than this.
LONGEST_S = 1_000_000.0


def number(low: float, high: float, *, inside: bool = False) -> Callable[[str], float]:
    """A number from `low` to `high`. With `inside`, the two ends are not allowed."""

    def parse(text: str) -> float:
        try:
            value = float(text)
        except ValueError:
            value = math.nan
        if low <= value <= high and not (inside and value in (low, high)):
            return value
        ends = ", both excluded" if inside else ""
        raise argparse.ArgumentTypeError(
            f"must be a number from {low:g} to {high:g}{ends}, got '{text}'"
        )

    return parse


def whole(low: int) -> Callable[[str], int]:
    """A whole number that is at least `low`."""

    def parse(text: str) -> int:
        try:
            value = int(text)
        except ValueError:
            value = low - 1
        if value >= low:
            return value
        raise argparse.ArgumentTypeError(f"must be a whole number from {low}, got '{text}'")

    return parse
