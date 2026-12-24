"""Choose how many units each configuration runs, so every region lasts about as long."""

from __future__ import annotations

from collections.abc import Callable

from joulegap.experiment.catalog import Config

TRUSTED_S = 0.2
MAX_UNITS = 10_000_000


def calibrate(time_units: Callable[[int], float], target_s: float) -> int:
    """Units needed to run for about `target_s`, given a function that times n units."""
    if target_s <= 0:
        raise ValueError(f"target must be positive, got {target_s}")
    units = 1
    elapsed = time_units(units)
    while elapsed < min(TRUSTED_S, target_s) and units < MAX_UNITS:
        growth = min(max(1.5 * TRUSTED_S / max(elapsed, 1e-7), 2.0), 100.0)
        units = min(int(units * growth), MAX_UNITS)
        elapsed = time_units(units)
    return max(round(units * target_s / elapsed), 1)


def calibrate_all(
    configs: list[Config], time_config: Callable[[Config, int], float], target_s: float
) -> dict[str, int]:
    """Calibrate every configuration, printing each choice."""
    chosen = {}
    for config in configs:
        units = calibrate(lambda n, config=config: time_config(config, n), target_s)  # type: ignore[misc]
        chosen[config.key] = units
        print(f"{config.key}: {units} units", flush=True)
    return chosen
