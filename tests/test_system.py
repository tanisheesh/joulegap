from __future__ import annotations

import pytest

from joulegap.pdh import tenths_kelvin_to_celsius
from joulegap.system import (
    CpuSnapshot,
    _parse_cpu_list,
    background_share,
    machine_details,
    physical_cores,
    worker_cpus,
)

SIX_CORES = [[0, 1], [2, 3], [4, 5], [6, 7], [8, 9], [10, 11]]


def test_background_share_leaves_out_our_own_work(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("os.cpu_count", lambda: 4)
    before, after = CpuSnapshot(0, 100), CpuSnapshot(2, 103)
    assert background_share(before, after) == pytest.approx(3 / 8)
    assert background_share(before, after, own_cpu_s=2) == pytest.approx(1 / 8)
    assert background_share(before, after, own_cpu_s=5) == 0


def test_background_share_needs_time_to_pass() -> None:
    with pytest.raises(ValueError, match="different times"):
        background_share(CpuSnapshot(1, 1), CpuSnapshot(1, 1))


def test_workers_fill_physical_cores_before_siblings() -> None:
    assert worker_cpus(1, SIX_CORES) == [2]
    assert worker_cpus(6, SIX_CORES) == [2, 4, 6, 8, 10, 0]
    assert worker_cpus(12, SIX_CORES) == [2, 4, 6, 8, 10, 0, 3, 5, 7, 9, 11, 1]


@pytest.mark.parametrize("workers", [0, 13])
def test_impossible_worker_counts_are_errors(workers: int) -> None:
    with pytest.raises(ValueError, match="between 1 and 12"):
        worker_cpus(workers, SIX_CORES)


def test_every_logical_cpu_appears_once() -> None:
    cpus = [cpu for core in physical_cores() for cpu in core]
    assert len(cpus) == len(set(cpus)) > 0


def test_cpu_lists_with_ranges() -> None:
    assert _parse_cpu_list("0,6\n") == [0, 6]
    assert _parse_cpu_list("0-2,5") == [0, 1, 2, 5]


def test_missing_temperature_sensor_is_none() -> None:
    assert tenths_kelvin_to_celsius(0) is None
    assert tenths_kelvin_to_celsius(3031.5) == pytest.approx(30)


def test_machine_details_hold_no_personal_names() -> None:
    assert set(machine_details()) == {
        "cpu",
        "physical_cores",
        "logical_cpus",
        "memory_gb",
        "os",
        "python",
    }
