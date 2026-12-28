"""Run a script while a second thread samples its stack and the package counter."""

from __future__ import annotations

import ctypes
import runpy
import sys
import threading
import time
import traceback
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from types import FrameType
from typing import TextIO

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
    """What Python does with the argument of sys.exit: anything but a number is a message."""
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    print(value, file=sys.stderr)
    return 1


def _print_failure(error: Exception) -> None:
    """Show the script's own traceback, without our frames and runpy's."""
    trace = error.__traceback__
    while trace and trace.tb_frame.f_code.co_filename.startswith((_OWN_FOLDER, "<frozen")):
        trace = trace.tb_next
    traceback.print_exception(type(error), error, trace)


def _usable(stream: TextIO, descriptor: int, encoding: str) -> TextIO:
    """The stream, or a new one on the same descriptor when the script closed it."""
    try:
        if not stream.closed:
            return stream
    except ValueError:  # The script detached the buffer.
        pass
    return open(descriptor, "w", encoding=encoding, closefd=False)


@contextmanager
def _own_output() -> Iterator[None]:
    """Put stdout and stderr back afterwards, whatever the script did with them."""
    out, err = sys.stdout, sys.stderr
    encodings = out.encoding, err.encoding
    try:
        yield
    finally:
        # First let go of the script's streams: dropping a wrapper closes what it wraps.
        sys.stdout, sys.stderr = out, err
        sys.stdout = _usable(out, 1, encodings[0])
        sys.stderr = _usable(err, 2, encodings[1])


def profile_script(
    script: Path, arguments: Sequence[str], meter: Meter, interval_s: float = DEFAULT_INTERVAL_S
) -> Profile:
    """Run the script as `python script.py arguments...` would, in this process.

    A script that fails prints its traceback and gets exit code 1. What it used is still reported.
    """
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
        with _own_output(), _prompt_switching():
            sampler.start()
            try:
                runpy.run_path(str(script), run_name="__main__")
            except SystemExit as stop:
                exit_code = _exit_code(stop.code)
            except Exception as error:
                _print_failure(error)
                exit_code = 1
    finally:
        sampler.stop()
        elapsed, after = time.perf_counter() - start, meter.read()
        sys.argv, sys.path[:] = saved_argv, saved_path
    if sampler.error is not None:
        raise sampler.error
    energy = energy_between(meter.channels, before, after)
    return Profile(elapsed, energy.package_j, sampler.samples, exit_code)
