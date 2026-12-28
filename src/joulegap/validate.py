"""Phase 0: does package power separate idle from load, and do repeats agree?"""

from __future__ import annotations

import json
import random
import statistics
import subprocess
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

import psutil

from joulegap.meter import Meter, energy_between
from joulegap.power_plan import PowerPlanError, active_plan, processor_settings
from joulegap.stats import coefficient_of_variation
from joulegap.system import (
    BASE_PYTHON,
    Sensors,
    background_share,
    cpu_snapshot,
    git_commit,
    machine_details,
    on_mains_power,
    physical_cores,
    worker_cpus,
)

TRACE_STEP_S = 0.25

# Exit criteria, fixed before the first quiet run.
MAX_IDLE_SHARE_OF_FULL = 0.6
MAX_REPEAT_VARIATION = 0.10

_BURN = "while True: pass"


@dataclass(frozen=True)
class Level:
    """One repeat at one number of busy workers."""

    workers: int
    repeat: int
    package_w: float
    cores_w: tuple[float, ...]
    trace_w: tuple[float, ...]
    background: float
    temperature_c: float | None
    clock_pct: float | None


def worker_levels(cores: Sequence[Sequence[int]]) -> tuple[int, ...]:
    """Idle, a few workers, one per physical core, and every logical CPU."""
    logical = sum(len(core) for core in cores)
    return tuple(sorted({n for n in (0, 1, 2, 4, len(cores), logical) if n <= logical}))


@contextmanager
def _burners(workers: int) -> Iterator[None]:
    """Keep `workers` pinned processes busy for the block."""
    processes = []
    try:
        for cpu in worker_cpus(workers) if workers else []:
            process = subprocess.Popen([BASE_PYTHON, "-I", "-c", _BURN])
            processes.append(process)
            psutil.Process(process.pid).cpu_affinity([cpu])
        yield
    finally:
        for process in processes:
            process.kill()
            process.wait()


def measure_level(
    meter: Meter, sensors: Sensors, workers: int, repeat: int, seconds: float
) -> Level:
    with _burners(workers):
        time.sleep(1.0)
        sensors.sample()
        cpu_before = cpu_snapshot()
        first = previous = meter.read()
        trace = []
        stop = time.perf_counter() + seconds
        while time.perf_counter() < stop:
            time.sleep(TRACE_STEP_S)
            reading = meter.read()
            trace.append(energy_between(meter.channels, previous, reading).package_w)
            previous = reading
        energy = energy_between(meter.channels, first, previous)
        cpu_after = cpu_snapshot()
        temperature, clock = sensors.sample()
    own = workers * (cpu_after.wall_s - cpu_before.wall_s)
    return Level(
        workers=workers,
        repeat=repeat,
        package_w=energy.package_w,
        cores_w=tuple(j / energy.duration_s for j in energy.cores_j),
        trace_w=tuple(round(watts, 3) for watts in trace),
        background=background_share(cpu_before, cpu_after, own),
        temperature_c=temperature,
        clock_pct=clock,
    )


def assess(levels: Sequence[Level]) -> dict[str, bool]:
    """Apply the exit criteria to a full set of repeats."""
    by_workers: dict[int, list[float]] = {}
    for level in levels:
        by_workers.setdefault(level.workers, []).append(level.package_w)
    idle = by_workers.pop(0, [])
    if not idle or not by_workers:
        raise ValueError("validation needs both idle and loaded repeats")
    full = by_workers[max(by_workers)]
    lowest_load = min(min(values) for values in by_workers.values())
    return {
        "idle never overlaps load": max(idle) < lowest_load,
        "idle well below full load": statistics.median(idle)
        <= MAX_IDLE_SHARE_OF_FULL * statistics.median(full),
        "repeats agree": all(
            coefficient_of_variation(values) <= MAX_REPEAT_VARIATION
            for values in (idle, *by_workers.values())
        ),
    }


def _plan() -> dict[str, object]:
    try:
        return {"id": active_plan(), **processor_settings()}
    except PowerPlanError as error:
        return {"unavailable": str(error)}


def _check_output(output: Path) -> None:
    """Fail before the measurement when its result could not be saved."""
    if output.is_dir():
        raise ValueError(f"{output} is a folder; give the name of a file")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.open("r+b").close()


def validate(
    meter: Meter, output: Path, *, repeats: int, seconds: float, cooldown_s: float, seed: int
) -> dict[str, bool]:
    """Measure every level in random order within each repeat, and save the outcome."""
    _check_output(output)
    sensors = Sensors()
    shuffler = random.Random(seed)
    counts = worker_levels(physical_cores())
    levels: list[Level] = []
    try:
        for repeat in range(repeats):
            for workers in shuffler.sample(counts, len(counts)):
                time.sleep(cooldown_s)
                level = measure_level(meter, sensors, workers, repeat, seconds)
                levels.append(level)
                print(
                    f"repeat {repeat + 1}/{repeats}  workers {workers:>2}  "
                    f"package {level.package_w:6.2f} W  cores {sum(level.cores_w):6.2f} W  "
                    f"background {level.background:.1%}",
                    flush=True,
                )
    finally:
        sensors.close()
    criteria = assess(levels)
    document = {
        "meter": meter.name,
        "machine": machine_details(),
        "power_plan": _plan(),
        "on_mains": on_mains_power(),
        "commit": git_commit(),
        "settings": {
            "repeats": repeats,
            "seconds": seconds,
            "cooldown_s": cooldown_s,
            "seed": seed,
        },
        "criteria": criteria,
        "levels": [asdict(level) for level in levels],
    }
    output.write_text(json.dumps(document, indent=1), encoding="utf-8")
    return criteria
