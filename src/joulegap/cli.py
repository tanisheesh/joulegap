"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from joulegap import __version__
from joulegap.meter import MeterError, open_meter
from joulegap.options import FEWEST_PAIRS, LONGEST_S, number, whole
from joulegap.power_plan import PowerPlanError
from joulegap.runner import RunError


def split_commands(words: Sequence[str]) -> tuple[list[str], list[str]]:
    """Split `-- A ... -- B ...` into two commands."""
    parts: list[list[str]] = []
    for word in words:
        if word == "--":
            parts.append([])
        elif parts:
            parts[-1].append(word)
        else:
            raise ValueError(f"unexpected argument '{word}' before the first --")
    if len(parts) != 2 or not all(parts):
        raise ValueError("give two commands: joulegap compare -- <command A> -- <command B>")
    return parts[0], parts[1]


def _doctor(_arguments: argparse.Namespace) -> int:
    from joulegap.doctor import examine  # noqa: PLC0415

    meter = open_meter()
    try:
        checks = examine(meter)
    finally:
        meter.close()
    for check in checks:
        print(f"{'ok  ' if check.passed else 'FAIL'}  {check.name}: {check.detail}")
    if all(check.passed for check in checks):
        print("\nThis machine is fit to measure right now.")
        return 0
    print("\nNot fit to measure. Fix the failed checks and run this again.")
    return 1


def _compare(arguments: argparse.Namespace) -> int:
    from joulegap.compare import compare, render  # noqa: PLC0415

    meter = open_meter()
    try:
        result = compare(
            arguments.command_a,
            arguments.command_b,
            meter,
            runs=arguments.runs,
            margin=arguments.margin,
            seed=arguments.seed,
            cooldown_s=arguments.cooldown,
            timeout_s=arguments.timeout,
        )
    finally:
        meter.close()
    if meter.name == "fake":
        print("FAKE METER: these are not measurements.\n")
    print(render(result, arguments.margin))
    return 0


def _profile(arguments: argparse.Namespace) -> int:
    from joulegap.profile.render import render  # noqa: PLC0415
    from joulegap.profile.sampler import profile_script  # noqa: PLC0415

    meter = open_meter(cores=False)
    try:
        profile = profile_script(
            arguments.script, arguments.arguments, meter, arguments.interval / 1000
        )
    finally:
        meter.close()
    if meter.name == "fake":
        print("FAKE METER: these are not measurements.\n")
    print(render(profile, arguments.min_time / 1000))
    return profile.exit_code


def _experiment(arguments: argparse.Namespace) -> int:
    from joulegap.experiment.execute import Settings, Study, execute, measurer, prepare  # noqa: PLC0415
    from joulegap.runner import open_instruments  # noqa: PLC0415

    settings = Settings(
        blocks=arguments.runs,
        target_s=arguments.seconds,
        seed=arguments.seed,
        max_background=arguments.max_background,
        include_reduced=not arguments.skip_reduced,
    )
    study = Study(arguments.results / arguments.study, settings)
    instruments = open_instruments()
    try:
        measure = measurer(instruments, settings)
        with study.store.only_writer():
            prepare(study, measure, instruments.package.name)
            execute(study, measure)
    finally:
        instruments.close()
    print(f"Done. Next: joulegap report --study {arguments.study}")
    return 0


def _report(arguments: argparse.Namespace) -> int:
    from joulegap.analysis.report import build_report, draw_validation_figure  # noqa: PLC0415

    folder = arguments.results / arguments.study
    summary = build_report(folder, arguments.figures, arguments.margin, arguments.seed)
    validation = arguments.results / "validation.json"
    if validation.exists():
        draw_validation_figure(validation, arguments.figures)
    if summary["meter"] == "fake":
        print("FAKE METER: these are not measurements.\n")
    for state, patterns in summary["verdicts"].items():
        print(f"{state} power state")
        for pattern, counts in patterns.items():
            listed = ", ".join(f"{count} {verdict}" for verdict, count in counts.items())
            print(f"  {pattern:<14} {listed}")
    for method, result in summary["predictor"].items():
        print(
            f"{method}: {result['correct']}/{result['decided']} signs right, "
            f"{result['divergences_found']}/{result['divergences']} divergences found"
        )
    print(f"Tables in {folder}, figures in {arguments.figures}")
    return 0


def _validate(arguments: argparse.Namespace) -> int:
    from joulegap.validate import validate  # noqa: PLC0415

    meter = open_meter()
    try:
        criteria = validate(
            meter,
            arguments.output,
            repeats=arguments.repeats,
            seconds=arguments.seconds,
            cooldown_s=arguments.cooldown,
            seed=arguments.seed,
        )
    finally:
        meter.close()
    for name, passed in criteria.items():
        print(f"{'ok  ' if passed else 'FAIL'}  {name}")
    print(f"Saved to {arguments.output}")
    return 0 if all(criteria.values()) else 1


