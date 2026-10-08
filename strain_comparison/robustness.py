"""Robustness R, following Trivellin's scripts/robusntess.Rmd (see docs/DATA.md).

Per strain, phenotype and replicate: x̄ and σ over the selected conditions
(NA removed), Fano factor -σ²/x̄, divided by m (the mean of x̄ over all
strains and replicates), then the mean over replicates (NA removed).

One function, two modes. PAPER computes exactly what the paper's code does,
including the Yp = 0.0 the committed table holds for EtOH_45 and EtOH_90;
only the reproduction test uses it. TOOL leaves those values out, so R
agrees with the "no data" cells on the page.
"""

from __future__ import annotations

from enum import Enum

import numpy as np
import pandas as pd

from strain_comparison.schemas import (
    ETHANOL_CHEMICAL,
    N_REPLICATES,
    ROBUSTNESS_DISABLED_MESSAGE,
    ROBUSTNESS_LABEL,
    YP_ETHANOL_NOTE,
    Condition,
    Phenotype,
    RobustnessEntry,
    RobustnessInfo,
    UndefinedReason,
)


class RobustnessMode(str, Enum):
    PAPER = "paper"
    TOOL = "tool"


def robustness_info(phenotype: Phenotype, conditions: list[Condition]) -> RobustnessInfo:
    """Whether R is shown for this selection, and how it is labelled."""
    enabled = len(conditions) >= 2
    yp_ethanol = phenotype is Phenotype.Yp and any(
        c.chemical == ETHANOL_CHEMICAL for c in conditions
    )
    return RobustnessInfo(
        enabled=enabled,
        label=ROBUSTNESS_LABEL.format(n=len(conditions)) if enabled else None,
        disabled_message=None if enabled else ROBUSTNESS_DISABLED_MESSAGE,
        yp_ethanol_note=YP_ETHANOL_NOTE if enabled and yp_ethanol else None,
    )


def robustness(
    table: pd.DataFrame,
    phenotype: Phenotype,
    condition_ids: list[str],
    mode: RobustnessMode = RobustnessMode.TOOL,
) -> dict[str, RobustnessEntry]:
    """R per strain over `condition_ids`. `table` is the committed table."""
    wells = table[table["condition"].isin(condition_ids)]
    if mode is RobustnessMode.TOOL and phenotype is Phenotype.Yp:
        wells = wells[wells["chemical"] != ETHANOL_CHEMICAL]
    col = phenotype.value
    grouped = wells.groupby(["strain", "replicate"])[col]
    stats = pd.DataFrame({"x": grouped.mean(), "s": grouped.std(ddof=1)})
    # R: mean(x, na.rm) over every strain x replicate row; NaN if none.
    m = stats["x"].mean()
    with np.errstate(divide="ignore", invalid="ignore"):
        stats["r"] = (-(stats["s"] ** 2) / stats["x"]) / m

    no_growth = {
        s: sorted(g.loc[g["no_growth"], "condition"].unique())
        for s, g in wells.groupby("strain")
    }
    out: dict[str, RobustnessEntry] = {}
    for strain in sorted(table["strain"].unique()):
        r = stats["r"].xs(strain, level="strain") if strain in stats.index.get_level_values(0) else pd.Series(dtype=float)
        r = r.replace([np.inf, -np.inf], np.nan).dropna()
        k = len(r)
        if k:
            out[strain] = RobustnessEntry(r=float(r.mean()), k=k)
            continue
        no_growth_in = no_growth.get(strain, [])
        if strain not in stats.index.get_level_values(0):
            reason = UndefinedReason.NO_DATA
        elif no_growth_in:
            reason = UndefinedReason.NO_GROWTH
        else:
            reason = UndefinedReason.TOO_FEW_VALUES
        out[strain] = RobustnessEntry(
            r=None,
            k=0,
            undefined_reason=reason,
            no_growth_in=no_growth_in if reason is UndefinedReason.NO_GROWTH else [],
        )
    return out
