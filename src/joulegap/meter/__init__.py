"""Energy meters behind one interface."""

from __future__ import annotations

import os
import sys

from joulegap.meter.base import (
    Channel,
    Energy,
    Meter,
    MeterError,
    Reading,
    energy_between,
    energy_over,
    package_index,
)
from joulegap.meter.fake import FakeMeter

__all__ = [
    "Channel",
    "Energy",
    "FakeMeter",
    "Meter",
    "MeterError",
    "Reading",
    "energy_between",
    "energy_over",
    "open_meter",
    "package_index",
]

METER_VARIABLE = "JOULEGAP_METER"


def open_meter(choice: str | None = None, *, cores: bool = True) -> Meter:
    """Open the machine's meter, or the fake one when asked for by name or environment.

    Pass `cores=False` when only the package matters and the read must be quick.
    """
    choice = choice or os.environ.get(METER_VARIABLE) or "auto"
    if choice == "fake":
        return FakeMeter()
    if choice != "auto":
        raise MeterError(f"unknown meter '{choice}'; use 'auto' or 'fake'")
    if sys.platform == "win32":
        from joulegap.meter.windows_emi import WindowsEmiMeter  # noqa: PLC0415

        return WindowsEmiMeter(cores=cores)
    if sys.platform == "linux":
        from joulegap.meter.linux_powercap import LinuxPowercapMeter  # noqa: PLC0415

        return LinuxPowercapMeter()
    raise MeterError(f"no energy meter backend for {sys.platform}")
