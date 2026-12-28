"""Results on disk: one JSON line per run, written as soon as the run ends."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

Record = dict[str, Any]

# Windows locks bytes and keeps other programs from reading them, so this one is past any log.
_LOCKED_BYTE = 1 << 30


class RunStore:
    """An append-only run log. Lines that are not a run, such as one cut short, are dropped."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, record: Mapping[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._end_partial_line()
        with self.path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(record) + "\n")
            file.flush()
            os.fsync(file.fileno())

    def _end_partial_line(self) -> None:
        if not self.path.exists() or self.path.stat().st_size == 0:
            return
        with self.path.open("rb+") as file:
            file.seek(-1, os.SEEK_END)
            if file.read(1) != b"\n":
                file.write(b"\n")

    @contextmanager
    def only_writer(self) -> Iterator[None]:
        """Refuse a second study on the same log. The system frees the lock after a crash."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("ab") as file:
            try:
                if sys.platform == "win32":
                    os.lseek(file.fileno(), _LOCKED_BYTE, os.SEEK_SET)
                    msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                raise ValueError(f"{self.path.parent} is in use by another experiment") from error
            yield

    def records(self) -> Iterator[Record]:
        if not self.path.exists():
            return
        with self.path.open(encoding="utf-8") as file:
            for line in file:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(record, dict) and "key" in record:
                    yield record


def read_json(path: Path, *required: str) -> Record:
    """Read a JSON object that has the required keys. Errors name the file."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{path} is damaged: {error}") from error
    missing = [key for key in required if not isinstance(document, dict) or key not in document]
    if missing:
        raise ValueError(f"{path} is damaged: it has no '{missing[0]}'")
    return dict(document)


def write_json(path: Path, document: Mapping[str, Any]) -> None:
    """Replace a JSON file in one step, so an interruption cannot leave half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8", newline="\n")
    temporary.replace(path)
