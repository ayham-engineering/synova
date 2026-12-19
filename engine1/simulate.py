"""Simulate one batch fermentation and summarise it.

Ported from synova-v7, the team's browser prototype (packages/core/src/
simulate.ts). Copyright iGEM Team Al-Nahrain-IRAQ 2026, licensed under
Apache-2.0.

This is the simulate seam: parameters and conditions go in, a time course or
a refusal comes out. Nothing in between is clipped or rescaled to make a run
possible.

Solver. The equations are stiff near the moment the sugar runs out (the
uptake term switches from saturated to sugar-limited within a fraction of an
hour), so the implicit Radau method of scipy's solve_ivp is used. It is also
the method the prototype's reference output was produced with, which is what
the port-fidelity test needs. Tolerances are fixed here and are not adjusted
per run.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from engine1.environment import CardinalTemps, apply_temperature
from engine1.kinetics import batch_rhs, specific_rates
from engine1.parameters import KineticParams, Refusal, validate_params, YPS_THEORETICAL_MAX

SOLVER_METHOD = "Radau"
RTOL = 1e-8
ATOL = 1e-10
# The looser tolerances the prototype used for its uncertainty runs. Only the Monte Carlo draws
# use them; the as-run prediction and the port-fidelity check keep RTOL and ATOL above.
DRAW_RTOL = 1e-6
DRAW_ATOL = 1e-8

# Sugar at or below this counts as depleted. It is a definition taken from the
# prototype, not a measured value; the page and the docs say so.
DEPLETION_THRESHOLD_G_L = 1.0

# The points a page run reports. The prototype used 241 for a run under user
# conditions and 289 for its reference output (72 h at 0.25 h).
PAGE_POINTS = 241

# A technical limit, not a scientific one: it keeps one request from tying up
# the server. Real batches in the project's sources run well inside it.
MAX_RUN_HOURS = 1000.0

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class Conditions:
    temperature_C: float
    initial_sugar_g_L: float
    inoculum_g_L: float
    duration_h: float


@dataclass(frozen=True)
class TimeCourse:
    t: FloatArray
    biomass: FloatArray
    sugar: FloatArray
    ethanol: FloatArray
    glycerol: FloatArray
    co2: FloatArray
    sugar_consumed: FloatArray
    mu: FloatArray


@dataclass(frozen=True)
class Environment:
    cardinals: CardinalTemps
    mu_max_reference_T: float


def simulate_batch(
    *,
    S0: float,
    X0: float,
    t_end: float,
    params: KineticParams,
    n_points: int = 289,
    P0: float = 0.0,
    G0: float = 0.0,
    rtol: float = RTOL,
    atol: float = ATOL,
) -> TimeCourse:
    """Simulate a batch with fixed parameters (no temperature scaling).

    Raises Refusal if the parameters break the mass balance or the Gay-Lussac
    limit, or if the starting amounts or run length cannot describe a batch.
    """
    # Imported here so the app does not load scipy (about 40 MB) until a batch is run.
    from scipy.integrate import solve_ivp

    validate_params(params)
    _check_batch_inputs(S0, X0, t_end)
    t_eval = np.linspace(0.0, t_end, n_points)
    y0 = np.array([X0, S0, P0, G0, 0.0, 0.0])
    sol = solve_ivp(
        batch_rhs(params), (0.0, t_end), y0, method=SOLVER_METHOD, t_eval=t_eval, rtol=rtol, atol=atol
    )
    if not sol.success:
        raise RuntimeError(f"The {SOLVER_METHOD} solver stopped at t={sol.t[-1] if len(sol.t) else 0:g} h: {sol.message}")
    y = sol.y
    mu = np.array([specific_rates(float(s), float(p), params).mu for s, p in zip(y[1], y[2], strict=True)])
    return TimeCourse(
        t=sol.t, biomass=y[0], sugar=y[1], ethanol=y[2], glycerol=y[3], co2=y[4], sugar_consumed=y[5], mu=mu
    )


def simulate_conditions(
    conditions: Conditions,
    params: KineticParams,
    env: Environment,
    n_points: int = PAGE_POINTS,
    rtol: float = RTOL,
    atol: float = ATOL,
) -> TimeCourse:
    """Simulate a batch under user conditions: temperature scales the growth
    rate, then the batch is solved."""
    effective = apply_temperature(params, conditions.temperature_C, env.cardinals, env.mu_max_reference_T)
    return simulate_batch(
        S0=conditions.initial_sugar_g_L,
        X0=conditions.inoculum_g_L,
        t_end=conditions.duration_h,
        params=effective,
        n_points=n_points,
        rtol=rtol,
        atol=atol,
    )


def _check_batch_inputs(S0: float, X0: float, t_end: float) -> None:
    if not math.isfinite(S0) or S0 <= 0:
        raise Refusal(["The initial sugar must be a number greater than zero, in grams per litre. Enter an amount above 0 g/L."], "initial_sugar_g_L")
    if not math.isfinite(X0) or X0 <= 0:
        raise Refusal(["The amount of yeast at the start must be a number greater than zero, in grams per litre. With no yeast nothing ferments, so enter an amount above 0 g/L."], "inoculum_g_L")
    if not math.isfinite(t_end) or t_end <= 0:
        raise Refusal(["The run length must be a number greater than zero, in hours. Enter a length above 0 h."], "duration_h")
    if t_end > MAX_RUN_HOURS:
        raise Refusal([f"The run length is limited to {MAX_RUN_HOURS:g} h so that one very long run cannot slow the tool down for everyone else. Enter a length of {MAX_RUN_HOURS:g} h or less."], "duration_h")


@dataclass(frozen=True)
class Metrics:
    final_ethanol_g_L: float
    # Ethanol at the moment the sugar is depleted, or at the end if it never is.
    ethanol_at_harvest_g_L: float
    # Grams of ethanol made per gram of sugar consumed over the whole run.
    yield_g_g: float
    yield_pct_theoretical: float
    # Ethanol made divided by the time to depletion (or the run length), g/L/h.
    productivity_g_L_h: float
    # First time the sugar is at or below the threshold; None if it never is.
    depletion_time_h: float | None
    residual_sugar_g_L: float
    # Fraction of the starting sugar consumed by the end of the run.
    conversion: float


def compute_metrics(tc: TimeCourse) -> Metrics:
    n = len(tc.t) - 1
    S0 = float(tc.sugar[0])
    P0 = float(tc.ethanol[0])
    P_end = float(tc.ethanol[n])
    S_end = max(float(tc.sugar[n]), 0.0)
    # A run that starts at or below the threshold never had sugar to deplete.
    # Calling it depleted at t = 0 would report zero productivity.
    if S0 <= DEPLETION_THRESHOLD_G_L:
        return Metrics(P_end, P_end, 0.0, 0.0, 0.0, None, S_end, 0.0)
    dep: float | None = None
    below = np.flatnonzero(tc.sugar <= DEPLETION_THRESHOLD_G_L)
    if below.size:
        i = int(below[0])
        s1, s2 = float(tc.sugar[i - 1]), float(tc.sugar[i])
        f = (s1 - DEPLETION_THRESHOLD_G_L) / (s1 - s2) if s1 != s2 else 1.0
        dep = float(tc.t[i - 1]) + f * float(tc.t[i] - tc.t[i - 1])
    consumed = S0 - S_end
    yield_gg = (P_end - P0) / consumed if consumed > 0 else 0.0
    horizon = dep if dep is not None else float(tc.t[n])
    p_at = P_end if dep is None else float(np.interp(dep, tc.t, tc.ethanol))
    return Metrics(
        final_ethanol_g_L=P_end,
        ethanol_at_harvest_g_L=p_at,
        yield_g_g=yield_gg,
        yield_pct_theoretical=100 * yield_gg / YPS_THEORETICAL_MAX,
        productivity_g_L_h=(p_at - P0) / horizon if horizon > 0 else 0.0,
        depletion_time_h=dep,
        residual_sugar_g_L=S_end,
        conversion=consumed / S0,
    )
