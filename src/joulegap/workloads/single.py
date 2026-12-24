"""Single-process Python workloads: waiting, vectorisation, access order and allocation."""

from __future__ import annotations

import time

import numpy as np
from numpy.typing import NDArray

Matrix = NDArray[np.float64]


class Poll:
    """Wait for a deadline by sleeping or by spinning on the clock, then handle the event."""

    def __init__(self, wait_s: float, *, spin: bool) -> None:
        self._wait_s = wait_s
        self._spin = spin
        self._state = 1

    def run(self, units: int) -> None:
        for _ in range(units):
            if self._spin:
                due = time.perf_counter() + self._wait_s
                while time.perf_counter() < due:
                    pass
            else:
                time.sleep(self._wait_s)
            for step in range(200):
                self._state = (self._state ^ step) * 1_099_511_628_211 & 0xFFFFFFFFFFFFFFFF

    def checksum(self) -> int:
        return self._state


class Dot:
    """Dot product with a Python loop or with NumPy. Values are small, so sums are exact."""

    TOUCHED = 1 << 18

    def __init__(self, length: int, *, vectorised: bool) -> None:
        self._x = (np.arange(length) % 13).astype(np.float64)
        self._y = (np.arange(length) % 11).astype(np.float64)
        self._lists = (self._x.tolist(), self._y.tolist())
        self._passes = self.TOUCHED // length
        self._vectorised = vectorised
        self._total = 0.0

    def run(self, units: int) -> None:
        x, y = self._lists
        for _ in range(units * self._passes):
            if self._vectorised:
                self._total += float(np.dot(self._x, self._y))
            else:
                subtotal = 0.0
                for a, b in zip(x, y, strict=True):
                    subtotal += a * b
                self._total += subtotal

    def checksum(self) -> int:
        return int(self._total)


class MatSum:
    """Add up a row-major NumPy matrix one column at a time or one row at a time."""

    TOUCHED = 4 << 20

    def __init__(self, side: int, *, by_rows: bool) -> None:
        self._data: Matrix = (np.arange(side * side) % 17).astype(np.float64).reshape(side, side)
        self._passes = self.TOUCHED // (side * side)
        self._by_rows = by_rows
        self._total = 0.0

    def run(self, units: int) -> None:
        lines = self._data if self._by_rows else self._data.T
        for _ in range(units * self._passes):
            for line in lines:
                self._total += float(line.sum())

    def checksum(self) -> int:
        return int(self._total)


class Alloc:
    """Scale and shift an array into new arrays each time, or into one reused buffer."""

    TOUCHED = 2 << 20

    def __init__(self, length: int, *, reuse: bool) -> None:
        self._source = (np.arange(length) % 101).astype(np.float64)
        self._passes = self.TOUCHED // length
        self._reuse = reuse
        self._total = 0.0

    def run(self, units: int) -> None:
        source = self._source
        buffer = np.empty_like(source)
        for _ in range(units * self._passes):
            if self._reuse:
                np.multiply(source, 3.0, out=buffer)
                np.add(buffer, 1.0, out=buffer)
                self._total += float(buffer[-1])
            else:
                self._total += float((source * 3.0 + 1.0)[-1])

    def checksum(self) -> int:
        return int(self._total)
