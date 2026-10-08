"""Gap statements: chemistry on the user's sugar input, never data.

Constants and their assumptions (ideal solutions, complete conversion)
are in docs/DATA.md. Nothing here touches a rank, mean or R.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from strain_comparison.schemas import GapStatements, SugarType

HEXOSE_G_PER_MOL = 180.16
SUCROSE_G_PER_MOL = 342.30
SUCROSE_HEXOSE_FACTOR = 360.32 / SUCROSE_G_PER_MOL  # 1.053: hydrolysis adds a water
ETHANOL_G_PER_G_HEXOSE = 0.511
NACL_G_PER_MOL = 58.44
NACL_OSMOL_PER_MOL = 2

LIMIT_SUGAR_G_PER_L = 65.0
LIMIT_ETHANOL_G_PER_L = 90.0
LIMIT_NACL_G_PER_L = 80.0
DATASET_TEMPERATURE_C = 30.0
NACL_OSMOL_PER_L = LIMIT_NACL_G_PER_L / NACL_G_PER_MOL * NACL_OSMOL_PER_MOL  # 2.738

SCREEN_NOTE = (
    "Your concentration sets the gap statements; the strain data are fixed "
    "at the conditions Trivellin tested."
)


def compute_gaps(
    sugar_type: SugarType | None,
    sugar_g_per_l: float | None,
    process_temperature_c: float | None,
) -> GapStatements | None:
    if sugar_type is None and process_temperature_c is None:
        return None
    gaps = GapStatements(
        temperature_clause=_temperature_clause(process_temperature_c),
        process_temperature_c=process_temperature_c,
    )
    if sugar_type is not None and sugar_g_per_l is not None:
        _fill_sugar(gaps, sugar_type, sugar_g_per_l)
    return gaps


def _round_half_up(value: float, places: int) -> float:
    """Half-up on the exact decimal value, so 0.511 x 50 = 25.55 gives 25.6."""
    exact = Decimal(repr(value))
    return float(exact.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def _temperature_clause(temp: float | None) -> str | None:
    if temp is None:
        return None
    if temp == DATASET_TEMPERATURE_C:
        return f"Your process: {temp:g} °C; matches the dataset's temperature."
    return f"Your process: {temp:g} °C; this dataset tested only {DATASET_TEMPERATURE_C:g} °C."


def _fill_sugar(gaps: GapStatements, sugar: SugarType, conc: float) -> None:
    sucrose = sugar is SugarType.sucrose
    hexose = conc * SUCROSE_HEXOSE_FACTOR if sucrose else conc
    ratio = hexose / LIMIT_SUGAR_G_PER_L
    ethanol_max = ETHANOL_G_PER_G_HEXOSE * hexose
    osm = conc / (SUCROSE_G_PER_MOL if sucrose else HEXOSE_G_PER_MOL)
    osm_hydrolysed = osm * 2 if sucrose else None
    osm_max = osm_hydrolysed if osm_hydrolysed is not None else osm

    gaps.sugar_type = sugar
    gaps.sugar_g_per_l = conc
    gaps.hexose_equivalent_g_per_l = round(hexose, 1)
    gaps.ratio = round(ratio, 2)
    gaps.ethanol_max_g_per_l = _round_half_up(ethanol_max, 1)
    gaps.osmolarity_osmol_per_l = round(osm, 3)
    gaps.osmolarity_hydrolysed_osmol_per_l = (
        round(osm_hydrolysed, 3) if osm_hydrolysed is not None else None
    )
    gaps.nacl_reference_osmol_per_l = round(NACL_OSMOL_PER_L, 3)
    gaps.note = SCREEN_NOTE

    basis = f"{hexose:.1f} g/L hexose-equivalent ({conc:g} g/L {sugar.value}"
    gaps.basis = basis + (f" × {SUCROSE_HEXOSE_FACTOR:.3f})" if sucrose else ")")
    gaps.sugar_clause = (
        f"This dataset tests sugar only up to {LIMIT_SUGAR_G_PER_L:g} g/L: "
        f"{ratio:.2f}× below your {gaps.basis}."
        if hexose > LIMIT_SUGAR_G_PER_L
        else f"No gap: your {gaps.basis} does not exceed the dataset's "
        f"{LIMIT_SUGAR_G_PER_L:g} g/L sugar."
    )
    gaps.ethanol_clause = (
        f"Ethanol was tested only up to {LIMIT_ETHANOL_G_PER_L:g} g/L, below the "
        f"{gaps.ethanol_max_g_per_l:.1f} g/L theoretical maximum from full conversion of your sugar."
        if ethanol_max > LIMIT_ETHANOL_G_PER_L
        else f"No gap: the {gaps.ethanol_max_g_per_l:.1f} g/L theoretical maximum ethanol "
        f"does not exceed the dataset's {LIMIT_ETHANOL_G_PER_L:g} g/L."
    )
    osm_text = (
        f"{osm:.3f} osmol/L unhydrolysed, {osm_hydrolysed:.3f} osmol/L hydrolysed"
        if osm_hydrolysed is not None
        else f"{osm:.3f} osmol/L"
    )
    nacl = f"{LIMIT_NACL_G_PER_L:g} g/L NaCl = {NACL_OSMOL_PER_L:.3f} osmol/L"
    gaps.osmolarity_clause = (
        f"Osmotic stress was tested only as NaCl ({nacl}), an ionic, mechanistically "
        f"different stress; your sugar is {osm_text}."
        if osm_max > NACL_OSMOL_PER_L
        else f"No gap in severity: your sugar ({osm_text}) is below the dataset's {nacl}; "
        "NaCl is still an ionic, mechanistically different stress."
    )
