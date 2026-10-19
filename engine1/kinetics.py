"""Specific rates and the batch equations.

Ported from synova-v7, the team's browser prototype (packages/core/src/
kinetics.ts), which in turn follows the team's earlier Python model. Copyright
iGEM Team Al-Nahrain-IRAQ 2026, licensed under Apache-2.0.

State vector y = [X, S, P, G, C, Sc], all in g/L:
biomass (dry weight), sugar, ethanol, glycerol, cumulative CO2 and cumulative
sugar consumed. The last two are check states: they are not inputs to the
other four, and they let a test confirm that the sugar that left is the sugar
that was accounted for.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from engine1.parameters import CO2_PER_ETHANOL, KineticParams

STATE_NAMES = ("biomass", "sugar", "ethanol", "glycerol", "co2", "sugar_consumed")


@dataclass(frozen=True)
class Rates:
    mu: float  # specific growth rate, 1/h
    qS: float  # specific sugar uptake, g sugar per g dry weight per h
    qP: float  # specific ethanol production, g per g dry weight per h
    qG: float  # specific glycerol production, g per g dry weight per h


def specific_rates(S: float, P: float, p: KineticParams) -> Rates:
    """Specific rates at sugar S and ethanol P (g/L).

        mu = mu_max * S / (Ks + S + S^2/Ki_S) * max(0, 1 - P/Pmax_x)^n_x
        qS = mu/Yxs + m_s * max(0, 1 - P/Pmax_p)^n_p * S/(Ks + S)
        qP = Yps * qS,   qG = Ygs * qS

    The Monod factor S/(Ks + S) on the maintenance term is the prototype's
    stated deviation from Pirt (1965): it stops the maintenance demand once the
    sugar has run out.
    """
    S = max(S, 0.0)
    inh_x = max(0.0, 1 - P / p.Pmax_x) ** p.n_x
    uptake = S / (p.Ks + S + S * S / p.Ki_S) if S > 0 else 0.0
    mu = p.mu_max * uptake * inh_x
    inh_p = max(0.0, 1 - P / p.Pmax_p) ** p.n_p
    m_eff = p.m_s * inh_p * (S / (p.Ks + S) if S > 0 else 0.0)
    qS = mu / p.Yxs + m_eff
    return Rates(mu=mu, qS=qS, qP=p.Yps * qS, qG=p.Ygs * qS)


def batch_rhs(p: KineticParams) -> Callable[[float, NDArray[np.float64]], NDArray[np.float64]]:
    """The right-hand side dy/dt of the batch equations for fixed parameters."""

    def rhs(_t: float, y: NDArray[np.float64]) -> NDArray[np.float64]:
        X = max(float(y[0]), 0.0)
        r = specific_rates(float(y[1]), float(y[2]), p)
        return np.array(
            [
                (r.mu - p.kd) * X,
                -r.qS * X,
                r.qP * X,
                r.qG * X,
                r.qP * X * CO2_PER_ETHANOL,
                r.qS * X,
            ]
        )

    return rhs
