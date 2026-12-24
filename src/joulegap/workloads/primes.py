"""Parallel Python: count primes by trial division in a pool of processes.

This module imports nothing heavy, because every pool worker imports it when it starts.
"""

from __future__ import annotations

import multiprocessing
import os

import psutil

CHUNKS = 48


def count_primes(bounds: tuple[int, int]) -> int:
    """Number of primes in [low, high)."""
    low, high = bounds
    found = 0
    for number in range(max(low, 2), high):
        divisor = 2
        while divisor * divisor <= number:
            if number % divisor == 0:
                break
            divisor += 1
        else:
            found += 1
    return found


def _pin_worker(cpus: list[int]) -> None:
    index = multiprocessing.current_process()._identity[0] - 1
    psutil.Process(os.getpid()).cpu_affinity([cpus[index % len(cpus)]])


class Primes:
    """One unit counts the primes below `limit`, starting a new pool each time.

    Starting processes is slow on Windows, and that cost belongs to choosing this design. With
    one worker the count runs in the calling process, as sequential code would.
    """

    def __init__(self, limit: int, cpus: list[int]) -> None:
        step = limit // CHUNKS
        self._chunks = [
            (i * step, limit if i == CHUNKS - 1 else (i + 1) * step) for i in range(CHUNKS)
        ]
        self._cpus = cpus
        self.total = 0
        self.child_cpu_s = 0.0

    def run(self, units: int) -> None:
        for _ in range(units):
            if len(self._cpus) == 1:
                self.total += sum(count_primes(chunk) for chunk in self._chunks)
                continue
            context = multiprocessing.get_context("spawn")
            with context.Pool(len(self._cpus), _pin_worker, (self._cpus,)) as pool:
                self.total += sum(pool.map(count_primes, self._chunks, chunksize=1))
                # Read before the pool closes. This includes starting each interpreter.
                for child in psutil.Process().children(recursive=True):
                    times = child.cpu_times()
                    self.child_cpu_s += times.user + times.system

    def checksum(self) -> int:
        return self.total
