"""RAPL through the Linux powercap tree in /sys/class/powercap."""

from __future__ import annotations

import time
from pathlib import Path

from joulegap.meter.base import Channel, ChannelKind, MeterError, Reading

POWERCAP_ROOT = Path("/sys/class/powercap")
MICROJOULE_J = 1e-6


def _zone_kind(name: str) -> ChannelKind:
    if name.startswith("package"):
        return "package"
    return "core" if name == "core" else "other"


class LinuxPowercapMeter:
    """Reads one socket: its package zone and any sub-zones (core, uncore, dram).

    Machines with several sockets are refused, because a single package figure would then
    silently leave out part of the energy.
    """

    name = "linux-powercap"

    def __init__(self, root: Path = POWERCAP_ROOT, pattern: str = "intel-rapl:*") -> None:
        zones = sorted(p for p in root.glob(pattern) if (p / "energy_uj").exists())
        if not zones:
            raise MeterError(f"no RAPL zones under {root} (virtual machines and WSL2 have none)")
        self._files: list[Path] = []
        channels = []
        for zone in zones:
            name = (zone / "name").read_text().strip()
            wrap = int((zone / "max_energy_range_uj").read_text())
            channels.append(Channel(name, _zone_kind(name), MICROJOULE_J, wrap))
            self._files.append(zone / "energy_uj")
        packages = sum(channel.kind == "package" for channel in channels)
        if packages != 1:
            raise MeterError(f"expected one CPU package, found {packages}")
        self._channels = tuple(channels)
        self.read()

    @property
    def channels(self) -> tuple[Channel, ...]:
        return self._channels

    def read(self) -> Reading:
        try:
            counts = tuple(int(file.read_text()) for file in self._files)
        except PermissionError as error:
            raise MeterError(
                f"{error.filename} is readable by root only; "
                "ask an administrator to grant read access to energy_uj"
            ) from error
        return Reading(time.perf_counter(), counts)

    def close(self) -> None:
        """Nothing to release: files are opened per read."""
