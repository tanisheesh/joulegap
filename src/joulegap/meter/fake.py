"""A deterministic meter for tests, CI and machines without energy counters."""

from __future__ import annotations

import time
from collections.abc import Callable

from joulegap.meter.base import Channel, Reading


class FakeMeter:
    """Integrates a power function over a clock.

    `power_w` maps elapsed seconds to package watts. Core channels share the power above
    `uncore_w` equally. Output from this meter is never a measurement.
    """

    name = "fake"

    def __init__(
        self,
        power_w: Callable[[float], float] | float = 10.0,
        *,
        cores: int = 6,
        uncore_w: float = 4.0,
        clock: Callable[[], float] = time.perf_counter,
        wrap: int | None = None,
    ) -> None:
        self._power = power_w if callable(power_w) else lambda _elapsed: power_w
        self._uncore_w = uncore_w
        self._clock = clock
        self._start = self._last = clock()
        self._package_j = 0.0
        self._core_j = 0.0
        self._cores = cores
        self._wrap = wrap
        self._channels = (
            Channel("package", "package", 1e-9, wrap),
            *(Channel(f"core{i}", "core", 1e-9, wrap) for i in range(cores)),
        )

    @property
    def channels(self) -> tuple[Channel, ...]:
        return self._channels

    def read(self) -> Reading:
        now = self._clock()
        watts = self._power(now - self._start)
        self._package_j += watts * (now - self._last)
        if self._cores:
            self._core_j += max(watts - self._uncore_w, 0.0) / self._cores * (now - self._last)
        self._last = now
        joules = (self._package_j, *([self._core_j] * self._cores))
        counts = [round(j * 1e9) for j in joules]
        if self._wrap is not None:
            counts = [count % self._wrap for count in counts]
        return Reading(now, tuple(counts))

    def close(self) -> None:
        """Nothing to release."""
