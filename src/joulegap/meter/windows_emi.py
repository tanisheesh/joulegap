"""RAPL through the Windows Energy Meter Interface (emi.h), using only ctypes.

A normal user process can open the device; no driver is installed and no admin right is needed.
"""

from __future__ import annotations

import ctypes.wintypes
import re
import struct
import sys

from joulegap.meter.base import Channel, ChannelKind, MeterError, Reading, package_index

PICOWATT_HOUR_J = 3.6e-9
TIME_UNIT_S = 1e-7

_IOCTL_GET_VERSION = 0x224000
_IOCTL_GET_METADATA_SIZE = 0x224004
_IOCTL_GET_METADATA = 0x224008
_IOCTL_GET_MEASUREMENT = 0x22400C

_GENERIC_READ = 0x80000000
_FILE_SHARE_READ_WRITE = 0x3
_OPEN_EXISTING = 3
_INVALID_HANDLE = ctypes.c_void_p(-1).value

_CHANNEL_NAME = re.compile(r"RAPL_Package\d+_(PKG|Core\d+_CORE)", re.IGNORECASE)


class _Guid(ctypes.Structure):
    _fields_ = (
        ("data1", ctypes.c_uint32),
        ("data2", ctypes.c_uint16),
        ("data3", ctypes.c_uint16),
        ("data4", ctypes.c_uint8 * 8),
    )


_EMI_INTERFACE = _Guid(
    0x45BD8344, 0x7ED6, 0x49CF, (ctypes.c_uint8 * 8)(0xA4, 0x40, 0xC2, 0x76, 0xC9, 0x33, 0xB0, 0x53)
)


def channel_kind(name: str) -> ChannelKind:
    """Classify an EMI channel by the name Windows gives it."""
    match = _CHANNEL_NAME.fullmatch(name)
    if match is None:
        return "other"
    return "package" if match.group(1).upper() == "PKG" else "core"


def parse_metadata_v2(blob: bytes) -> tuple[Channel, ...]:
    """Parse EMI_METADATA_V2: two 16-character names, revision, channel count, then channels."""
    header = 32 + 32 + 2 + 2
    if len(blob) < header:
        raise MeterError(f"energy meter metadata is too short ({len(blob)} bytes)")
    (count,) = struct.unpack_from("<H", blob, 66)
    channels = []
    offset = header
    for _ in range(count):
        if offset + 6 > len(blob):
            raise MeterError("energy meter metadata ends before its last channel")
        unit, name_size = struct.unpack_from("<iH", blob, offset)
        name_bytes = blob[offset + 6 : offset + 6 + name_size]
        if len(name_bytes) != name_size:
            raise MeterError("energy meter metadata ends inside a channel name")
        if unit != 0:
            raise MeterError(f"unknown energy unit {unit}; only picowatt-hours are supported")
        name = name_bytes.decode("utf-16-le").rstrip("\0")
        channels.append(Channel(name, channel_kind(name), PICOWATT_HOUR_J))
        offset += 6 + name_size
    return tuple(channels)


def _device_order(channels: tuple[Channel, ...]) -> tuple[int, int]:
    """Sort key: the device with the package channel first, then by core number."""
    has_package = any(channel.kind == "package" for channel in channels)
    numbers = [int(n) for c in channels for n in re.findall(r"_Core(\d+)_", c.name)]
    return (0 if has_package else 1, min(numbers, default=sys.maxsize))


def parse_measurement(blob: bytes, channel_count: int) -> Reading:
    """Parse one (energy, time) pair of unsigned 64-bit values per channel."""
    if len(blob) != 16 * channel_count:
        raise MeterError(f"expected {16 * channel_count} measurement bytes, got {len(blob)}")
    values = struct.unpack(f"<{2 * channel_count}Q", blob)
    return Reading(max(values[1::2]) * TIME_UNIT_S, tuple(values[0::2]))


