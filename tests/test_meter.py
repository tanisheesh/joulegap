from __future__ import annotations

import struct
import sys
from pathlib import Path

import pytest

from joulegap.meter import (
    Channel,
    FakeMeter,
    MeterError,
    Reading,
    energy_between,
    energy_over,
    open_meter,
    windows_emi,
)
from joulegap.meter.base import count_delta, package_index
from joulegap.meter.linux_powercap import LinuxPowercapMeter
from joulegap.meter.windows_emi import channel_kind, parse_measurement, parse_metadata_v2
from tests.conftest import ManualClock

PACKAGE = Channel("package", "package", 0.5, wrap=1000)
CORE = Channel("core0", "core", 0.5, wrap=1000)


def test_energy_is_counts_times_scale() -> None:
    energy = energy_between((PACKAGE, CORE), Reading(1.0, (100, 10)), Reading(3.0, (140, 20)))
    assert energy.package_j == 20
    assert energy.cores_j == (5,)
    assert energy.package_w == 10


def test_counter_wrap_is_followed_once() -> None:
    assert count_delta(990, 15, wrap=1000) == 25


def test_backwards_counter_without_a_range_is_an_error() -> None:
    with pytest.raises(MeterError, match="backwards"):
        count_delta(990, 15, wrap=None)


def test_count_outside_its_range_is_an_error() -> None:
    with pytest.raises(MeterError, match="outside"):
        count_delta(1500, 15, wrap=1000)


def test_missing_channel_is_an_error() -> None:
    with pytest.raises(MeterError, match="missing"):
        energy_between((PACKAGE, CORE), Reading(1.0, (100, 10)), Reading(2.0, (140,)))


def test_backwards_clock_is_an_error() -> None:
    with pytest.raises(MeterError, match="clock"):
        energy_between((PACKAGE,), Reading(2.0, (100,)), Reading(1.0, (140,)))


def test_power_needs_a_counter_update() -> None:
    energy = energy_between((PACKAGE,), Reading(1.0, (100,)), Reading(1.0, (100,)))
    with pytest.raises(MeterError, match="no counter update"):
        _ = energy.package_w


@pytest.mark.parametrize("channels", [(CORE,), (PACKAGE, PACKAGE)])
def test_exactly_one_package_is_required(channels: tuple[Channel, ...]) -> None:
    with pytest.raises(MeterError, match="exactly one package"):
        package_index(channels)


def test_fake_meter_integrates_power(clock: ManualClock) -> None:
    meter = FakeMeter(12.0, cores=2, uncore_w=2.0, clock=clock)
    before = meter.read()
    clock.advance(3)
    energy = energy_between(meter.channels, before, meter.read())
    assert energy.package_j == pytest.approx(36)
    assert energy.cores_j == pytest.approx((15, 15))


def test_fake_meter_survives_a_wrap(clock: ManualClock) -> None:
    meter = FakeMeter(1.0, cores=0, clock=clock, wrap=10_000_000_000)
    clock.advance(9)
    before = meter.read()
    clock.advance(4)
    after = meter.read()
    assert after.counts[0] < before.counts[0]
    assert energy_between(meter.channels, before, after).package_j == pytest.approx(4)


def test_open_meter_rejects_unknown_names() -> None:
    with pytest.raises(MeterError, match="unknown meter"):
        open_meter("wattmeter")


def emi_metadata(names: list[str], unit: int = 0) -> bytes:
    blob = "AMD".encode("utf-16-le").ljust(32, b"\0") + "RAPL".encode("utf-16-le").ljust(32, b"\0")
    blob += struct.pack("<HH", 1, len(names))
    for name in names:
        encoded = (name + "\0").encode("utf-16-le")
        blob += struct.pack("<iH", unit, len(encoded)) + encoded
    return blob


def test_emi_metadata_lists_channels() -> None:
    channels = parse_metadata_v2(emi_metadata(["RAPL_Package0_PKG", "RAPL_Package0_Core0_CORE"]))
    assert [channel.kind for channel in channels] == ["package", "core"]
    assert channels[0].joules_per_count == pytest.approx(3.6e-9)


