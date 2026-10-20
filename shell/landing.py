"""What the landing page shows that comes from the apps' own data.

Nothing here is typed in by hand: the Strain comparison counts are read
from the committed table, so they cannot drift from what the app actually
does (DESIGN.md section 1, point 4). The Engine 1 card used to carry a
sparkline of the engine's own output; it was removed when that engine was
retired and is not restored: the card states what the model is and that it failed its pre-registered validation, and shows no number of its own.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from strain_comparison.data import TABLE_PATH, all_conditions

@lru_cache(maxsize=1)
def strain_counts() -> dict[str, str]:
    table = pd.read_csv(TABLE_PATH)
    return {
        "strains": f"{table['strain'].nunique()}",
        "conditions": f"{len(all_conditions())}",
        "rows": f"{len(table):,}",
    }
