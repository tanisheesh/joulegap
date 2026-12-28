"""Run a study from its plan, skipping what is already saved."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from joulegap.experiment.calibrate import calibrate_all
from joulegap.experiment.catalog import DEFAULT_STATE, REDUCED_STATE, Config, command, configs
from joulegap.experiment.schedule import IDLE, Planned, Segment, plan
from joulegap.experiment.store import RunStore, write_json
from joulegap.power_plan import PowerPlanError, active_plan, processor_limit, processor_settings
from joulegap.runner import Instruments, Measurement, RunError, measure_idle, measure_region
from joulegap.system import (
    background_share,
    cpu_snapshot,
    git_commit,
    keep_awake,
    machine_details,
    on_mains_power,
)

MAINS_POLL_S = 10.0


@dataclass(frozen=True)
class Settings:
    """Everything that shapes a study. Saved before the first run and never changed after."""

    blocks: int
    seed: int
    target_s: float = 2.0
    cooldown_s: float = 1.0
    settle_s: float = 5.0
    timeout_s: float = 60.0
    max_background: float = 0.05
    quiet_checks: int = 10
    attempts: int = 3
    reduced_limit_pct: int = 99
    include_reduced: bool = True

    def __post_init__(self) -> None:
        longest = self.timeout_s / 2
        if not 0 < self.target_s <= longest:
            raise ValueError(f"each run must last more than 0 and at most {longest:g} seconds")


@dataclass
class Study:
    """A results folder with its settings, unit counts and run log."""

    folder: Path
    settings: Settings
    units: dict[str, int] = field(default_factory=dict)

    @property
    def store(self) -> RunStore:
        return RunStore(self.folder / "runs.jsonl")


Measure = Callable[[Config, int], Measurement]
Background = Callable[[float], float]


def measurer(instruments: Instruments, settings: Settings) -> Measure:
    """Measure one configuration, or an idle machine for the idle placeholder."""

    def measure(config: Config, units: int) -> Measurement:
        if config == IDLE:
            return measure_idle(instruments, settings.target_s)
        return measure_region(command(config, units), instruments, settings.timeout_s)

    return measure


def states(settings: Settings) -> dict[str, list[Config]]:
    chosen = {DEFAULT_STATE: configs(DEFAULT_STATE)}
    if settings.include_reduced:
        chosen[REDUCED_STATE] = configs(REDUCED_STATE)
    return chosen


def _describe_plan() -> dict[str, Any]:
    try:
        return {"id": active_plan(), **processor_settings()}
    except PowerPlanError as error:
        return {"unavailable": str(error)}


def prepare(study: Study, measure: Measure, meter_name: str) -> None:
    """Calibrate and save the study's description, or check it matches an earlier start."""
    path = study.folder / "study.json"
    settings = asdict(study.settings)
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["settings"] != settings:
            raise ValueError(
                f"{path} was started with different settings; use a new study name or the same ones"
            )
        if saved["meter"] != meter_name:
            raise ValueError(
                f"{path} was measured with the '{saved['meter']}' meter, not '{meter_name}'; "
                "use a new study name"
            )
        study.units = saved["units"]
        return
    print("Calibrating unit counts", flush=True)
    study.units = calibrate_all(
        configs(DEFAULT_STATE),
        lambda config, units: measure(config, units).time_s,
        study.settings.target_s,
    )
    write_json(
        path,
        {
            "settings": settings,
            "units": study.units,
            "meter": meter_name,
            "machine": machine_details(),
            "power_plan": _describe_plan(),
            "commit": git_commit(),
        },
    )


def background_over(seconds: float) -> float:
    """Wait, and return the share of the CPU that was busy meanwhile."""
    before = cpu_snapshot()
    time.sleep(seconds)
    return background_share(before, cpu_snapshot())


def _wait_for_quiet(settings: Settings, background: Background) -> float:
    """Cool down until other programs are calm, or the checks run out. Returns the last share.

    This looks at the machine before the run. During a run the system also works because of the
    workload, for example to start its threads and processes, so the share seen then depends on
    the configuration and cannot be used to drop runs fairly.
    """
    share = background(settings.cooldown_s)
    for _ in range(settings.quiet_checks - 1):
        if share <= settings.max_background:
            break
        share = background(settings.cooldown_s)
    return share


def _wait_for_mains() -> None:
    warned = False
    while not on_mains_power():
        if not warned:
            print("On battery: paused until the charger is back", flush=True)
            warned = True
        time.sleep(MAINS_POLL_S)


def _attempt(
    study: Study, planned: Planned, measure: Measure, background: Background, attempt: int
) -> bool:
    """Make one run and save it. Returns True when the run is usable."""
    settings = study.settings
    units = study.units.get(planned.config.key, 1)
    record: dict[str, Any] = {
        "key": planned.key,
        "block": planned.block,
        "state": planned.state,
        **asdict(planned.config),
        "units": units,
        "attempt": attempt,
        "started_at": round(time.time(), 3),
    }
    _wait_for_mains()
    record["background_before"] = _wait_for_quiet(settings, background)
    try:
        measured = measure(planned.config, units)
    except RunError as error:
        study.store.append({**record, "status": "failed", "error": str(error)})
        return False
    quiet = record["background_before"] <= settings.max_background
    status = "ok" if quiet and measured.on_mains else "disturbed"
    study.store.append({**record, "status": status, **asdict(measured)})
    return status == "ok"


def finished_attempts(study: Study) -> tuple[set[str], dict[str, int]]:
    """Keys that need no more work, and the attempts already made for the others."""
    done, attempts = set(), dict[str, int]()
    for record in study.store.records():
        attempts[record["key"]] = attempts.get(record["key"], 0) + 1
        if record["status"] == "ok" or attempts[record["key"]] >= study.settings.attempts:
            done.add(record["key"])
    return done, attempts


def _power_state(segment: Segment, settings: Settings) -> AbstractContextManager[None]:
    if segment.state == REDUCED_STATE:
        return processor_limit(settings.reduced_limit_pct)
    return nullcontext()


def execute(study: Study, measure: Measure, background: Background = background_over) -> None:
    """Make every planned run that is not saved yet. Disturbed runs repeat at segment end."""
    settings = study.settings
    segments = plan(dict(states(settings)), settings.blocks, settings.seed)
    done, attempts = finished_attempts(study)
    total = sum(len(segment.runs) for segment in segments)
    with keep_awake():
        for segment in segments:
            queue = [run for run in segment.runs if run.key not in done]
            if not queue:
                continue
            with _power_state(segment, settings):
                time.sleep(settings.settle_s)
                while queue:
                    again = []
                    for run in queue:
                        attempt = attempts.get(run.key, 0) + 1
                        attempts[run.key] = attempt
                        usable = _attempt(study, run, measure, background, attempt)
                        if usable or attempt >= settings.attempts:
                            done.add(run.key)
                        else:
                            again.append(run)
                    queue = again
            progress = f"block {segment.block}/{settings.blocks} {segment.state}"
            print(f"{progress}: {len(done)}/{total} runs", flush=True)
