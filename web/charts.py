"""Inline SVG charts. Colours come from the stylesheet; every verdict also has its own shape."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from html import escape

from web.data import TIMES, Row

SPEEDUP_RANGE = (0.16, 11.0)
POWER_RANGE = (0.85, 3.2)
ENERGY_RANGE = (0.1, 6.5)


@dataclass(frozen=True)
class LogAxis:
    """Maps a ratio to a coordinate. Values outside the range sit on the edge."""

    low: float
    high: float
    start: float
    end: float

    def at(self, value: float) -> float:
        inside = min(max(value, self.low), self.high)
        share = math.log(inside / self.low) / math.log(self.high / self.low)
        return round(self.start + share * (self.end - self.start), 1)


def _mark(row: Row, index: int, x: float, y: float, size: float) -> str:
    """One comparison as a circle, triangle, square or diamond."""
    common = f'class="mark {row.verdict.replace(" ", "-")}" data-row="{index}"'
    s = size
    if row.verdict == "agrees":
        return f'<circle {common} cx="{x}" cy="{y}" r="{s}"/>'
    if row.verdict == "diverges":
        s *= 1.35
        shape = f"M{x} {y - s:.1f}L{x + s:.1f} {y + s * 0.8:.1f}H{x - s:.1f}Z"
    elif row.verdict == "equivalent":
        shape = f"M{x - s:.1f} {y - s:.1f}h{2 * s}v{2 * s}h{-2 * s}Z"
    else:
        s *= 1.3
        shape = f"M{x} {y - s:.1f}L{x + s:.1f} {y}L{x} {y + s:.1f}L{x - s:.1f} {y}Z"
    return f'<path {common} d="{shape}"/>'


def _tick(value: float) -> str:
    return f"{value:g}{TIMES}"


def draw_map(rows: Sequence[Row], *, width: int, height: int, name: str) -> str:
    """Power ratio against speedup. The wedge holds changes that are faster but use more energy."""
    left, right, top, bottom = 44, width - 14, 16, height - 46
    x = LogAxis(*SPEEDUP_RANGE, left, right)
    y = LogAxis(*POWER_RANGE, bottom, top)
    compact = width < 500
    parts = [
        f'<svg class="map {name}" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Speedup against power ratio for every comparison. '
        f'The same numbers are in the table below the chart." '
        f'data-x="{x.low},{x.high},{left},{right}" data-y="{y.low},{y.high},{bottom},{top}">'
    ]
    ceiling = POWER_RANGE[1]
    parts.append(f'<path class="wedge" d="M{x.at(1)} {y.at(1)}L{x.at(ceiling)} {top}H{x.at(1)}Z"/>')
    for value in (1, 1.5, 2, 3):
        parts.append(f'<path class="grid" d="M{left} {y.at(value)}H{right}"/>')
        parts.append(
            f'<text class="tick" x="{left - 8}" y="{y.at(value) + 4}" text-anchor="end">'
            f"{_tick(value)}</text>"
        )
    for value in (0.2, 0.5, 1, 2, 5, 10):
        parts.append(f'<path class="grid" d="M{x.at(value)} {top}V{bottom}"/>')
        parts.append(
            f'<text class="tick" x="{x.at(value)}" y="{bottom + 18}" text-anchor="middle">'
            f"{_tick(value)}</text>"
        )
    floor = POWER_RANGE[0]
    parts.append(
        f'<path class="even" d="M{x.at(floor)} {bottom}L{x.at(ceiling)} {top}"/>'
        f'<path class="axis" d="M{x.at(1)} {top}V{bottom}"/>'
    )
    end = x.at(ceiling)
    parts.append(
        f'<text class="zone" x="{end + 12}" y="{top + 12}">Same energy</text>'
        f'<text class="zone" x="{x.at(1) - 10}" y="{top + 12}" text-anchor="end">Slower</text>'
        f'<text class="zone gap" x="{x.at(1) + 8}" y="{top + 12}">Faster,</text>'
        f'<text class="zone gap" x="{x.at(1) + 8}" y="{top + 27}">more energy</text>'
        f'<text class="zone save" x="{right - 4}" y="{y.at(1.6)}" text-anchor="end">'
        f"Faster, less energy</text>"
    )
    beyond = [row for row in rows if row.speedup > SPEEDUP_RANGE[1]]
    if beyond:
        top_speed = max(row.speedup for row in beyond)
        parts.append(
            f'<text class="note" x="{right}" y="{bottom - 6}" text-anchor="end">'
            f"{len(beyond)} at the edge, up to {top_speed:.0f}{TIMES}</text>"
        )
    order = sorted(range(len(rows)), key=lambda i: rows[i].verdict == "diverges")
    for state in ("default", "reduced"):
        hidden = "" if state == "default" else " hidden"
        parts.append(f'<g class="marks" data-state="{state}"{hidden}>')
        for i in order:
            row = rows[i]
            if row.state == state:
                size = 4.2 if compact else 5
                parts.append(_mark(row, i, x.at(row.speedup), y.at(row.power), size))
        parts.append("</g>")
    parts.append('<path class="yours" hidden/>')
    parts.append(
        f'<text class="label" x="{(left + right) / 2}" y="{height - 8}" text-anchor="middle">'
        f"Speedup (old time ÷ new time)</text></svg>"
    )
    return "".join(parts)


def draw_strip(rows: Sequence[Row], label: str) -> str:
    """The energy ratios of one pattern on a shared axis, with a line where nothing changes."""
    axis = LogAxis(*ENERGY_RANGE, 10, 390)
    marks = "".join(
        _mark(row, i, axis.at(row.energy), 16, 4.5)
        for i, row in sorted(enumerate(rows), key=lambda item: item[1].verdict == "diverges")
    )
    return (
        f'<svg class="strip" viewBox="0 0 400 32" role="img" aria-label="{escape(label)}">'
        f'<path class="grid" d="M10 16H390"/>'
        f'<path class="axis" d="M{axis.at(1)} 2V30"/>{marks}</svg>'
    )


def draw_strip_axis() -> str:
    axis = LogAxis(*ENERGY_RANGE, 10, 390)
    ticks = "".join(
        f'<text class="tick" x="{axis.at(value)}" y="14" '
        f'text-anchor="{"start" if value == ENERGY_RANGE[0] else "middle"}">{_tick(value)}</text>'
        for value in (0.1, 0.2, 0.5, 1, 2, 5)
    )
    return f'<svg class="strip" viewBox="0 0 400 20" aria-hidden="true">{ticks}</svg>'
