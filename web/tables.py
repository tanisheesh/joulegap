"""HTML tables for the page, all made from the saved comparisons."""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from joulegap.experiment.catalog import DEFAULT_STATE, SIZES
from web.charts import draw_strip, draw_strip_axis
from web.data import NAMES, TIMES, VERDICTS, WAITS, Row, default_rows, number

PATTERNS = {
    "parallelism": ("More workers", "One worker becomes 2, 4, 6 or 12"),
    "smt": ("Sharing cores", "6 workers become 12 on the same 6 cores"),
    "vectorisation": ("Vector code", "A plain loop becomes SIMD or NumPy"),
    "access order": ("Memory order", "Data is read in the order it is stored"),
    "allocation": ("Buffer reuse", "One buffer replaces a new one each time"),
    "waiting": ("Spinning", "A sleeping wait becomes a busy loop"),
}


def comparison_table(rows: Sequence[Row]) -> str:
    """Every comparison. The chart's tooltips read their text from these rows."""
    body = "".join(
        f'<tr data-pattern="{row.pattern}" data-state="{row.state}">'
        f'<th scope="row">{NAMES[row.workload]} <small>{row.language}, {row.size}</small></th>'
        f"<td>{escape(row.change)}</td>"
        f"<td>{'on' if row.state == DEFAULT_STATE else 'off'}</td>"
        f"<td>{number(row.speedup)}{TIMES}</td><td>{number(row.power)}{TIMES}</td>"
        f"<td>{number(row.energy)}{TIMES}</td><td>{VERDICTS[row.verdict]}</td></tr>"
        for row in rows
    )
    heads = ("Workload", "Change", "Boost", "Speedup", "Power", "Energy", "Result")
    cells = "".join(f'<th scope="col">{head}</th>' for head in heads)
    return f'<table id="rows"><thead><tr>{cells}</tr></thead><tbody>{body}</tbody></table>'


def pattern_table(rows: Sequence[Row]) -> str:
    """One line per pattern: what changed, the energy ratios and the power range."""
    body = []
    for pattern, (title, text) in PATTERNS.items():
        chosen = [row for row in default_rows(rows) if row.pattern == pattern]
        more = sum(row.verdict == "diverges" for row in chosen)
        agree = sum(row.verdict == "agrees" for row in chosen)
        result = f"{more} of {len(chosen)} diverge" if more else f"{agree} of {len(chosen)} agree"
        low, high = min(row.energy for row in chosen), max(row.energy for row in chosen)
        label = f"{title}: energy ratios from {number(low)} to {number(high)}"
        powers = [row.power for row in chosen]
        flag = ' class="flag"' if more else ""
        body.append(
            f'<tr{flag}><th scope="row">{title}<small>{text}</small></th>'
            f'<td class="plot">{draw_strip(chosen, label)}</td>'
            f'<td data-label="Power">{min(powers):.2f} to {max(powers):.2f}{TIMES}</td>'
            f'<td data-label="Result">{result}</td></tr>'
        )
    return (
        '<table class="patterns"><thead><tr><th scope="col">Change</th>'
        f'<th scope="col">Energy, new ÷ old{draw_strip_axis()}</th>'
        '<th scope="col">Power</th><th scope="col">Time and energy</th></tr></thead>'
        f"<tbody>{''.join(body)}</tbody></table>"
    )


def waiting_table(rows: Sequence[Row]) -> str:
    """Sleep against spin for each wait length and language."""
    chosen = [row for row in default_rows(rows) if row.pattern == "waiting"]
    chosen.sort(key=lambda row: (SIZES.index(row.size), row.language != "Rust"))
    body = "".join(
        f"<tr{' class="flag"' if row.verdict == 'diverges' else ''}>"
        f'<th scope="row">{WAITS[row.size]} <small>{row.language}</small></th>'
        f"<td>{number(row.speedup)}{TIMES}</td><td>{number(row.energy)}{TIMES} "
        f"<small>{number(row.energy_low)} to {number(row.energy_high)}</small></td></tr>"
        for row in chosen
    )
    return (
        '<table><thead><tr><th scope="col">Wait</th><th scope="col">Speedup</th>'
        '<th scope="col">Energy <small>95% interval</small></th></tr></thead>'
        f"<tbody>{body}</tbody></table>"
    )
