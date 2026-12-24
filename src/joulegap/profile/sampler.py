"""Run a script while a second thread samples its stack and the package counter."""

from __future__ import annotations

import ctypes
import runpy
import sys
import threading
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from types import FrameType

from joulegap.meter import Meter, energy_between
from joulegap.profile.attribution import Function, Sample

DEFAULT_INTERVAL_S = 0.005
_OWN_FOLDER = str(Path(__file__).resolve().parent)


def stack_of(frame: FrameType | None) -> tuple[Function, ...]:
    """The program's functions, innermost first, without our own frames or runpy's."""
    found: list[Function] = []
    while frame is not None:
        code = frame.f_code
        if code.co_filename.startswith(_OWN_FOLDER):
            break
        if not code.co_filename.startswith("<frozen"):
            found.append((code.co_qualname, code.co_filename, code.co_firstlineno))
        frame = frame.f_back
    return tuple(found)


@contextmanager
def _prompt_switching() -> Iterator[None]:
    """Let the sampler thread get in quickly while the script is busy.

    The sampler must wait for the interpreter lock several times per sample. With the default
    5 ms switch interval and Windows' 15.6 ms timer, one sample would take nearly 50 ms.
    """
    interval = sys.getswitchinterval()
    sys.setswitchinterval(0.0005)
    if sys.platform != "win32":
        try:
            yield
        finally:
            sys.setswitchinterval(interval)
        return
    winmm = ctypes.WinDLL("winmm")
    winmm.timeBeginPeriod(1)
    try:
        yield
    finally:
        winmm.timeEndPeriod(1)
        sys.setswitchinterval(interval)


class Sampler(threading.Thread):
    """Wakes every `interval_s` and records one sample of the watched thread."""

    def __init__(self, meter: Meter, thread_id: int, interval_s: float) -> None:
        super().__init__(name="joulegap-sampler", daemon=True)
        self._meter = meter
        self._thread_id = thread_id
        self._interval_s = interval_s
        self._stopped = threading.Event()
        self.samples: list[Sample] = []
        self.error: Exception | None = None

    def run(self) -> None:
        try:
            before = self._meter.read()
            while not self._stopped.wait(self._interval_s):
                stack = stack_of(sys._current_frames().get(self._thread_id))
                after = self._meter.read()
                energy = energy_between(self._meter.channels, before, after)
                before = after
                if stack:
                    self.samples.append(Sample(energy.duration_s, energy.package_j, stack))
        except Exception as error:
            # Kept for the main thread: an exception here must not vanish with the thread.
            self.error = error

    def stop(self) -> None:
        self._stopped.set()
        self.join()


@dataclass
class Profile:
    seconds: float
    joules: float
    samples: list[Sample] = field(default_factory=list)
    exit_code: int = 0


def _exit_code(value: object) -> int:
    if value is None:
        return 0
    return value if isinstance(value, int) else 1


def profile_script(
    script: Path, arguments: Sequence[str], meter: Meter, interval_s: float = DEFAULT_INTERVAL_S
) -> Profile:
    """Run the script as `python script.py arguments...` would, in this process."""
    if not script.is_file():
        raise ValueError(f"no such script: {script}")
    if interval_s <= 0:
        raise ValueError(f"interval must be positive, got {interval_s}")
    saved_argv, saved_path = sys.argv, sys.path[:]
    sampler = Sampler(meter, threading.get_ident(), interval_s)
    exit_code = 0
    sys.argv = [str(script), *arguments]
    sys.path.insert(0, str(script.resolve().parent))
    before, start = meter.read(), time.perf_counter()
    try:
        with _prompt_switching():
            sampler.start()
            runpy.run_path(str(script), run_name="__main__")
    except SystemExit as stop:
        exit_code = _exit_code(stop.code)
    finally:
        sampler.stop()
        elapsed, after = time.perf_counter() - start, meter.read()
        sys.argv, sys.path[:] = saved_argv, saved_path
    if sampler.error is not None:
        raise sampler.error
    energy = energy_between(meter.channels, before, after)
    return Profile(elapsed, energy.package_j, sampler.samples, exit_code)
