"""Reads the committed Trivellin table and builds a comparison."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

from strain_comparison.schemas import (
    Cell,
    CellFlag,
    CellStatus,
    ComparisonResult,
    Condition,
    Direction,
    Phenotype,
    StrainRow,
    direction_of,
)

TABLE_PATH = Path(__file__).resolve().parent.parent / "strains" / "data" / "trivellin_phenotypes.csv"


class UnknownConditionError(ValueError):
    pass


@lru_cache(maxsize=1)
def _table() -> pd.DataFrame:
    return pd.read_csv(TABLE_PATH)


@lru_cache(maxsize=1)
def all_conditions() -> list[Condition]:
    """The 29 conditions, grouped by chemical then ascending concentration."""
    meta = (
        _table()
        .drop_duplicates("condition")
        .sort_values(["chemical", "concentration_g_per_l"])
    )
    return [
        Condition(
            id=str(row.condition),
            chemical=str(row.chemical),
            dose=str(row.dose),
            concentration_g_per_l=float(str(row.concentration_g_per_l)),
            initial_glucose_g_per_l=float(str(row.initial_glucose_g_per_l)),
        )
        for row in meta.itertuples()
    ]


def _yp_not_reported(phenotype: Phenotype, condition: Condition) -> bool:
    """Ethanol is the stressor in the ethanol conditions, so the table's
    Yp of 0.0 there is not a measurement: no data, as the spec says."""
    return phenotype is Phenotype.Yp and condition.chemical == "ethanol"


def _cell(wells: pd.DataFrame, phenotype: Phenotype) -> Cell:
    if wells.empty:
        return Cell(status=CellStatus.NO_DATA)
    n_no_growth = int(wells["no_growth"].sum())
    if n_no_growth == len(wells):
        return Cell(status=CellStatus.NO_GROWTH, n_no_growth=n_no_growth)
    # The table's values as the paper preprocessed them: no-growth zeros
    # stay in for CDW, Yx, Yp and umax; lag is NA there and drops out.
    values = wells[phenotype.value].dropna()
    n = len(values)
    if n == 0:
        return Cell(status=CellStatus.NO_DATA, n_no_growth=n_no_growth)
    flags = []
    if n == 1:
        flags.append(CellFlag.SINGLE_REPLICATE)
    elif n == 2:
        flags.append(CellFlag.WEAK_SD)
    if n_no_growth:
        flags.append(CellFlag.SOME_NO_GROWTH)
    return Cell(
        status=CellStatus.OK,
        mean=float(values.mean()),
        sd=float(values.std(ddof=1)) if n > 1 else None,
        n=n,
        n_no_growth=n_no_growth,
        flags=flags,
    )


def _rank_condition(rows: list[StrainRow], cid: str, lower_better: bool) -> None:
    """Rank on the replicate mean; no growth is last and tied; no data is left out."""
    means = [r.cells[cid].mean for r in rows if r.cells[cid].status is CellStatus.OK]
    for row in rows:
        cell = row.cells[cid]
        if cell.status is CellStatus.OK:
            assert cell.mean is not None
            better = [m for m in means if (m < cell.mean if lower_better else m > cell.mean)]
            row.ranks[cid] = 1 + len(better)
        elif cell.status is CellStatus.NO_GROWTH:
            row.ranks[cid] = 1 + len(means)


def compare(phenotype: Phenotype, condition_ids: list[str]) -> ComparisonResult:
    known = {c.id: c for c in all_conditions()}
    unknown = [c for c in condition_ids if c not in known]
    if unknown:
        raise UnknownConditionError(f"unknown condition(s): {', '.join(unknown)}")
    chosen = list(dict.fromkeys(condition_ids))
    full = _table()
    table = full[full["condition"].isin(chosen)]

    # Every strain gets a row, even one that lost all its wells in the
    # chosen conditions (ETRED x Gal_2): that is "no data", not absence.
    rows = []
    for (strain, category), _ in full.groupby(["strain", "strain_category"]):
        strain_wells = table[table["strain"] == strain]
        cells = {
            cid: _cell(strain_wells[strain_wells["condition"] == cid], phenotype)
            if not _yp_not_reported(phenotype, known[cid])
            else Cell(status=CellStatus.NO_DATA)
            for cid in chosen
        }
        rows.append(StrainRow(strain=str(strain), strain_category=str(category), cells=cells))
    rows.sort(key=lambda r: r.strain)

    lower = direction_of(phenotype) is Direction.LOWER_BETTER
    for cid in chosen:
        _rank_condition(rows, cid, lower)

    sorted_by = None
    if len(chosen) > 1:
        # Strains with fewer than N results are flagged, not demoted:
        # they sort by their average like the rest. Only a strain with
        # no result at all has nothing to sort on.
        rows.sort(key=lambda r: (r.avg_rank is None, r.avg_rank or 0.0, r.strain))
    if len(chosen) == 1:
        sorted_by = chosen[0]

        def key(row: StrainRow) -> tuple[int, float]:
            # A mean ranks by value; no growth is a real result, ranked
            # last and tied; no data is not ranked, so it follows.
            cell = row.cells[sorted_by]
            if cell.status is CellStatus.NO_GROWTH:
                return (1, 0.0)
            if cell.mean is None:
                return (2, 0.0)
            return (0, cell.mean if lower else -cell.mean)

        rows.sort(key=key)

    return ComparisonResult(
        phenotype=phenotype,
        direction=direction_of(phenotype),
        sorted_by=sorted_by,
        n_conditions=len(chosen),
        conditions=[known[c] for c in chosen],
        strains=rows,
    )