def _restore_power(_arguments: argparse.Namespace) -> int:
    from joulegap.power_plan import restore  # noqa: PLC0415

    original = restore()
    print(f"Restored power plan {original}." if original else "Nothing to restore.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="joulegap",
        description="Measure when faster code also saves energy, and when it does not.",
    )
    parser.add_argument("--version", action="version", version=f"joulegap {__version__}")
    margin = number(0, 1, inside=True)
    pause = number(0, LONGEST_S)
    duration = number(0, LONGEST_S, inside=True)
    commands = parser.add_subparsers(dest="command", required=True)

    doctor = commands.add_parser("doctor", help="check that this machine is fit to measure")
    doctor.set_defaults(handler=_doctor)

    compare = commands.add_parser(
        "compare",
        help="compare two commands by time, power and energy",
        usage="joulegap compare [options] -- <command A> -- <command B>",
    )
    compare.add_argument(
        "--runs", type=whole(FEWEST_PAIRS), default=10, help="measured runs per command"
    )
    compare.add_argument("--margin", type=margin, default=0.05, help="equivalence margin")
    compare.add_argument("--cooldown", type=pause, default=1.0, help="seconds between runs")
    compare.add_argument("--timeout", type=duration, default=600.0, help="seconds per run")
    compare.add_argument("--seed", type=whole(0), default=1)
    compare.set_defaults(handler=_compare)

    validate = commands.add_parser("validate", help="check the meter from idle to full load")
    validate.add_argument("--output", type=Path, default=Path("results/validation.json"))
    validate.add_argument("--repeats", type=whole(2), default=5)
    validate.add_argument("--seconds", type=duration, default=10.0)
    validate.add_argument("--cooldown", type=pause, default=5.0)
    validate.add_argument("--seed", type=whole(0), default=1)
    validate.set_defaults(handler=_validate)

    profile = commands.add_parser("profile", help="estimate energy per function of a script")
    profile.add_argument("--interval", type=duration, default=5.0, help="milliseconds per sample")
    profile.add_argument(
        "--min-time",
        type=duration,
        default=100.0,
        help="milliseconds a function must accumulate before it is reported",
    )
    profile.add_argument("script", type=Path)
    profile.add_argument("arguments", nargs=argparse.REMAINDER)
    profile.set_defaults(handler=_profile)

    experiment = commands.add_parser("experiment", help="run or resume the full study")
    experiment.add_argument("--study", default="main", help="name of the results folder")
    experiment.add_argument("--runs", type=whole(1), default=30, help="runs per configuration")
    experiment.add_argument("--seconds", type=float, default=2.0, help="length of each run")
    experiment.add_argument("--results", type=Path, default=Path("results"))
    experiment.add_argument("--seed", type=whole(0), default=1)
    experiment.add_argument(
        "--max-background",
        type=number(0, 1),
        default=0.05,
        help="share of CPU busy just before a run above which the run waits",
    )
    experiment.add_argument(
        "--skip-reduced",
        action="store_true",
        help="leave your power plan alone and skip the reduced processor limit",
    )
    experiment.set_defaults(handler=_experiment)

    report = commands.add_parser("report", help="rebuild tables and figures from saved runs")
    report.add_argument("--study", default="main")
    report.add_argument("--results", type=Path, default=Path("results"))
    report.add_argument("--figures", type=Path, default=Path("docs/figures"))
    report.add_argument("--margin", type=margin, default=0.05)
    report.add_argument("--seed", type=whole(0), default=1)
    report.set_defaults(handler=_report)

    restore = commands.add_parser(
        "restore-power", help="put your power plan back after an interrupted experiment"
    )
    restore.set_defaults(handler=_restore_power)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    words = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    commands: tuple[list[str], list[str]] | None = None
    if words[:1] == ["compare"] and "--" in words:
        first = words.index("--")
        try:
            commands = split_commands(words[first:])
        except ValueError as error:
            parser.error(str(error))
        words = words[:first]
    arguments = parser.parse_args(words)
    if arguments.command == "compare":
        if commands is None:
            parser.error("give two commands: joulegap compare -- <command A> -- <command B>")
        arguments.command_a, arguments.command_b = commands
    try:
        return int(arguments.handler(arguments))
    except (MeterError, RunError, PowerPlanError, OSError, ValueError) as error:
        print(f"joulegap: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\njoulegap: stopped", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
