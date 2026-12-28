"""The 1200 x 630 image that other sites show when someone shares the page."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties

from web.charts import POWER_RANGE, SPEEDUP_RANGE
from web.data import Row

FONT = Path(__file__).parent / "assets" / "archivo-600.ttf"
INK, MUTED, LINE = "#14202b", "#55636f", "#d5dce3"
BLUE, ORANGE, WEDGE = "#257de0", "#e05a1b", "#fdeadf"


def draw_card(rows: Sequence[Row], facts: dict[str, str], path: Path) -> None:
    figure = Figure(figsize=(12, 6.3), dpi=100, facecolor="white")

    def write(y: float, text: str, size: float, colour: str) -> None:
        font = FontProperties(fname=str(FONT), size=size)
        figure.text(0.055, y, text, fontproperties=font, color=colour, va="top", linespacing=1.15)

    write(0.90, "joulegap", 22, BLUE)
    for line, words in enumerate(("Does faster", "code use less", "energy?")):
        write(0.77 - 0.125 * line, words, 47, INK)
    write(
        0.27,
        f"In {facts['agree']} of {facts['total']} code changes,\ntime and energy moved together.",
        20,
        MUTED,
    )
    axes = figure.add_axes((0.55, 0.1, 0.4, 0.8))
    axes.set(xscale="log", yscale="log", xlim=SPEEDUP_RANGE, ylim=POWER_RANGE)
    top = POWER_RANGE[1]
    axes.fill([1, top, 1], [1, top, top], color=WEDGE, linewidth=0)
    axes.plot(POWER_RANGE, POWER_RANGE, color=INK, linewidth=2)
    axes.axvline(1, color=LINE, linewidth=2)
    for row in rows:
        extra = row.verdict == "diverges"
        axes.scatter(
            [min(row.speedup, SPEEDUP_RANGE[1])],
            [row.power],
            s=150 if extra else 80,
            c=ORANGE if extra else BLUE,
            marker="^" if extra else "o",
            edgecolors="white",
            zorder=3,
            clip_on=False,
        )
    axes.axis("off")
    figure.savefig(path)
