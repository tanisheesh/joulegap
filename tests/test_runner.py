"""The runner against real child processes and a fake meter."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from joulegap.meter import FakeMeter
from joulegap.runner import (
    Instruments,
    RunError,
    measure_command,
    measure_idle,
    measure_region,
    open_instruments,
)

WORKER = "import os,sys,time\nprint('READY', os.getpid(), flush=True)\n"


@pytest.fixture
def instruments() -> Iterator[Instruments]:
    opened = open_instruments()
    yield opened
    opened.close()


def script(body: str) -> list[str]:
    return [sys.executable, "-c", body]


def test_region_leaves_out_startup(instruments: Instruments) -> None:
    body = (
        "import time; time.sleep(0.5)\n"
        + WORKER
        + "sys.stdin.readline(); time.sleep(0.2); print('DONE', 200000000, 0, flush=True)\n"
        "sys.stdin.readline(); print('SUM', 42, flush=True)"
    )
    run = measure_region(script(body), instruments)
    assert run.time_s == 0.2
    assert run.checksum == 42
    assert run.power_w == pytest.approx(10)
    assert 1.9 < run.energy_j < 4


def test_child_cpu_time_is_added(instruments: Instruments) -> None:
    body = (
        WORKER + "sys.stdin.readline(); time.sleep(0.1)\n"
        "print('DONE', 100000000, 3000000000, flush=True)\n"
        "sys.stdin.readline(); print('SUM', 1, flush=True)"
    )
    assert measure_region(script(body), instruments).cpu_s >= 3


def test_hanging_region_times_out(instruments: Instruments) -> None:
    body = WORKER + "time.sleep(60)"
    with pytest.raises(RunError, match="timed out"):
        measure_region(script(body), instruments, timeout_s=1.5)


def test_crash_reports_the_workload_message(instruments: Instruments) -> None:
    with pytest.raises(RunError, match="no such input"):
        measure_region(script("import sys; sys.exit('no such input')"), instruments)


def test_broken_handshake_is_an_error(instruments: Instruments) -> None:
    with pytest.raises(RunError):
        measure_region(script("print('HELLO', flush=True); input()"), instruments)


def test_idle_is_measured_for_the_time_asked(instruments: Instruments) -> None:
    run = measure_idle(instruments, 0.2)
    assert run.time_s == pytest.approx(0.2, abs=0.1)
    assert run.cpu_s == 0
    assert run.checksum is None


def test_command_reports_its_exit_code() -> None:
    run = measure_command(script("raise SystemExit(3)"), FakeMeter(), timeout_s=30)
    assert run.exit_code == 3
    assert run.energy.package_j > 0


def test_command_energy_survives_several_counter_wraps() -> None:
    meter = FakeMeter(10.0, cores=2, wrap=5_000_000_000)  # wraps every 0.5 s
    run = measure_command(script("import time; time.sleep(1.2)"), meter, timeout_s=30)
    assert run.energy.package_j == pytest.approx(10 * run.energy.duration_s, rel=1e-3)
    assert run.energy.package_j > 12
    assert run.energy.cores_j == pytest.approx([run.energy.package_j * 0.3] * 2, rel=1e-3)


def test_command_starts_from_a_relative_path_with_slashes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "tools"
    folder.mkdir()
    if sys.platform == "win32":
        program, source = "tools/seven.cmd", "@exit /b 7\n"
    else:
        program, source = "tools/seven", "#!/bin/sh\nexit 7\n"
    (tmp_path / program).write_text(source)
    (tmp_path / program).chmod(0o755)
    monkeypatch.chdir(tmp_path)
    assert measure_command([program], FakeMeter(), timeout_s=30).exit_code == 7


def test_command_timeout_and_missing_program() -> None:
    with pytest.raises(RunError, match="timed out"):
        measure_command(script("import time; time.sleep(60)"), FakeMeter(), timeout_s=0.5)
    with pytest.raises(RunError, match="cannot start"):
        measure_command(["no-such-program-here"], FakeMeter(), timeout_s=1)
