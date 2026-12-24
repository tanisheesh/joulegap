"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from joulegap import __version__
from joulegap.meter import MeterError, open_meter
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
    commands = parser.add_subparsers(dest="command", required=True)

    doctor = commands.add_parser("doctor", help="check that this machine is fit to measure")
    doctor.set_defaults(handler=_doctor)

    compare = commands.add_parser(
        "compare",
        help="compare two commands by time, power and energy",
        usage="joulegap compare [options] -- <command A> -- <command B>",
    )
    compare.add_argument("--runs", type=int, default=10, help="measured runs per command")
    compare.add_argument("--margin", type=float, default=0.05, help="equivalence margin")
    compare.add_argument("--cooldown", type=float, default=1.0, help="seconds between runs")
    compare.add_argument("--timeout", type=float, default=600.0, help="seconds per run")
    compare.add_argument("--seed", type=int, default=1)
    compare.set_defaults(handler=_compare)

    validate = commands.add_parser("validate", help="check the meter from idle to full load")
    validate.add_argument("--output", type=Path, default=Path("results/validation.json"))
    validate.add_argument("--repeats", type=int, default=5)
    validate.add_argument("--seconds", type=float, default=10.0)
    validate.add_argument("--cooldown", type=float, default=5.0)
    validate.add_argument("--seed", type=int, default=1)
    validate.set_defaults(handler=_validate)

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
    except (MeterError, RunError, PowerPlanError, ValueError) as error:
        print(f"joulegap: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\njoulegap: stopped", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
