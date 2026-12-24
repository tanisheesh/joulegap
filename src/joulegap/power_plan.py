"""Run part of the study at a reduced processor limit, and always put the user's plan back.

The user's own plan is never edited. We switch to a temporary copy with a lower limit, then
switch back and delete the copy. A small state file written before the switch lets
`joulegap restore-power` recover after a crash or a power cut.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

PLAN_NAME = "joulegap temporary"
_GUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.IGNORECASE)

Powercfg = Callable[..., str]


class PowerPlanError(RuntimeError):
    """A power plan could not be read, changed or restored."""


def run_powercfg(*arguments: str) -> str:
    if sys.platform != "win32":
        raise PowerPlanError("power plans can only be changed on Windows")
    done = subprocess.run(["powercfg", *arguments], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        detail = (done.stderr or done.stdout).strip()
        raise PowerPlanError(f"powercfg {arguments[0]} failed: {detail}")
    return done.stdout


def state_file() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "state")
    return Path(base) / "joulegap" / "power-plan.json"


def _guid_in(text: str) -> str:
    match = _GUID.search(text)
    if match is None:
        raise PowerPlanError(f"no power plan id in: {text.strip()!r}")
    return match.group(0).lower()


def active_plan(powercfg: Powercfg = run_powercfg) -> str:
    return _guid_in(powercfg("/getactivescheme"))


def processor_settings(powercfg: Powercfg = run_powercfg) -> dict[str, int]:
    """Processor limits of the active plan on mains power, stored with every result."""
    wanted = {
        "893dee8e-2bef-41e0-89c6-b55d0929964c": "min_state_pct",
        "bc5038f7-23e0-4960-96da-33abaf5935ec": "max_state_pct",
        "36687f9e-e3a5-4dbf-b1dc-15eb381c6863": "energy_preference",
        "be337238-0d82-4146-a960-4f3749d470c7": "boost_mode",
    }
    found: dict[str, int] = {}
    current = None
    for line in powercfg("/qh", "SCHEME_CURRENT", "SUB_PROCESSOR").splitlines():
        if "Power Setting GUID" in line:
            current = wanted.get(_guid_in(line))
        elif "Current AC Power Setting Index" in line and current:
            found[current] = int(line.rpartition(":")[2], 16)
    return found


def restore(powercfg: Powercfg = run_powercfg, state: Path | None = None) -> str | None:
    """Return to the saved plan. Gives its id, or None when nothing was left to restore."""
    path = state or state_file()
    if not path.exists():
        return None
    saved = json.loads(path.read_text(encoding="utf-8"))
    powercfg("/setactive", saved["original"])
    if saved.get("temporary") and saved["temporary"] in powercfg("/list").lower():
        powercfg("/delete", saved["temporary"])
    path.unlink()
    return str(saved["original"])


@contextmanager
def processor_limit(
    max_state_pct: int, powercfg: Powercfg = run_powercfg, state: Path | None = None
) -> Iterator[None]:
    """Cap the processor state for the block. 99 turns boost off on most machines."""
    if not 5 <= max_state_pct <= 100:
        raise ValueError(f"processor limit must be 5 to 100 percent, got {max_state_pct}")
    path = state or state_file()
    if path.exists():
        raise PowerPlanError("an earlier plan was not restored; run 'joulegap restore-power'")
    original = active_plan(powercfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"original": original}), encoding="utf-8")
    try:
        temporary = _guid_in(powercfg("/duplicatescheme", original))
        path.write_text(
            json.dumps({"original": original, "temporary": temporary}), encoding="utf-8"
        )
        powercfg("/changename", temporary, PLAN_NAME)
        value = str(max_state_pct)
        for setting in ("PROCTHROTTLEMIN", "PROCTHROTTLEMAX"):
            powercfg("/setacvalueindex", temporary, "SUB_PROCESSOR", setting, value)
        powercfg("/setactive", temporary)
        yield
    finally:
        restore(powercfg, path)
