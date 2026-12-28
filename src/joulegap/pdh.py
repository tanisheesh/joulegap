"""Temperature and clock speed from Windows performance counters, without admin rights."""

from __future__ import annotations

import ctypes.wintypes
import sys

_PDH_FMT_DOUBLE = 0x00000200
_PDH_MORE_DATA = 0x800007D2
_KELVIN = 273.15

TEMPERATURE_PATH = r"\Thermal Zone Information(*)\High Precision Temperature"
PERFORMANCE_PATH = r"\Processor Information(_Total)\% Processor Performance"


class _CounterValue(ctypes.Structure):
    _fields_ = (("status", ctypes.wintypes.DWORD), ("value", ctypes.c_double))


class _CounterItem(ctypes.Structure):
    _fields_ = (("name", ctypes.wintypes.LPWSTR), ("value", _CounterValue))


def tenths_kelvin_to_celsius(value: float) -> float | None:
    """Convert a thermal zone reading, treating zero (no sensor) as missing."""
    return value / 10 - _KELVIN if value > 0 else None


if sys.platform == "win32":

    class PerformanceCounters:
        """A PDH query. Rates cover the time between two `sample` calls."""

        def __init__(self) -> None:
            self._pdh = ctypes.WinDLL("pdh")
            self._query = ctypes.wintypes.HANDLE()
            self._pdh.PdhOpenQueryW(None, 0, ctypes.byref(self._query))
            self._temperature = self._add(TEMPERATURE_PATH)
            self._performance = self._add(PERFORMANCE_PATH)
            self._pdh.PdhCollectQueryData(self._query)

        def _add(self, path: str) -> ctypes.wintypes.HANDLE | None:
            counter = ctypes.wintypes.HANDLE()
            status = self._pdh.PdhAddEnglishCounterW(self._query, path, 0, ctypes.byref(counter))
            return counter if status == 0 else None

        def _values(self, counter: ctypes.wintypes.HANDLE | None) -> list[float]:
            if counter is None:
                return []
            size, count = ctypes.wintypes.DWORD(), ctypes.wintypes.DWORD()
            args = (counter, _PDH_FMT_DOUBLE, ctypes.byref(size), ctypes.byref(count))
            status = self._pdh.PdhGetFormattedCounterArrayW(*args, None) & 0xFFFFFFFF
            if status != _PDH_MORE_DATA:
                return []
            buffer = ctypes.create_string_buffer(size.value)
            if self._pdh.PdhGetFormattedCounterArrayW(*args, buffer) != 0:
                return []
            items = ctypes.cast(buffer, ctypes.POINTER(_CounterItem))
            found = (items[i].value for i in range(count.value))
            return [item.value for item in found if item.status == 0]

        def sample(self) -> tuple[float | None, float | None]:
            """Hottest thermal zone in Celsius, and clock speed as a percentage of base clock."""
            self._pdh.PdhCollectQueryData(self._query)
            zones = [tenths_kelvin_to_celsius(v) for v in self._values(self._temperature)]
            temperature = max((zone for zone in zones if zone is not None), default=None)
            performance = self._values(self._performance)
            return temperature, performance[0] if performance else None

        def close(self) -> None:
            self._pdh.PdhCloseQuery(self._query)
