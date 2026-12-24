"""The study design: workloads, configurations and the pairs that get compared."""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from joulegap.system import worker_cpus

SIZES = ("small", "medium", "large")
WORKER_COUNTS = (1, 2, 4, 6, 12)

DEFAULT_STATE = "default"
REDUCED_STATE = "reduced"

KERNELS_VARIABLE = "JOULEGAP_KERNELS"


@dataclass(frozen=True)
class Variant:
    """One way of doing a workload: a kernel option and a number of pinned workers."""

    label: str
    option: str
    workers: int = 1


@dataclass(frozen=True)
class Workload:
    """A kernel with its variants. The first variant is the baseline."""

    name: str
    language: str
    kernel: str
    variants: tuple[Variant, ...]


@dataclass(frozen=True)
class Config:
    """One cell of the design, before power state and repeats."""

    workload: str
    variant: str
    size: str

    @property
    def key(self) -> str:
        return f"{self.workload}/{self.variant}/{self.size}"


@dataclass(frozen=True)
class Pair:
    """A question the study asks: what changes when `baseline` becomes `variant`?"""

    pattern: str
    workload: str
    baseline: str
    variant: str


_PARALLEL = tuple(Variant(f"w{n}", "workers", n) for n in WORKER_COUNTS)


def _options(*names: str) -> tuple[Variant, ...]:
    return tuple(Variant(name, name) for name in names)


WORKLOADS = (
    Workload("mandel", "rust", "mandel", _PARALLEL),
    Workload("triad", "rust", "triad", _PARALLEL),
    Workload("lock", "rust", "lock", _PARALLEL),
    Workload("primes_py", "python", "primes", _PARALLEL),
    Workload("poll", "rust", "poll", _options("block", "spin")),
    Workload("poll_py", "python", "poll", _options("block", "spin")),
    Workload("dot", "rust", "dot", _options("scalar", "sse2", "avx2")),
    Workload("dot_py", "python", "dot", _options("loop", "numpy")),
    Workload("matsum", "rust", "matsum", _options("column", "row")),
    Workload("transpose", "rust", "transpose", _options("naive", "blocked")),
    Workload("matsum_py", "python", "matsum", _options("column", "row")),
    Workload("alloc", "rust", "alloc", _options("fresh", "reuse")),
    Workload("alloc_py", "python", "alloc", _options("fresh", "reuse")),
)

BY_NAME = {workload.name: workload for workload in WORKLOADS}

# Repeated at the reduced processor limit for RQ2: one compute-bound, one memory-bound and one
# waiting workload.
REDUCED_WORKLOADS = ("mandel", "triad", "poll")

_PATTERNS = {
    "waiting": ("poll", "poll_py"),
    "vectorisation": ("dot", "dot_py"),
    "access order": ("matsum", "transpose", "matsum_py"),
    "allocation": ("alloc", "alloc_py"),
}


def pairs() -> list[Pair]:
    """Every comparison in the map. SMT reuses the 6 and 12 worker runs of parallelism."""
    found = []
    for name in ("mandel", "triad", "lock", "primes_py"):
        for variant in BY_NAME[name].variants[1:]:
            found.append(Pair("parallelism", name, "w1", variant.label))
        found.append(Pair("smt", name, "w6", "w12"))
    for pattern, names in _PATTERNS.items():
        for name in names:
            first, *others = BY_NAME[name].variants
            found.extend(Pair(pattern, name, first.label, other.label) for other in others)
    return found


def configs(state: str = DEFAULT_STATE) -> list[Config]:
    if state not in (DEFAULT_STATE, REDUCED_STATE):
        raise ValueError(f"unknown power state '{state}'")
    names = BY_NAME if state == DEFAULT_STATE else REDUCED_WORKLOADS
    return [
        Config(name, variant.label, size)
        for name in names
        for variant in BY_NAME[name].variants
        for size in SIZES
    ]


def variant_of(config: Config) -> Variant:
    for variant in BY_NAME[config.workload].variants:
        if variant.label == config.variant:
            return variant
    raise ValueError(f"workload '{config.workload}' has no variant '{config.variant}'")


def kernels_binary() -> Path:
    """The compiled Rust kernels, from the environment or from this repository's build."""
    override = os.environ.get(KERNELS_VARIABLE)
    suffix = ".exe" if sys.platform == "win32" else ""
    root = Path(__file__).resolve().parents[3]
    default = root / "rust" / "target" / "release" / f"joulegap-kernels{suffix}"
    path = Path(override) if override else default
    if not path.exists():
        raise ValueError(
            f"Rust kernels not found at {path}; "
            "run: cargo build --release --manifest-path rust/Cargo.toml"
        )
    return path


def command(config: Config, units: int) -> Sequence[str]:
    """The command line that runs `units` units of one configuration."""
    workload = BY_NAME[config.workload]
    variant = variant_of(config)
    if workload.language == "rust":
        program = [str(kernels_binary())]
    else:
        program = [sys.executable, "-m", "joulegap.workloads"]
    cpus = ",".join(map(str, worker_cpus(variant.workers)))
    return [*program, workload.kernel, variant.option, config.size, str(units), cpus]