if sys.platform == "win32":

    def _device_paths() -> list[str]:
        cfgmgr = ctypes.WinDLL("cfgmgr32")
        size = ctypes.wintypes.ULONG()
        guid = ctypes.byref(_EMI_INTERFACE)
        if cfgmgr.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), guid, None, 0) != 0:
            return []
        buffer = ctypes.create_unicode_buffer(size.value)
        if cfgmgr.CM_Get_Device_Interface_ListW(guid, None, buffer, size, 0) != 0:
            return []
        return [path for path in ctypes.wstring_at(buffer, size.value).split("\0") if path]

    class _EmiDevice:
        """One open EMI device. This CPU has one per core; the first also carries the package."""

        def __init__(self, path: str) -> None:
            self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            self._kernel32.CreateFileW.restype = ctypes.c_void_p
            self._kernel32.DeviceIoControl.argtypes = (
                ctypes.c_void_p,
                ctypes.wintypes.DWORD,
                ctypes.c_void_p,
                ctypes.wintypes.DWORD,
                ctypes.c_void_p,
                ctypes.wintypes.DWORD,
                ctypes.POINTER(ctypes.wintypes.DWORD),
                ctypes.c_void_p,
            )
            self._kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
            handle = self._kernel32.CreateFileW(
                path, _GENERIC_READ, _FILE_SHARE_READ_WRITE, None, _OPEN_EXISTING, 0, None
            )
            if handle is None or handle == _INVALID_HANDLE:
                raise MeterError(f"cannot open energy meter (error {ctypes.get_last_error()})")
            self._handle: int | None = handle
            try:
                self.channels = self._describe()
            except MeterError:
                self.close()
                raise

        def _describe(self) -> tuple[Channel, ...]:
            (version,) = struct.unpack("<H", self._ioctl(_IOCTL_GET_VERSION, 2))
            if version != 2:
                raise MeterError(f"energy meter interface version {version} is not supported")
            (size,) = struct.unpack("<I", self._ioctl(_IOCTL_GET_METADATA_SIZE, 4))
            return parse_metadata_v2(self._ioctl(_IOCTL_GET_METADATA, size))

        def _ioctl(self, code: int, size: int) -> bytes:
            buffer = ctypes.create_string_buffer(size)
            returned = ctypes.wintypes.DWORD()
            ok = self._kernel32.DeviceIoControl(
                self._handle, code, None, 0, buffer, size, ctypes.byref(returned), None
            )
            if not ok:
                raise MeterError(f"energy meter request failed (error {ctypes.get_last_error()})")
            return buffer.raw[: returned.value]

        def read(self) -> Reading:
            count = len(self.channels)
            return parse_measurement(self._ioctl(_IOCTL_GET_MEASUREMENT, 16 * count), count)

        def close(self) -> None:
            if self._handle is not None:
                self._kernel32.CloseHandle(self._handle)
                self._handle = None

    class WindowsEmiMeter:
        """Joins every RAPL device into one meter: the package first, then cores in order.

        Refreshing a stale device takes about 1.4 ms on the Ryzen 5 5625U and each core is a
        separate device, so `cores=False` keeps only the package for tightly timed windows.
        """

        name = "windows-emi"

        def __init__(self, *, cores: bool = True) -> None:
            self._devices: list[_EmiDevice] = []
            problems = []
            for path in _device_paths():
                try:
                    self._devices.append(_EmiDevice(path))
                except MeterError as error:
                    problems.append(str(error))
            self._devices.sort(key=lambda device: _device_order(device.channels))
            self._channels = tuple(c for device in self._devices for c in device.channels)
            try:
                package_index(self._channels)
            except MeterError as error:
                self.close()
                detail = "; ".join([str(error), *problems])
                raise MeterError(f"no usable Windows energy meter: {detail}") from error
            if not cores:
                for device in self._devices[1:]:
                    device.close()
                del self._devices[1:]
                self._channels = self._devices[0].channels

        @property
        def channels(self) -> tuple[Channel, ...]:
            return self._channels

        def read(self) -> Reading:
            """Read every device. The package device sorts first, and its clock is used."""
            readings = [device.read() for device in self._devices]
            counts = tuple(count for reading in readings for count in reading.counts)
            return Reading(readings[0].time_s, counts)

        def close(self) -> None:
            for device in self._devices:
                device.close()
