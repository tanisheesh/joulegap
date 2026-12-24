"""The meter interface shared by every backend, and the arithmetic on its readings."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

ChannelKind = Literal["package", "core", "other"]


class MeterError(RuntimeError):
    """The meter is missing, unreadable, or returned something that cannot be right."""


@dataclass(frozen=True)
class Channel:
    """One energy counter.

    `wrap` is the number of counts after which the counter restarts at zero, or None when
    the counter is wide enough that it never wraps in practice.
    """

    name: str
    kind: ChannelKind
    joules_per_count: float
    wrap: int | None = None


@dataclass(frozen=True)
class Reading:
    """Raw counts for every channel, with the meter's own timestamp in seconds."""

    time_s: float
    counts: tuple[int, ...]


@dataclass(frozen=True)
class Energy:
    """Energy used between two readings."""

    duration_s: float
    package_j: float
    cores_j: tuple[float, ...]

    @property
    def package_w(self) -> float:
        if self.duration_s <= 0:
            raise MeterError("no counter update between the two readings; measure for longer")
        return self.package_j / self.duration_s


class Meter(Protocol):
    """Anything that can report cumulative energy counts."""

    @property
    def name(self) -> str: ...

    @property
    def channels(self) -> tuple[Channel, ...]: ...

    def read(self) -> Reading: ...

    def close(self) -> None: ...


def package_index(channels: Sequence[Channel]) -> int:
    """Position of the package channel. A meter without one cannot answer our question."""
    found = [i for i, channel in enumerate(channels) if channel.kind == "package"]
    if len(found) != 1:
        raise MeterError(f"expected exactly one package channel, found {len(found)}")
    return found[0]


def count_delta(before: int, after: int, wrap: int | None) -> int:
    """Counts elapsed, allowing for a single wrap when the counter's range is known."""
    if after >= before:
        return after - before
    if wrap is None:
        raise MeterError(f"counter went backwards ({before} to {after}) and has no known range")
    if before > wrap:
        raise MeterError(f"count {before} is outside the counter range {wrap}")
    return wrap - before + after


def energy_between(channels: Sequence[Channel], before: Reading, after: Reading) -> Energy:
    """Convert two readings into joules per channel."""
    if not len(channels) == len(before.counts) == len(after.counts):
        raise MeterError("a channel is missing from one of the readings")
    if after.time_s < before.time_s:
        raise MeterError("the meter's clock went backwards")
    joules = [
        count_delta(b, a, channel.wrap) * channel.joules_per_count
        for channel, b, a in zip(channels, before.counts, after.counts, strict=True)
    ]
    package = package_index(channels)
    cores = tuple(j for c, j in zip(channels, joules, strict=True) if c.kind == "core")
    return Energy(after.time_s - before.time_s, joules[package], cores)
