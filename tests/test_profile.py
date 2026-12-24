from __future__ import annotations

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
