"""The one function the shell hands to the Lab data app, so that Lab data can show a simulation without importing Engine 1.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under Apache-2.0). It runs the batch kinetics model
(ported from synova-v7, the team's browser prototype) with its cited values, unchanged, at the conditions given, and returns the
predicted time course as plain lists. Nothing is fitted to anything: the cited values are never adjusted.
"""

from __future__ import annotations

from engine1.parameters import params_from_config
from engine1.simulate import Conditions, simulate_conditions
from engine1.view import _environment


def simulate_course(
    temperature_c: float, initial_sugar_g_per_l: float, initial_biomass_g_per_l: float, hours: float
) -> dict[str, list[float]]:
    """The predicted biomass, sugar, ethanol and glycerol (g/L) over `hours`, or a Refusal from the simulate seam."""
    env, kinetics, _ = _environment()
    course = simulate_conditions(
        Conditions(temperature_c, initial_sugar_g_per_l, initial_biomass_g_per_l, hours), params_from_config(kinetics), env
    )
    return {
        "time_h": [float(x) for x in course.t],
        "biomass_g_per_l": [float(x) for x in course.biomass],
        "sugar_g_per_l": [float(x) for x in course.sugar],
        "ethanol_g_per_l": [float(x) for x in course.ethanol],
        "glycerol_g_per_l": [float(x) for x in course.glycerol],
    }
