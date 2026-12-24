"""Is this machine fit to measure right now?"""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass

from joulegap.meter import Meter, MeterError, Reading, energy_between
from joulegap.runner import RunError, measure_command
from joulegap.stats import coefficient_of_variation
from joulegap.system import BASE_PYTHON, background_share, cpu_snapshot, on_mains_power

MAX_BACKGROUND = 0.05
MAX_VARIATION = 0.05
MIN_UPDATES_PER_S = 50.0
REFERENCE_RUNS = 5

# Fixed arithmetic taking roughly a second: enough counter updates for a steady reading.
REFERENCE_CODE = "x = 0\nfor i in range(12_000_000): x = (x * 31 + i) & 0xFFFFFFFF"


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


def check_updates(meter: Meter, seconds: float = 1.0) -> Check:
    """Count how often the package counter changes."""
    stop = time.perf_counter() + seconds
    last: Reading = meter.read()
    first, updates = last, 0
    while time.perf_counter() < stop:
        reading = meter.read()
        if reading.counts[0] != last.counts[0]:
            updates += 1
        last = reading
    rate = updates / seconds
    if rate < MIN_UPDATES_PER_S:
        detail = f"only {rate:.0f} counter updates per second, need {MIN_UPDATES_PER_S:.0f}"
        return Check("meter updates", False, detail)
    watts = energy_between(meter.channels, first, last).package_w
    return Check("meter updates", True, f"{rate:.0f} updates per second, package at {watts:.1f} W")


def check_mains() -> Check:
    plugged = on_mains_power()
    return Check("mains power", plugged, "plugged in" if plugged else "running on battery")


def check_background(seconds: float = 5.0) -> Check:
    before = cpu_snapshot()
    time.sleep(seconds)
    share = background_share(before, cpu_snapshot())
    detail = f"{share:.1%} of the CPU is busy (limit {MAX_BACKGROUND:.0%})"
    return Check("background CPU", share <= MAX_BACKGROUND, detail)


def check_stability(meter: Meter, runs: int = REFERENCE_RUNS) -> Check:
    """Repeat a fixed job after one discarded warm-up and compare the energy readings."""
    energies = []
    try:
        for _ in range(runs + 1):
            run = measure_command([BASE_PYTHON, "-I", "-c", REFERENCE_CODE], meter, 60.0)
            if run.exit_code != 0:
                return Check("stable readings", False, "the reference job failed")
            energies.append(run.energy.package_j)
    except RunError as error:
        return Check("stable readings", False, str(error))
    variation = coefficient_of_variation(energies[1:])
    detail = f"energy of a fixed job varies by {variation:.1%} (limit {MAX_VARIATION:.0%})"
    return Check("stable readings", variation <= MAX_VARIATION, detail)


def examine(meter: Meter) -> list[Check]:
    names = ", ".join(channel.name for channel in meter.channels)
    checks = [Check("meter found", True, f"{meter.name}: {names}")]
    try:
        checks.append(check_updates(meter))
        checks.append(check_mains())
        checks.append(check_background())
        checks.append(check_stability(meter))
    except (MeterError, subprocess.SubprocessError) as error:
        checks.append(Check("meter readable", False, str(error)))
    return checks
