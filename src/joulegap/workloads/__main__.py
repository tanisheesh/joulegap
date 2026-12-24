"""Handshake: print READY and our process id, wait for GO, run, print DONE, then the checksum."""

from __future__ import annotations

import os
import sys
import time
from typing import Protocol

import psutil

SIZES = ("small", "medium", "large")


class Workload(Protocol):
    def run(self, units: int) -> None: ...

    def checksum(self) -> int: ...


def prepare(name: str, variant: str, size: str, cpus: list[int]) -> Workload:
    """Build a workload, including its input. NumPy loads only for those that need it."""
    if size not in SIZES:
        raise ValueError(f"unknown size '{size}'")
    scale = SIZES.index(size)
    if name == "primes" and variant == "workers":
        from joulegap.workloads.primes import Primes  # noqa: PLC0415

        return Primes((100_000, 300_000, 900_000)[scale], cpus)

    from joulegap.workloads import single  # noqa: PLC0415

    match name, variant:
        case "poll", "block" | "spin":
            return single.Poll((1e-4, 1e-3, 5e-3)[scale], spin=variant == "spin")
        case "dot", "loop" | "numpy":
            return single.Dot((1 << 10, 1 << 14, 1 << 18)[scale], vectorised=variant == "numpy")
        case "matsum", "column" | "row":
            return single.MatSum((256, 1024, 2048)[scale], by_rows=variant == "row")
        case "alloc", "fresh" | "reuse":
            return single.Alloc((1 << 7, 1 << 12, 1 << 20)[scale], reuse=variant == "reuse")
    raise ValueError(f"unknown workload '{name}' or variant '{variant}'")


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        print("usage: <workload> <variant> <size> <units> <cpu,cpu,...>", file=sys.stderr)
        return 2
    name, variant, size, units, cpu_list = argv
    cpus = [int(cpu) for cpu in cpu_list.split(",")]
    psutil.Process().cpu_affinity(cpus[:1])
    try:
        workload = prepare(name, variant, size, cpus)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    print("READY", os.getpid(), flush=True)
    if sys.stdin.readline().strip() != "GO":
        print("the runner closed the connection before GO", file=sys.stderr)
        return 2
    start = time.perf_counter_ns()
    workload.run(int(units))
    elapsed = time.perf_counter_ns() - start
    child_cpu_ns = round(getattr(workload, "child_cpu_s", 0.0) * 1e9)
    print("DONE", elapsed, child_cpu_ns, flush=True)
    sys.stdin.readline()
    print("SUM", workload.checksum(), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
