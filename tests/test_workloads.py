"""Every Python variant must do the same work as its baseline."""

from __future__ import annotations

import pytest

from joulegap.runner import RunError, measure_region, open_instruments
from joulegap.system import physical_cores
from joulegap.workloads.__main__ import SIZES, main, prepare
from joulegap.workloads.primes import Primes


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize(
    ("name", "variants", "units"),
    [
        ("poll", ("block", "spin"), 3),
        ("dot", ("loop", "numpy"), 2),
        ("matsum", ("column", "row"), 1),
        ("alloc", ("fresh", "reuse"), 1),
    ],
)
def test_variants_agree(name: str, variants: tuple[str, ...], units: int, size: str) -> None:
    answers = []
    for variant in variants:
        workload = prepare(name, variant, size, [0])
        workload.run(units)
        answers.append(workload.checksum())
    assert answers[0] != 0
    assert len(set(answers)) == 1


def test_prime_count_is_right_with_any_number_of_workers() -> None:
    cpus = physical_cores()[0][:1]
    alone, shared = Primes(10_000, cpus), Primes(10_000, cpus * 3)
    alone.run(1)
    shared.run(1)
    assert alone.checksum() == shared.checksum() == 1229
    assert alone.child_cpu_s == 0
    assert shared.child_cpu_s > 0


def test_unknown_names_are_errors() -> None:
    for name, variant, size in [
        ("dot", "loop", "huge"),
        ("dot", "simd", "small"),
        ("nothing", "loop", "small"),
        ("primes", "threads", "small"),
    ]:
        with pytest.raises(ValueError, match="unknown"):
            prepare(name, variant, size, [0])


def test_wrong_argument_count_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["dot"]) == 2
    assert "usage" in capsys.readouterr().err


def test_python_workload_speaks_the_handshake() -> None:
    import sys  # noqa: PLC0415

    instruments = open_instruments()
    cpu = str(physical_cores()[0][0])
    base = [sys.executable, "-m", "joulegap.workloads"]
    try:
        run = measure_region([*base, "dot", "numpy", "small", "2", cpu], instruments)
        assert run.checksum
        with pytest.raises(RunError, match="unknown"):
            measure_region([*base, "dot", "simd", "small", "2", cpu], instruments)
    finally:
        instruments.close()
