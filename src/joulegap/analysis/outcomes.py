"""Compare every pair in the design and give each one a verdict."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

import polars as pl

from joulegap.analysis.load import idle_power
from joulegap.experiment.catalog import DEFAULT_STATE, SIZES, Pair, configs, pairs
from joulegap.stats import Ratio, Verdict, holm, judge, ratio

ALPHA = 0.05


@dataclass(frozen=True)
class Outcome:
    """One comparison. Ratios are variant over baseline, per unit of work."""

    state: str
    pair: Pair
    size: str
    blocks: int
    time: Ratio
    energy: Ratio
    power: Ratio
    idle_adjusted_energy: float | None
    busy_cpus: tuple[float, float]
    clock_pct: tuple[float, float]
    verdict: Verdict

    @property
    def speedup(self) -> float:
        return 1 / self.time.value

    @property
    def energy_follows_time(self) -> bool:
        """The null hypothesis, supported: power is equal within the margin."""
        return self.power.p_equivalent < ALPHA

    @property
    def label(self) -> str:
        return f"{self.pair.workload} {self.pair.baseline}→{self.pair.variant} {self.size}"


def _mean(frame: pl.DataFrame, column: str) -> float:
    value = frame[column].mean()
    return float(value) if isinstance(value, float) else float("nan")


def _compare_one(
    runs: pl.DataFrame,
    pair: Pair,
    size: str,
    *,
    state: str,
    margin: float,
    seed: int,
    idle_w: float,
) -> Outcome | None:
    """Pair runs by block. Gives None when fewer than three blocks have both runs."""
    here = runs.filter(
        (pl.col("state") == state)
        & (pl.col("workload") == pair.workload)
        & (pl.col("size") == size)
    )
    base = here.filter(pl.col("variant") == pair.baseline)
    other = here.filter(pl.col("variant") == pair.variant)
    both = base.join(other, on="block", suffix="_v").sort("block")
    if len(both) < 3:
        return None

    def measure(column: str) -> Ratio:
        return ratio(both[column].to_list(), both[f"{column}_v"].to_list(), margin, seed)

    def active(suffix: str) -> float:
        energy = both[f"energy_per_unit_j{suffix}"] - idle_w * both[f"time_per_unit_s{suffix}"]
        value = energy.mean()
        return float(value) if isinstance(value, float) else float("nan")

    base_active, other_active = active(""), active("_v")
    return Outcome(
        state=state,
        pair=pair,
        size=size,
        blocks=len(both),
        time=measure("time_per_unit_s"),
        energy=measure("energy_per_unit_j"),
        power=measure("power_w"),
        idle_adjusted_energy=other_active / base_active if base_active > 0 else None,
        busy_cpus=(_mean(both, "busy_cpus"), _mean(both, "busy_cpus_v")),
        clock_pct=(_mean(both, "clock_pct"), _mean(both, "clock_pct_v")),
        verdict=Verdict.INCONCLUSIVE,
    )


def _correct(outcomes: Sequence[Outcome]) -> list[Outcome]:
    """Holm-correct each kind of test across all comparisons of one power state, then judge."""
    adjusted: dict[str, list[Ratio]] = {}
    for name in ("time", "energy", "power"):
        ratios: list[Ratio] = [getattr(outcome, name) for outcome in outcomes]
        different = holm([r.p_different for r in ratios])
        equivalent = holm([r.p_equivalent for r in ratios])
        adjusted[name] = [
            replace(r, p_different=d, p_equivalent=e)
            for r, d, e in zip(ratios, different, equivalent, strict=True)
        ]
    return [
        replace(
            outcome,
            time=adjusted["time"][i],
            energy=adjusted["energy"][i],
            power=adjusted["power"][i],
            verdict=judge(adjusted["time"][i], adjusted["energy"][i], ALPHA),
        )
        for i, outcome in enumerate(outcomes)
    ]


def compare_all(runs: pl.DataFrame, state: str, margin: float, seed: int) -> list[Outcome]:
    """Every pair at every size, with corrected p-values and verdicts."""
    idle_w = idle_power(runs, state)
    available = {config.workload for config in configs(state)}
    found = [
        _compare_one(runs, pair, size, state=state, margin=margin, seed=seed, idle_w=idle_w)
        for pair in pairs()
        if pair.workload in available
        for size in SIZES
    ]
    return _correct([outcome for outcome in found if outcome is not None])


def to_frame(outcomes: Sequence[Outcome]) -> pl.DataFrame:
    """A flat table for saving. P-values are Holm-corrected."""
    rows = []
    for o in outcomes:
        row: dict[str, object] = {
            "state": o.state,
            "pattern": o.pair.pattern,
            "workload": o.pair.workload,
            "baseline": o.pair.baseline,
            "variant": o.pair.variant,
            "size": o.size,
            "blocks": o.blocks,
            "speedup": o.speedup,
        }
        for name, value in (("time", o.time), ("energy", o.energy), ("power", o.power)):
            row |= {
                f"{name}_ratio": value.value,
                f"{name}_low": value.low,
                f"{name}_high": value.high,
                f"{name}_p_different": value.p_different,
                f"{name}_p_equivalent": value.p_equivalent,
            }
        row |= {
            "idle_adjusted_energy_ratio": o.idle_adjusted_energy,
            "busy_cpus_baseline": o.busy_cpus[0],
            "busy_cpus_variant": o.busy_cpus[1],
            "clock_pct_baseline": o.clock_pct[0],
            "clock_pct_variant": o.clock_pct[1],
            "energy_follows_time": o.energy_follows_time,
            "verdict": str(o.verdict),
        }
        rows.append(row)
    return pl.DataFrame(rows)


def in_state(outcomes: Sequence[Outcome], state: str = DEFAULT_STATE) -> list[Outcome]:
    return [outcome for outcome in outcomes if outcome.state == state]
