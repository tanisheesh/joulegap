"""What the machine is, and what it was doing while we measured."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import psutil

# On Windows a virtual environment's python.exe only launches this one as a child process.
BASE_PYTHON: str = getattr(sys, "_base_executable", sys.executable)

# Share of the CPU that other programs may use before readings stop being trustworthy.
MAX_BACKGROUND = 0.05

_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x1
_ES_DISPLAY_REQUIRED = 0x2


@dataclass(frozen=True)
class CpuSnapshot:
    """CPU time used by the whole machine since boot, with the moment it was read."""

    wall_s: float
    busy_s: float


def cpu_snapshot() -> CpuSnapshot:
    times = psutil.cpu_times()
    busy = times.user + times.system
    for extra in ("nice", "irq", "softirq", "steal"):
        busy += getattr(times, extra, 0.0)
    return CpuSnapshot(time.perf_counter(), busy)


def background_share(before: CpuSnapshot, after: CpuSnapshot, own_cpu_s: float = 0.0) -> float:
    """Share of all logical CPUs used by everything except our own workload, from 0 to 1."""
    wall = after.wall_s - before.wall_s
    if wall <= 0:
        raise ValueError("snapshots must be taken at different times")
    capacity = wall * (os.cpu_count() or 1)
    return min(max((after.busy_s - before.busy_s - own_cpu_s) / capacity, 0.0), 1.0)


def background_over(seconds: float) -> float:
    """Wait, and return the share of the CPU that was busy meanwhile."""
    before = cpu_snapshot()
    time.sleep(seconds)
    return background_share(before, cpu_snapshot())


def on_mains_power() -> bool:
    """True when plugged in, or when the machine has no battery at all."""
    battery = psutil.sensors_battery()
    return battery is None or bool(battery.power_plugged)


class Sensors:
    """Temperature and clock speed. Either value is None when the machine hides it."""

    def __init__(self) -> None:
        if sys.platform == "win32":
            from joulegap.pdh import PerformanceCounters  # noqa: PLC0415

            self._counters = PerformanceCounters()

    def sample(self) -> tuple[float | None, float | None]:
        """Hottest zone in Celsius, and clock as a percentage of base since the last call."""
        if sys.platform == "win32":
            return self._counters.sample()
        zones = Path("/sys/class/thermal").glob("thermal_zone*/temp")
        readings = []
        for zone in zones:
            try:
                readings.append(int(zone.read_text()) / 1000)
            except (OSError, ValueError):
                continue
        return max(readings, default=None), None

    def close(self) -> None:
        if sys.platform == "win32":
            self._counters.close()


def physical_cores() -> list[list[int]]:
    """Logical CPU numbers grouped by physical core."""
    logical = os.cpu_count() or 1
    if sys.platform == "linux":
        groups = set()
        for path in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/topology/thread_siblings_list"):
            groups.add(tuple(_parse_cpu_list(path.read_text())))
        if groups:
            return [list(group) for group in sorted(groups)]
    physical = psutil.cpu_count(logical=False) or logical
    threads = max(logical // physical, 1)
    return [list(range(i, min(i + threads, logical))) for i in range(0, logical, threads)]


def _parse_cpu_list(text: str) -> list[int]:
    cpus: list[int] = []
    for part in text.strip().split(","):
        first, _, last = part.partition("-")
        cpus.extend(range(int(first), int(last or first) + 1))
    return cpus


def worker_cpus(workers: int, cores: list[list[int]] | None = None) -> list[int]:
    """Logical CPUs for `workers` pinned threads: one per physical core first, then siblings.

    Core 0 is used last because the operating system handles many interrupts there.
    """
    cores = cores if cores is not None else physical_cores()
    order = cores[1:] + cores[:1]
    depth = max(len(core) for core in order)
    slots = [core[level] for level in range(depth) for core in order if level < len(core)]
    if not 1 <= workers <= len(slots):
        raise ValueError(f"need between 1 and {len(slots)} workers, got {workers}")
    return slots[:workers]


@contextmanager
def keep_awake() -> Iterator[None]:
    """Stop Windows from sleeping or blanking the screen while the block runs."""
    if sys.platform != "win32":
        yield
        return
    import ctypes  # noqa: PLC0415

    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.SetThreadExecutionState.argtypes = (ctypes.c_uint32,)
    kernel32.SetThreadExecutionState(_ES_CONTINUOUS | _ES_SYSTEM_REQUIRED | _ES_DISPLAY_REQUIRED)
    try:
        yield
    finally:
        kernel32.SetThreadExecutionState(_ES_CONTINUOUS)


def git_commit() -> str | None:
    """Commit of the working tree, with a marker when tracked files have changed."""
    command = ["git", "describe", "--always", "--dirty", "--abbrev=12"]
    try:
        done = subprocess.run(command, capture_output=True, text=True, check=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip()


def machine_details() -> dict[str, object]:
    """Facts stored next to every result. Holds no user or host name."""
    return {
        "cpu": _cpu_name(),
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cpus": os.cpu_count(),
        "memory_gb": round(psutil.virtual_memory().total / 2**30, 1),
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "python": platform.python_version(),
    }


def _cpu_name() -> str:
    if sys.platform == "win32":
        import winreg  # noqa: PLC0415

        path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    return platform.processor() or "unknown"


__all__ = [
    "BASE_PYTHON",
    "MAX_BACKGROUND",
    "CpuSnapshot",
    "Sensors",
    "background_over",
    "background_share",
    "cpu_snapshot",
    "git_commit",
    "keep_awake",
    "machine_details",
    "on_mains_power",
    "physical_cores",
    "worker_cpus",
]
