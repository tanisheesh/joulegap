"""Figures for the docs and the paper. Colour always comes with a marker shape or a label."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, NullFormatter

from joulegap.analysis.outcomes import Outcome
from joulegap.analysis.power_limit import StatePair
from joulegap.analysis.predictor import Prediction
from joulegap.stats import Verdict

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#8c8c8c"

STYLE = {
    Verdict.AGREES: (BLUE, "o"),
    Verdict.DIVERGES: (ORANGE, "^"),
    Verdict.EQUIVALENT: (GRAY, "s"),
    Verdict.NO_SPEEDUP: (GRAY, "D"),
    Verdict.INCONCLUSIVE: (GRAY, "x"),
}
PATTERNS = ("parallelism", "smt", "waiting", "vectorisation", "access order", "allocation")


def _axes(axes: Axes) -> None:
    axes.grid(color=GRID, linewidth=0.8)
    axes.set_axisbelow(True)
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axes.spines[side].set_color(GRID)
    axes.tick_params(colors=MUTED, labelsize=8, length=0)


def _log_ticks(axes: Axes, *, x: bool = True) -> None:
    plain = FuncFormatter(lambda value, _position: f"{value:g}")
    for axis in (axes.xaxis, axes.yaxis) if x else (axes.yaxis,):
        axis.set_major_formatter(plain)
        axis.set_minor_formatter(NullFormatter())


def _save(figure: Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def _dot(axes: Axes, x: float, y: float, verdict: Verdict) -> None:
    colour, marker = STYLE[verdict]
    edge = colour if marker == "x" else "white"
    axes.scatter([x], [y], s=46, c=colour, marker=marker, edgecolors=edge, linewidths=1.0, zorder=3)


def _legend(figure: Figure, verdicts: Sequence[Verdict]) -> None:
    handles: list[Any] = []
    for verdict in verdicts:
        colour, marker = STYLE[verdict]
        handles.append(Line2D([], [], color=colour, marker=marker, linestyle="", label=verdict))
    figure.legend(
        handles=handles, loc="lower center", ncols=5, frameon=False, bbox_to_anchor=(0.5, -0.05)
    )


def draw_map(outcomes: Sequence[Outcome], path: Path) -> None:
    """Power ratio against speedup, one panel per pattern, with the break-even line."""
    figure, grid = plt.subplots(2, 3, figsize=(10, 6.4), layout="constrained")
    for axes, pattern in zip(grid.flat, PATTERNS, strict=True):
        chosen = [o for o in outcomes if o.pair.pattern == pattern]
        speeds = [o.speedup for o in chosen] or [1.0]
        left, right = min(*speeds, 0.8) / 1.25, max(*speeds, 1.25) * 1.25
        axes.set(xscale="log", yscale="log", xlim=(left, right), ylim=(0.5, 5))
        axes.plot([left, right], [left, right], color=INK, linewidth=1.2, zorder=2)
        for outcome in chosen:
            _dot(axes, outcome.speedup, outcome.power.value, outcome.verdict)
        axes.set_title(pattern, fontsize=10, color=INK, loc="left")
        axes.set_yticks([0.5, 1, 2, 5])
        _axes(axes)
        _log_ticks(axes)
    grid[0, 0].annotate(
        "above the line:\nmore energy",
        (0.03, 0.8),
        xycoords="axes fraction",
        fontsize=8,
        color=MUTED,
    )
    figure.supxlabel("speedup (baseline time / variant time)", fontsize=9, color=INK)
    figure.supylabel("power ratio (variant / baseline)", fontsize=9, color=INK)
    _legend(figure, [v for v in STYLE if any(o.verdict == v for o in outcomes)])
    _save(figure, path)


def draw_power_limit(matched: Sequence[StatePair], path: Path) -> None:
    """Energy ratio of the same comparison in both power states."""
    rows = sorted(matched, key=lambda pair: pair.reduced.energy.value)
    figure, axes = plt.subplots(figsize=(7.5, 0.24 * len(rows) + 1.2), layout="constrained")
    for i, pair in enumerate(rows):
        ends = (pair.default.energy.value, pair.reduced.energy.value)
        axes.plot(ends, (i, i), color=GRID, linewidth=2, zorder=1)
    levels = range(len(rows))
    for values, colour, marker, label in (
        ([p.default.energy.value for p in rows], BLUE, "o", "default (boost on)"),
        ([p.reduced.energy.value for p in rows], ORANGE, "^", "reduced processor limit"),
    ):
        axes.scatter(
            values, levels, c=colour, marker=marker, s=42, label=label, edgecolors="white", zorder=3
        )
    axes.axvline(1, color=INK, linewidth=1.2)
    axes.set_yticks(list(levels), [pair.default.label for pair in rows])
    axes.set_xscale("log")
    axes.xaxis.set_major_formatter(FuncFormatter(lambda value, _position: f"{value:g}"))
    axes.xaxis.set_minor_formatter(FuncFormatter(lambda value, _position: f"{value:g}"))
    axes.set_xlabel("energy ratio (variant / baseline); right of 1 uses more energy", fontsize=9)
    axes.legend(frameon=False, fontsize=8, loc="lower right")
    _axes(axes)
    _save(figure, path)


def draw_predictor(predictions: Sequence[Prediction], path: Path) -> None:
    """Predicted against measured energy ratio on held-out workloads."""
    figure, grid = plt.subplots(
        1, 2, figsize=(9, 4.4), layout="constrained", sharex=True, sharey=True
    )
    values = [v for p in predictions for v in (p.actual, p.model, p.baseline)]
    low, high = min(values) / 1.2, max(values) * 1.2
    for axes, method, title in (
        (grid[0], "baseline", "Baseline: energy follows time"),
        (grid[1], "model", "Model: speedup and busy CPUs"),
    ):
        axes.set(xscale="log", yscale="log", xlim=(low, high), ylim=(low, high))
        axes.plot([low, high], [low, high], color=INK, linewidth=1.2)
        axes.axvline(1, color=GRID, linewidth=1.2)
        axes.axhline(1, color=GRID, linewidth=1.2)
        for prediction in predictions:
            _dot(axes, prediction.actual, getattr(prediction, method), prediction.outcome.verdict)
        axes.set_title(title, fontsize=10, color=INK, loc="left")
        _axes(axes)
        _log_ticks(axes)
    figure.supxlabel("measured energy ratio (faster / slower version)", fontsize=9)
    figure.supylabel("predicted energy ratio", fontsize=9)
    _legend(figure, [v for v in STYLE if any(p.outcome.verdict == v for p in predictions)])
    _save(figure, path)


def draw_validation(levels: Sequence[dict[str, Any]], path: Path) -> None:
    """Every repeat of package power, from idle to full load."""
    counts = sorted({int(level["workers"]) for level in levels})
    figure, axes = plt.subplots(figsize=(6, 3.8), layout="constrained")
    for level in levels:
        x = counts.index(int(level["workers"]))
        axes.scatter([x], [level["package_w"]], s=40, c=BLUE, edgecolors="white", zorder=3)
    axes.set_xticks(range(len(counts)), ["idle" if n == 0 else str(n) for n in counts])
    axes.set_ylim(bottom=0)
    axes.set_xlabel("busy workers, one per logical CPU", fontsize=9)
    axes.set_ylabel("package power (W)", fontsize=9)
    _axes(axes)
    _save(figure, path)
