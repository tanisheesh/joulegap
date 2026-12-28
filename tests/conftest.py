"""Shared fixtures. Nothing here needs an energy meter."""

from __future__ import annotations

import psutil
import pytest


class ManualClock:
    """A clock that moves only when told to."""

    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock() -> ManualClock:
    return ManualClock()


@pytest.fixture(autouse=True)
def fake_meter(monkeypatch: pytest.MonkeyPatch) -> None:
    """Commands under test must never pick up this machine's real meter by accident."""
    monkeypatch.setenv("JOULEGAP_METER", "fake")


@pytest.fixture(autouse=True)
def no_battery(monkeypatch: pytest.MonkeyPatch) -> None:
    """A study waits for the charger, so tests must not depend on this machine having one."""
    monkeypatch.setattr(psutil, "sensors_battery", lambda: None)
