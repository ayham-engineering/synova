"""View model for Engine 2's fold-change figure.

Pure presentation: bars are laid out from the ranked rows the engine
already returned, in rank order, with the sign written beside each bar.
The ranked table beside it is the figure's data twin. A volcano plot needs
the adjusted p-value, which the table now shows in its own column.
"""

from __future__ import annotations

import math
from typing import Any

from engine2.schemas import RankedGeneRow, ResolutionKind

MAX_BARS = 25
WIDTH = 700
LABEL_RIGHT = 140
CENTRE = 420
HALF = 240
ROW = 36
TOP = 16
MINUS = "−"


def _signed(value: float) -> str:
    return f"{MINUS if value < 0 else '+'}{abs(value):.2f}"


def fold_change_figure(rows: list[RankedGeneRow]) -> dict[str, Any] | None:
    if not rows:
        return None
    shown = rows[:MAX_BARS]
    reach = max(1, math.ceil(max(abs(r.log2FoldChange) for r in shown)))
    scale = HALF / reach
    step = 1 if reach <= 6 else 2
    ticks = [v for v in range(-reach, reach + 1) if v % step == 0]
    bars = []
    for i, row in enumerate(shown):
        value = row.log2FoldChange
        width = abs(value) * scale
        x = CENTRE - width if value < 0 else CENTRE
        y = TOP + i * ROW
        label = f"{_signed(value)} ({row.direction.value})"
        bars.append({
            "id": row.Geneid,
            "x": round(x, 1),
            "y": y,
            "w": round(width, 1),
            "text_y": y + 16,
            "label": label,
            # A down bar's value sits on the empty side of zero, clear of the
            # gene names in the left gutter.
            "label_x": round(CENTRE + 8 if value < 0 else x + width + 8, 1),
            "anchor": "start",
            "kind": "unresolved" if row.resolution is ResolutionKind.UNRESOLVED else ("down" if value < 0 else "up"),
        })
    bottom = TOP + len(shown) * ROW
    summary = "; ".join(
        f"{b['id']} {b['label']}" + (", unresolved" if b["kind"] == "unresolved" else "") for b in bars
    )
    return {
        "width": WIDTH,
        "height": bottom + 54,
        "label_right": LABEL_RIGHT,
        "plot_bottom": bottom,
        "axis_y": bottom + 20,
        "title_y": bottom + 44,
        "centre": CENTRE,
        "ticks": [
            {"x": round(CENTRE + v * scale, 1), "text": f"{MINUS if v < 0 else ''}{abs(v)}", "zero": v == 0}
            for v in ticks
        ],
        "bars": bars,
        "summary": summary,
        "shown": len(shown),
        "total": len(rows),
        "any_unresolved": any(b["kind"] == "unresolved" for b in bars),
    }
