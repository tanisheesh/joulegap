"""Compare two commands by time, power and energy."""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from joulegap.meter import Meter
from joulegap.runner import CommandRun, RunError, measure_command
from joulegap.stats import Ratio, Verdict, judge, ratio
from joulegap.system import MAX_BACKGROUND, background_over

MIN_RELIABLE_S = 0.1
# Looked at before the first run, also when there is no pause between runs.
FIRST_LOOK_S = 1.0


@dataclass(frozen=True)
class Comparison:
    """Every ratio is B divided by A."""

    pairs: int
    time: Ratio
    power: Ratio
    energy: Ratio
    verdict: Verdict
    median_time_s: tuple[float, float]
    median_energy_j: tuple[float, float]
    median_power_w: tuple[float, float]
    background: float

    @property
    def speedup(self) -> float:
        return 1 / self.time.value


def _median(values: Sequence[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def summarise(
    runs_a: Sequence[CommandRun],
    runs_b: Sequence[CommandRun],
    margin: float,
    seed: int,
    background: float = 0.0,
) -> Comparison:
    """Compare two equally long lists of runs made in the same blocks.

    `background` is the share of the CPU that other programs used between the runs.
    """

    def both(value: Callable[[CommandRun], float]) -> tuple[list[float], list[float]]:
        return [value(run) for run in runs_a], [value(run) for run in runs_b]

    times = both(lambda run: run.time_s)
    energies = both(lambda run: run.energy.package_j)
    powers = both(lambda run: run.energy.package_w)
    time_ratio = ratio(*times, margin, seed)
    energy_ratio = ratio(*energies, margin, seed)
    return Comparison(
        pairs=len(runs_a),
        time=time_ratio,
        power=ratio(*powers, margin, seed),
        energy=energy_ratio,
        verdict=judge(time_ratio, energy_ratio),
        median_time_s=(_median(times[0]), _median(times[1])),
        median_energy_j=(_median(energies[0]), _median(energies[1])),
        median_power_w=(_median(powers[0]), _median(powers[1])),
        background=background,
    )


def compare(
    command_a: Sequence[str],
    command_b: Sequence[str],
    meter: Meter,
    *,
    runs: int,
    margin: float,
    seed: int,
    cooldown_s: float,
    timeout_s: float,
) -> Comparison:
    """Run both commands in random order within each block, after one discarded warm-up each."""
    commands = {"A": command_a, "B": command_b}
    results: dict[str, list[CommandRun]] = {"A": [], "B": []}
    shuffler = random.Random(seed)
    # The pauses are the only time when none of the CPU use is ours.
    busy_s, watched_s = background_over(FIRST_LOOK_S) * FIRST_LOOK_S, FIRST_LOOK_S
    for block in range(runs + 1):
        order = ["A", "B"]
        shuffler.shuffle(order)
        for label in order:
            if cooldown_s > 0:
                busy_s += background_over(cooldown_s) * cooldown_s
                watched_s += cooldown_s
            run = measure_command(commands[label], meter, timeout_s)
            if run.exit_code != 0:
                raise RunError(f"command {label} exited with code {run.exit_code}")
            if run.time_s < MIN_RELIABLE_S:
                raise RunError(
                    f"command {label} finished in {run.time_s * 1000:.0f} ms, which is too short "
                    f"to measure; make it run for at least {MIN_RELIABLE_S * 1000:.0f} ms"
                )
            if block > 0:
                results[label].append(run)
    return summarise(results["A"], results["B"], margin, seed, busy_s / watched_s)


_SENTENCES = {
    Verdict.AGREES: "Time and energy agree: {direction}.",
    Verdict.DIVERGES: "Time and energy diverge: {direction}.",
    Verdict.EQUIVALENT: "B is {speed}, but its energy is the same as A's within ±{margin:.0%}.",
    Verdict.NO_SPEEDUP: "B takes as long as A within ±{margin:.0%}, so there is no speedup "
    "to judge. Its energy ratio is {energy:.3f}.",
    Verdict.INCONCLUSIVE: "Inconclusive: the runs vary too much to tell. Use more runs or a "
    "quieter machine.",
}


def verdict_sentence(result: Comparison, margin: float) -> str:
    """The verdict in plain words."""
    speedup = result.speedup
    speed = f"{speedup:.2f}x faster" if speedup >= 1 else f"{1 / speedup:.2f}x slower"
    change = result.energy.value - 1
    direction = f"B is {speed} and uses {abs(change):.1%} {'more' if change > 0 else 'less'} energy"
    return _SENTENCES[result.verdict].format(
        direction=direction, speed=speed, margin=margin, energy=result.energy.value
    )


def render(result: Comparison, margin: float) -> str:
    rows = [f"{'':<10}{'A':>12}{'B':>12}{'B / A':>10}   95% interval"]
    for label, unit, medians, summary in (
        ("time", "s", result.median_time_s, result.time),
        ("power", "W", result.median_power_w, result.power),
        ("energy", "J", result.median_energy_j, result.energy),
    ):
        a, b = (f"{value:.3f} {unit}" for value in medians)
        interval = f"{summary.low:.3f} to {summary.high:.3f}"
        rows.append(f"{label:<10}{a:>12}{b:>12}{summary.value:>10.3f}   {interval}")
    rows.append("")
    rows.append(
        f"Speedup {result.speedup:.3f}, power ratio {result.power.value:.3f}, "
        f"{result.pairs} pairs of runs. Energy is for the whole CPU package."
    )
    if result.background > MAX_BACKGROUND:
        rows.append(
            f"WARNING: other programs used {result.background:.0%} of the CPU between the runs "
            f"(limit {MAX_BACKGROUND:.0%}). Their power is included and can reverse the verdict. "
            "Close them and run this again."
        )
    rows.append(verdict_sentence(result, margin))
    return "\n".join(rows)