@pytest.mark.parametrize("cut", [10, 70, 90])
def test_truncated_emi_metadata_is_an_error(cut: int) -> None:
    with pytest.raises(MeterError):
        parse_metadata_v2(emi_metadata(["RAPL_Package0_PKG"])[:cut])


def test_unknown_emi_unit_is_an_error() -> None:
    with pytest.raises(MeterError, match="unit"):
        parse_metadata_v2(emi_metadata(["RAPL_Package0_PKG"], unit=7))


def test_emi_measurement_pairs_energy_with_time() -> None:
    reading = parse_measurement(struct.pack("<4Q", 1000, 20_000_000, 5, 20_000_000), 2)
    assert reading == Reading(2.0, (1000, 5))


def test_short_emi_measurement_is_an_error() -> None:
    with pytest.raises(MeterError, match="measurement bytes"):
        parse_measurement(b"\0" * 16, 2)


@pytest.mark.parametrize("cores", [True, False])
def test_emi_refuses_two_packages(monkeypatch: pytest.MonkeyPatch, cores: bool) -> None:
    if sys.platform != "win32":
        pytest.skip("the Windows meter class exists only on Windows")
    closed: list[str] = []

    class Device:
        def __init__(self, path: str) -> None:
            self.path = path
            self.channels = (Channel(f"RAPL_Package{path}_PKG", "package", 1.0),)

        def close(self) -> None:
            closed.append(self.path)

    monkeypatch.setattr(windows_emi, "_device_paths", lambda: ["0", "1"])
    monkeypatch.setattr(windows_emi, "_EmiDevice", Device)
    with pytest.raises(MeterError, match="found 2"):
        windows_emi.WindowsEmiMeter(cores=cores)
    assert sorted(closed) == ["0", "1"]


def test_energy_over_adds_every_wrap() -> None:
    readings = [Reading(float(t), (count, 10 * t)) for t, count in enumerate([900, 400, 950, 100])]
    energy = energy_over((PACKAGE, CORE), readings)
    assert energy.package_j == 0.5 * (500 + 550 + 150)
    assert energy.cores_j == (15,)
    assert energy.duration_s == 3
    with pytest.raises(MeterError, match="two readings"):
        energy_over((PACKAGE, CORE), readings[:1])


def test_channel_names_are_classified() -> None:
    assert channel_kind("RAPL_Package0_PKG") == "package"
    assert channel_kind("RAPL_Package0_Core11_CORE") == "core"
    assert channel_kind("RAPL_Package0_DRAM") == "other"


def powercap_zone(root: Path, folder: str, name: str, energy: int) -> Path:
    zone = root / folder
    zone.mkdir()
    (zone / "name").write_text(f"{name}\n")
    (zone / "energy_uj").write_text(f"{energy}\n")
    (zone / "max_energy_range_uj").write_text("1000000\n")
    return zone


def test_powercap_reads_and_wraps(tmp_path: Path) -> None:
    package = powercap_zone(tmp_path, "zone-0", "package-0", 900_000)
    powercap_zone(tmp_path, "zone-0-0", "core", 10)
    meter = LinuxPowercapMeter(tmp_path, "zone-*")
    before = meter.read()
    (package / "energy_uj").write_text("100000\n")
    energy = energy_between(meter.channels, before, meter.read())
    assert energy.package_j == pytest.approx(0.2)
    assert energy.cores_j == (0,)


def test_powercap_without_zones_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(MeterError, match="no RAPL zones"):
        LinuxPowercapMeter(tmp_path, "zone-*")


def test_powercap_refuses_two_sockets(tmp_path: Path) -> None:
    powercap_zone(tmp_path, "zone-0", "package-0", 1)
    powercap_zone(tmp_path, "zone-1", "package-1", 1)
    with pytest.raises(MeterError, match="found 2"):
        LinuxPowercapMeter(tmp_path, "zone-*")
