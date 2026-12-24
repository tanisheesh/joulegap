from __future__ import annotations

from pathlib import Path

import pytest

from joulegap.power_plan import PowerPlanError, processor_limit, processor_settings, restore

MINE = "381b4222-f694-41f0-9685-ff5bb260df2e"
COPY = "11111111-2222-3333-4444-555555555555"


class FakePowercfg:
    """Keeps plans in memory and can fail on a chosen command."""

    def __init__(self, fail_on: str = "") -> None:
        self.active = MINE
        self.plans = {MINE}
        self.limits: dict[str, str] = {}
        self.fail_on = fail_on

    def __call__(self, *arguments: str) -> str:
        action = arguments[0]
        if action == self.fail_on:
            raise PowerPlanError(f"{action} refused")
        if action == "/getactivescheme":
            return f"Power Scheme GUID: {self.active}  (Mine)"
        if action == "/duplicatescheme":
            self.plans.add(COPY)
            return f"Power Scheme GUID: {COPY}  (Mine)"
        if action == "/setactive":
            assert arguments[1] in self.plans
            self.active = arguments[1]
        if action == "/delete":
            assert self.active != arguments[1]
            self.plans.remove(arguments[1])
        if action == "/setacvalueindex":
            assert arguments[1] == COPY, "the user's own plan must never be edited"
            self.limits[arguments[3]] = arguments[4]
        if action == "/list":
            return "\n".join(self.plans)
        return ""


def test_limit_applies_inside_the_block_only(tmp_path: Path) -> None:
    powercfg, state = FakePowercfg(), tmp_path / "plan.json"
    with processor_limit(99, powercfg, state):
        assert powercfg.active == COPY
        assert powercfg.limits == {"PROCTHROTTLEMIN": "99", "PROCTHROTTLEMAX": "99"}
        assert state.exists()
    assert powercfg.active == MINE
    assert powercfg.plans == {MINE}
    assert not state.exists()


def test_plan_comes_back_after_an_error(tmp_path: Path) -> None:
    powercfg, state = FakePowercfg(), tmp_path / "plan.json"
    with pytest.raises(KeyboardInterrupt), processor_limit(99, powercfg, state):
        raise KeyboardInterrupt
    assert powercfg.active == MINE
    assert powercfg.plans == {MINE}


@pytest.mark.parametrize("step", ["/duplicatescheme", "/setacvalueindex"])
def test_a_failed_switch_leaves_nothing_behind(tmp_path: Path, step: str) -> None:
    powercfg, state = FakePowercfg(fail_on=step), tmp_path / "plan.json"
    with pytest.raises(PowerPlanError), processor_limit(99, powercfg, state):
        pytest.fail("the block must not run")
    assert powercfg.active == MINE
    assert powercfg.plans == {MINE}
    assert not state.exists()


def test_restore_recovers_from_a_crash(tmp_path: Path) -> None:
    powercfg, state = FakePowercfg(), tmp_path / "plan.json"
    crashed = processor_limit(99, powercfg, state)
    crashed.__enter__()
    with pytest.raises(PowerPlanError, match="restore-power"), processor_limit(99, powercfg, state):
        pytest.fail("a second switch must be refused")
    assert restore(powercfg, state) == MINE
    assert powercfg.active == MINE
    assert restore(powercfg, state) is None


@pytest.mark.parametrize("limit", [0, 101])
def test_silly_limits_are_refused(tmp_path: Path, limit: int) -> None:
    with (
        pytest.raises(ValueError, match="percent"),
        processor_limit(limit, FakePowercfg(), tmp_path / "plan.json"),
    ):
        pytest.fail("the block must not run")


def test_processor_settings_are_read_from_powercfg_output() -> None:
    text = """
    Power Setting GUID: 893dee8e-2bef-41e0-89c6-b55d0929964c  (Minimum processor state)
      Current AC Power Setting Index: 0x00000064
      Current DC Power Setting Index: 0x00000005
    Power Setting GUID: 00000000-2bef-41e0-89c6-b55d0929964c  (Something else)
      Current AC Power Setting Index: 0x00000001
    Power Setting GUID: be337238-0d82-4146-a960-4f3749d470c7  (Boost)
      Current AC Power Setting Index: 0x00000002
    """
    assert processor_settings(lambda *_: text) == {"min_state_pct": 100, "boost_mode": 2}
