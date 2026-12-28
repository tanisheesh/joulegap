from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from joulegap.meter import FakeMeter, Reading
from joulegap.profile.attribution import Function, Sample, attribute, split_by_reliability
from joulegap.profile.render import render
from joulegap.profile.sampler import Profile, profile_script

MAIN: Function = ("main", "app.py", 1)
WORK: Function = ("work", "app.py", 5)
TINY: Function = ("tiny", "app.py", 9)

SCRIPT = """
import sys, time

def busy(seconds):
    stop = time.perf_counter() + seconds
    while time.perf_counter() < stop:
        sum(range(50))

def main():
    busy(float(sys.argv[1]))
    sys.exit(int(sys.argv[2]))

main()
"""


def test_energy_goes_to_the_innermost_function_and_its_callers() -> None:
    shares = attribute([Sample(1, 10, (WORK, MAIN)), Sample(1, 4, (MAIN,))])
    by_function = {share.function: share for share in shares}
    assert (by_function[MAIN].total_j, by_function[MAIN].self_j) == (14, 4)
    assert (by_function[WORK].total_j, by_function[WORK].self_j) == (10, 10)
    assert shares[0].function == MAIN


def test_recursion_is_counted_once_per_sample() -> None:
    (share,) = attribute([Sample(1, 10, (WORK, WORK, WORK))])
    assert share.total_j == 10


def test_short_functions_are_refused() -> None:
    shares = attribute([Sample(0.2, 2, (WORK,)), Sample(0.05, 1, (TINY,))])
    reported, refused = split_by_reliability(shares)
    assert [share.function for share in reported] == [WORK]
    assert [share.function for share in refused] == [TINY]
    with pytest.raises(ValueError, match="positive"):
        split_by_reliability(shares, 0)


def test_render_names_refused_functions_without_numbers() -> None:
    text = render(Profile(0.25, 3, [Sample(0.2, 2, (WORK,)), Sample(0.05, 1, (TINY,))]))
    assert "Not reported, under 100 ms of samples: tiny" in text
    assert "No function ran long enough" in render(Profile(0.05, 1, [Sample(0.05, 1, (TINY,))]))


@pytest.fixture
def script(tmp_path: Path) -> Path:
    path = tmp_path / "app.py"
    path.write_text(SCRIPT)
    return path


def test_profile_finds_the_busy_function(script: Path) -> None:
    profile = profile_script(script, ["0.5", "3"], FakeMeter(20.0))
    assert profile.exit_code == 3
    assert profile.joules == pytest.approx(20 * profile.seconds, rel=0.1)
    totals = {share.function[0]: share for share in attribute(profile.samples)}
    assert totals["busy"].total_s > 0.3
    assert not any("sampler.py" in share.function[1] for share in totals.values())


def test_profile_rejects_bad_input(script: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no such script"):
        profile_script(tmp_path / "absent.py", [], FakeMeter())
    with pytest.raises(ValueError, match="interval"):
        profile_script(script, [], FakeMeter(), interval_s=0)


def test_meter_failure_while_sampling_is_reported(script: Path) -> None:
    class Failing(FakeMeter):
        reads = 0

        def read(self) -> Reading:
            self.reads += 1
            if self.reads == 5:
                raise OSError("meter unplugged")
            return super().read()

    with pytest.raises(OSError, match="unplugged"):
        profile_script(script, ["0.3", "0"], Failing())


def run(tmp_path: Path, body: str) -> subprocess.CompletedProcess[str]:
    """Profile a script in a process of its own, because it may ruin the output streams."""
    path = tmp_path / "script.py"
    path.write_text(body)
    command = [sys.executable, "-m", "joulegap.cli", "profile", str(path)]
    environment = {**os.environ, "JOULEGAP_METER": "fake"}
    return subprocess.run(command, capture_output=True, text=True, env=environment, check=False)


@pytest.mark.parametrize(
    "body",
    [
        "sys.stdout = io.StringIO()",
        "sys.stdout.close()",
        "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')",
        "sys.stdout.detach()",
        "sys.stderr.close(); sys.exit(0)",
    ],
)
def test_report_survives_what_a_script_does_to_its_output(tmp_path: Path, body: str) -> None:
    done = run(tmp_path, f"import io, sys\n{body}\n")
    assert done.returncode == 0, done.stderr
    assert "for the whole CPU package" in done.stdout


def test_a_message_given_to_sys_exit_is_shown(tmp_path: Path) -> None:
    done = run(tmp_path, "import sys\nsys.exit('no input file')\n")
    assert done.returncode == 1
    assert done.stderr.strip() == "no input file"


@pytest.mark.parametrize("error", ["ValueError", "OSError", "RuntimeError"])
def test_a_failing_script_shows_only_its_own_traceback(tmp_path: Path, error: str) -> None:
    done = run(tmp_path, f"def f():\n    raise {error}('boom')\nf()\n")
    assert done.returncode == 1
    assert done.stderr.startswith("Traceback")
    assert done.stderr.strip().endswith(f"{error}: boom")
    assert "script.py" in done.stderr
    assert "sampler.py" not in done.stderr
    assert "runpy" not in done.stderr
    assert "for the whole CPU package" in done.stdout
