"""The temperature model.

Ported from synova-v7, the team's browser prototype (packages/core/src/
environment.ts). Copyright iGEM Team Al-Nahrain-IRAQ 2026, licensed under
Apache-2.0.

Temperature scales the maximum growth rate and nothing else. That is why the
model can show temperature changing how fast a batch finishes and can never
show it changing how much ethanol a finished batch makes.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from engine1.parameters import KineticParams, Refusal


@dataclass(frozen=True)
class CardinalTemps:
    T_min: float
    T_opt: float
    T_max: float


def ctmi(T: float, c: CardinalTemps) -> float:
    """Rosso cardinal-temperature model: 1 at T_opt, 0 at or outside
    [T_min, T_max]. Form: Rosso, Lobry and Flandrois (1993), J Theor Biol
    162:447-463, doi:10.1006/jtbi.1993.1099."""
    if T <= c.T_min or T >= c.T_max:
        return 0.0
    num = (T - c.T_max) * (T - c.T_min) ** 2
    den = (c.T_opt - c.T_min) * (
        (c.T_opt - c.T_min) * (T - c.T_opt) - (c.T_opt - c.T_max) * (c.T_opt + c.T_min - 2 * T)
    )
    return num / den


def working_cardinals(env: dict[str, Any]) -> CardinalTemps:
    """The working cardinal temperatures: CEN.PK113-7D's own fit, Table 1 of
    Lip et al. (2020), the strain behind the growth and yield values. The fit
    was made on growth in aerobic microtiter plates on 7.5 g/L glucose."""
    t = env["temperature"]
    return CardinalTemps(T_min=float(t["T_min"]["value"]), T_opt=float(t["T_opt"]["value"]), T_max=float(t["T_max"]["value"]))


def cardinal_spreads(env: dict[str, Any]) -> CardinalTemps:
    """The standard deviations Table 1 gives for the three cardinal temperatures
    (each from three independent fits), for the Monte Carlo draws in engine1/uncertainty.py."""
    t = env["temperature"]
    return CardinalTemps(T_min=float(t["T_min"]["sd"]), T_opt=float(t["T_opt"]["sd"]), T_max=float(t["T_max"]["sd"]))


def apply_temperature(p: KineticParams, T: float, cardinals: CardinalTemps, mu_max_reference_T: float) -> KineticParams:
    """Scale mu_max for temperature T, normalised to the temperature it was
    measured at, so that at that temperature it is unchanged. At or outside
    [T_min, T_max] the result is zero growth: a prediction to show, not an
    error."""
    ref = ctmi(mu_max_reference_T, cardinals)
    if ref <= 0:
        raise Refusal(
            [f"The temperature the growth rate was measured at, {mu_max_reference_T:g} °C, lies outside the temperature model's range."]
        )
    return replace(p, mu_max=p.mu_max * ctmi(T, cardinals) / ref)


def no_growth_at(T: float, cardinals: CardinalTemps) -> bool:
    return ctmi(T, cardinals) <= 0
