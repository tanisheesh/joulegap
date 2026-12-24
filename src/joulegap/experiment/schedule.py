"""The order of runs. It depends only on the seed, so an interrupted study can resume."""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass

from joulegap.experiment.catalog import DEFAULT_STATE, Config

IDLE = Config("idle", "idle", "none")


@dataclass(frozen=True)
class Planned:
    """One run to make. Block 0 is the warm-up and never enters the analysis."""

    block: int
    state: str
    config: Config

    @property
    def key(self) -> str:
        return f"{self.block}|{self.state}|{self.config.key}"


@dataclass(frozen=True)
class Segment:
    """Runs of one block that share a power state."""

    block: int
    state: str
    runs: tuple[Planned, ...]


def plan(by_state: dict[str, Sequence[Config]], blocks: int, seed: int) -> list[Segment]:
    """Every configuration once per block, shuffled, with an idle sample in each segment."""
    if blocks < 1:
        raise ValueError(f"need at least one block, got {blocks}")
    if DEFAULT_STATE not in by_state:
        raise ValueError("the default power state must be part of the plan")
    shuffler = random.Random(seed)
    segments = []
    for block in range(blocks + 1):
        states = list(by_state)
        shuffler.shuffle(states)
        for state in states:
            chosen = [*by_state[state], IDLE]
            shuffler.shuffle(chosen)
            runs = tuple(Planned(block, state, config) for config in chosen)
            segments.append(Segment(block, state, runs))
    return segments
