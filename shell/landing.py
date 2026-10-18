"""What the landing page shows that comes from the apps' own data.

Nothing here is typed in by hand: the Engine 1 sparkline is the engine's
own output for a fixed example grid, and the Strain comparison counts are
read from the committed table, so neither can drift from what the app
actually does (DESIGN.md section 1, point 4).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import pandas as pd

from legacy.engine1.schemas import GridSpecification, VariableGrid
from legacy.engine1.sweep import sweep
from strain_comparison.data import TABLE_PATH, all_conditions

# The example grid the Engine 1 card draws: three values of each variable.
EXAMPLE_GRID = GridSpecification(
    temperature_c=VariableGrid(low=25, high=35, step=5),
    initial_sugar_g_per_100g=VariableGrid(low=20, high=40, step=10),
    inoculum_percent=VariableGrid(low=10, high=30, step=10),
    duration_hours=72,
)

WIDTH, HEIGHT, PAD = 300, 110, 6


@lru_cache(maxsize=1)
def engine1_sparkline() -> dict[str, Any]:
    _, ranking, time_course = sweep(EXAMPLE_GRID)
    top = ranking[0]
    hours = [float(p["time_hours"]) for p in time_course]
    sugar = [float(p["sugar_g_per_l"]) for p in time_course]
    ethanol = [float(p["ethanol_g_per_l"]) for p in time_course]
    ceiling = max(max(sugar), max(ethanol))
    duration = max(hours)

    def path(values: list[float]) -> str:
        return " ".join(
            f"{'L' if i else 'M'}{h / duration * (WIDTH - 4) + 2:.1f} "
            f"{HEIGHT - 10 - v / ceiling * (HEIGHT - 10 - PAD):.1f}"
            for i, (h, v) in enumerate(zip(hours, values))
        )

    return {
        "sugar_path": path(sugar),
        "ethanol_path": path(ethanol),
        "duration": f"{duration:g}",
        "conditions": len(ranking),
        "temperature": f"{float(top['temperature_c']):g}",
        "sugar_start": f"{sugar[0]:g}",
        "sugar_end": f"{sugar[-1]:.1f}",
        "ethanol_start": f"{ethanol[0]:g}",
        "ethanol_end": f"{ethanol[-1]:.0f}",
        "initial_sugar": f"{float(top['initial_sugar_g_per_100g']):g}",
        "inoculum": f"{float(top['inoculum_percent']):g}",
    }


@lru_cache(maxsize=1)
def strain_counts() -> dict[str, str]:
    table = pd.read_csv(TABLE_PATH)
    return {
        "strains": f"{table['strain'].nunique()}",
        "conditions": f"{len(all_conditions())}",
        "rows": f"{len(table):,}",
    }
