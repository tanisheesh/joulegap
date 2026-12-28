"""Run one piece of work and measure its time, energy and surroundings."""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import threading
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import IO

import psutil

from joulegap.meter import Energy, Meter, Reading, energy_between, energy_over, open_meter
from joulegap.system import Sensors, background_share, cpu_snapshot, on_mains_power

# Workloads must not start their own thread pools behind the experiment's back.
SINGLE_THREADED_MATH = {
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
}

# More than any single processor package draws. Decides how often a wrapping counter is read.
HIGHEST_POWER_W = 1000.0


class RunError(RuntimeError):
    """The workload failed, timed out or broke the handshake."""


@dataclass(frozen=True)
class Measurement:
    """One measured run. Energy is for the whole package, with nothing subtracted."""

    time_s: float
    energy_j: float
    power_w: float
    cores_j: tuple[float, ...]
    cpu_s: float
    background: float
    on_mains: bool
    temperature_before_c: float | None
    temperature_after_c: float | None
    clock_pct: float | None
    checksum: int | None = None


@dataclass
class Instruments:
    """The meters used for a run: a quick one for the window and a full one for the cores."""

    package: Meter
    full: Meter
    sensors: Sensors

    def close(self) -> None:
        self.package.close()
        self.full.close()
        self.sensors.close()


def open_instruments(choice: str | None = None) -> Instruments:
    """Open everything a measured run needs."""
    return Instruments(open_meter(choice, cores=False), open_meter(choice), Sensors())


def _kill_tree(pid: int) -> None:
    try:
        process = psutil.Process(pid)
        family = [*process.children(recursive=True), process]
    except psutil.NoSuchProcess:
        return
    for member in family:
        try:
            member.kill()
        except psutil.NoSuchProcess:
            continue


@contextmanager
def _deadline(process: subprocess.Popen[str], timeout_s: float) -> Iterator[threading.Event]:
    """Kill the process and its children if the block outlasts the timeout."""
    expired = threading.Event()

    def expire() -> None:
        expired.set()
        _kill_tree(process.pid)

    timer = threading.Timer(timeout_s, expire)
    timer.start()
    try:
        yield expired
    finally:
        timer.cancel()
        _kill_tree(process.pid)
        process.wait()


def _expect(stream: IO[str], word: str, fields: int) -> list[str]:
    parts = stream.readline().split()
    if len(parts) != fields + 1 or parts[0] != word:
        raise RunError(f"expected {word} from the workload, got '{' '.join(parts)}'")
    return parts[1:]


def _last_words(process: subprocess.Popen[str]) -> str:
    """What a broken workload wrote to stderr, stopping it first if it is still running."""
    try:
        process.wait(2)
    except subprocess.TimeoutExpired:
        _kill_tree(process.pid)
    return process.stderr.read().strip() if process.stderr else ""


def _cpu_seconds(process: psutil.Process) -> float:
    times = process.cpu_times()
    return float(times.user + times.system)


def measure_region(
    command: Sequence[str], instruments: Instruments, timeout_s: float = 60.0
) -> Measurement:
    """Measure the region a workload marks with the READY / GO / DONE handshake."""
    environment = {**os.environ, **SINGLE_THREADED_MATH}
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=environment,
    )
    assert process.stdin is not None
    assert process.stdout is not None
    assert process.stderr is not None
    with _deadline(process, timeout_s) as expired:
        try:
            (pid,) = _expect(process.stdout, "READY", 1)
            worker = psutil.Process(int(pid))
            temperature_before, _ = instruments.sensors.sample()
            full_before = instruments.full.read()
            cpu_before, own_before = cpu_snapshot(), _cpu_seconds(worker)
            before = instruments.package.read()
            process.stdin.write("GO\n")
            process.stdin.flush()
            elapsed_ns, child_cpu_ns = _expect(process.stdout, "DONE", 2)
            after = instruments.package.read()
            own_after, cpu_after = _cpu_seconds(worker), cpu_snapshot()
            full_after = instruments.full.read()
            temperature_after, clock = instruments.sensors.sample()
            process.stdin.write("\n")
            process.stdin.flush()
            (checksum,) = _expect(process.stdout, "SUM", 1)
            process.wait()
        except (RunError, OSError, ValueError, psutil.Error) as error:
            if expired.is_set():
                raise RunError(f"timed out after {timeout_s:g} s") from error
            detail = _last_words(process)
            raise RunError(detail or str(error)) from error
    if process.returncode != 0:
        raise RunError(f"workload exited with code {process.returncode}")
    package = energy_between(instruments.package.channels, before, after)
    cores = energy_between(instruments.full.channels, full_before, full_after)
    cpu_s = own_after - own_before + int(child_cpu_ns) / 1e9
    return Measurement(
        time_s=int(elapsed_ns) / 1e9,
        energy_j=package.package_j,
        power_w=package.package_w,
        cores_j=cores.cores_j,
        cpu_s=cpu_s,
        background=background_share(cpu_before, cpu_after, cpu_s),
        on_mains=on_mains_power(),
        temperature_before_c=temperature_before,
        temperature_after_c=temperature_after,
        clock_pct=clock,
        checksum=int(checksum),
    )


