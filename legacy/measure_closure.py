"""Measure how much of the consumed sugar the retired Engine 1 accounts for.

Runs the retired Ghose-Tyagi engine (`legacy.engine1`) with its own solver
and defaults at one fixed set of conditions and several temperatures, and
reports, for each run, how much of the consumed sugar's mass appears as
yeast, ethanol and the carbon dioxide made alongside that ethanol.

The conditions are the team's choice for this check, not a source: 120 g/L
of sugar, 0.5 g/L of starting yeast and 72 hours. They are written into the
output so the figures cannot be read without them.

Glycerol is not modelled by the retired engine, so it cannot be counted.
Real fermentations make a few percent of their sugar into glycerol, which is
far too little to explain the shortfall recorded here.

Run `python -m legacy.measure_closure` to rewrite the recorded finding that
the Engine 1 holding page reads. tests/legacy/engine1/ re-measures and fails
if the recorded file no longer matches the retired engine.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from legacy.engine1.parameters import ENGINE1_PARAMETERS
from legacy.engine1.sweep import (
    SEED_CULTURE_BIOMASS_G_PER_L,
    SUGAR_G_PER_100G_TO_G_PER_L,
    run_batch_fermentation,
)

RECORDED_FINDING = Path(__file__).resolve().parent.parent / "engine1" / "retirement_findings.json"

INITIAL_SUGAR_G_PER_L = 120.0
STARTING_YEAST_G_PER_L = 0.5
DURATION_HOURS = 72.0
TEMPERATURES_C = (20.0, 25.0, 30.0, 35.0, 40.0)

# Molar-mass ratio of CO2 to ethanol: each ethanol made alongside CO2 by
# fermentation of glucose (C6H12O6 -> 2 C2H5OH + 2 CO2).
CO2_PER_ETHANOL = 44.009 / 46.068
# Two ethanol per glucose: the chemical maximum yield of ethanol from glucose.
GAY_LUSSAC_MAXIMUM_G_PER_G = 2 * 46.068 / 180.156

# A run counts as finished when less than this much sugar is left at the end.
FINISHED_BELOW_RESIDUAL_SUGAR_G_PER_L = 1.0

DECIMALS = 4


def _cited_ethanol_yield() -> float:
    for parameter in ENGINE1_PARAMETERS:
        if parameter.symbol == "Yps" and parameter.value is not None:
            return parameter.value
    raise LookupError("the retired engine no longer carries a cited ethanol yield (Yps)")


def measure() -> dict[str, Any]:
    """The retired engine's mass accounting, from the engine itself."""
    sugar_g_per_100g = INITIAL_SUGAR_G_PER_L / SUGAR_G_PER_100G_TO_G_PER_L
    inoculum_percent = 100.0 * STARTING_YEAST_G_PER_L / SEED_CULTURE_BIOMASS_G_PER_L

    runs = []
    for temperature in TEMPERATURES_C:
        run = run_batch_fermentation(temperature, sugar_g_per_100g, inoculum_percent, DURATION_HOURS)
        sugar_used = run.sugar_g_per_l[0] - run.sugar_g_per_l[-1]
        yeast_made = run.biomass_g_per_l[-1] - run.biomass_g_per_l[0]
        ethanol = run.ethanol_g_per_l[-1]
        accounted = yeast_made + ethanol * (1.0 + CO2_PER_ETHANOL)
        runs.append(
            {
                "temperature_c": float(temperature),
                "finished": bool(run.sugar_g_per_l[-1] < FINISHED_BELOW_RESIDUAL_SUGAR_G_PER_L),
                "sugar_left_g_per_l": round(max(run.sugar_g_per_l[-1], 0.0), DECIMALS),
                "ethanol_g_per_l": round(ethanol, DECIMALS),
                "yeast_made_g_per_l": round(yeast_made, DECIMALS),
                "ethanol_yield_g_per_g": round(ethanol / sugar_used, DECIMALS),
                "sugar_mass_accounted_for": round(accounted / sugar_used, DECIMALS),
            }
        )

    return {
        "what": (
            "How much of the consumed sugar's mass the retired Engine 1 accounts for as yeast, "
            "ethanol and the carbon dioxide made alongside that ethanol. Model output of the "
            "retired engine, computed by the team; not a measurement of any real fermentation."
        ),
        "computed_on": "2026-10-19",
        "conditions": {
            "initial_sugar_g_per_l": INITIAL_SUGAR_G_PER_L,
            "starting_yeast_g_per_l": STARTING_YEAST_G_PER_L,
            "duration_hours": DURATION_HOURS,
            "source_of_conditions": "chosen by the team for this check; not taken from a paper",
        },
        "cited_ethanol_yield_g_per_g": _cited_ethanol_yield(),
        "chemical_maximum_ethanol_yield_g_per_g": round(GAY_LUSSAC_MAXIMUM_G_PER_G, DECIMALS),
        "finished_below_residual_sugar_g_per_l": FINISHED_BELOW_RESIDUAL_SUGAR_G_PER_L,
        "runs": runs,
    }


def main() -> None:
    RECORDED_FINDING.write_text(json.dumps(measure(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {RECORDED_FINDING}")


if __name__ == "__main__":
    main()