@dataclass(frozen=True)
class CommandRun:
    """A whole process measured from launch to exit."""

    time_s: float
    energy: Energy
    exit_code: int


def _locate(program: str) -> str:
    """Absolute path of a program. Windows cannot start relative paths written with slashes."""
    found = shutil.which(program)
    return str(Path(found).absolute()) if found else program


def _wait(
    process: subprocess.Popen[bytes], meter: Meter, timeout_s: float
) -> tuple[int, list[Reading]]:
    """Wait for the exit code. Also return readings close enough to notice every counter wrap.

    The 32-bit counters behind Linux powercap can wrap within minutes. The Windows counter does
    not wrap, so nothing is read there while the command runs.
    """
    ranges = [c.wrap * c.joules_per_count for c in meter.channels if c.wrap is not None]
    step = min(ranges) / HIGHEST_POWER_W if ranges else math.inf
    deadline = time.perf_counter() + timeout_s
    readings: list[Reading] = []
    while True:
        try:
            left = max(deadline - time.perf_counter(), 0.0)
            return process.wait(min(step, left)), readings
        except subprocess.TimeoutExpired:
            if time.perf_counter() >= deadline:
                raise
            readings.append(meter.read())


def measure_command(command: Sequence[str], meter: Meter, timeout_s: float) -> CommandRun:
    """Measure a command from launch to exit, discarding its output."""
    located = [_locate(command[0]), *command[1:]]
    before = meter.read()
    start = time.perf_counter()
    try:
        process = subprocess.Popen(
            located, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except OSError as error:
        raise RunError(f"cannot start '{command[0]}': {error.strerror}") from error
    try:
        exit_code, during = _wait(process, meter, timeout_s)
    except subprocess.TimeoutExpired as error:
        raise RunError(f"timed out after {timeout_s:g} s") from error
    finally:
        _kill_tree(process.pid)
        process.wait()
    elapsed = time.perf_counter() - start
    energy = energy_over(meter.channels, [before, *during, meter.read()])
    return CommandRun(elapsed, energy, exit_code)


def measure_idle(instruments: Instruments, seconds: float) -> Measurement:
    """Measure the machine while we do nothing."""
    temperature_before, _ = instruments.sensors.sample()
    full_before, cpu_before = instruments.full.read(), cpu_snapshot()
    before, start = instruments.package.read(), time.perf_counter()
    time.sleep(seconds)
    elapsed, after = time.perf_counter() - start, instruments.package.read()
    cpu_after, full_after = cpu_snapshot(), instruments.full.read()
    temperature_after, clock = instruments.sensors.sample()
    package = energy_between(instruments.package.channels, before, after)
    cores = energy_between(instruments.full.channels, full_before, full_after)
    return Measurement(
        time_s=elapsed,
        energy_j=package.package_j,
        power_w=package.package_w,
        cores_j=cores.cores_j,
        cpu_s=0.0,
        background=background_share(cpu_before, cpu_after),
        on_mains=on_mains_power(),
        temperature_before_c=temperature_before,
        temperature_after_c=temperature_after,
        clock_pct=clock,
    )
