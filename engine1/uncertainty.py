"""Seeded Monte Carlo bands and the paired comparison of two scenarios.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under
Apache-2.0). It calls the simulate seam, which was ported from synova-v7, the
team's browser prototype, but nothing in this module is ported.

Each draw is one complete parameter set. A parameter whose source prints a
standard deviation is drawn from a normal distribution centred on the cited
value; one whose source prints a range is drawn uniformly across it; the
cardinal temperatures are drawn normally with the standard deviations of Table 1
of Lip et al. (2020). A parameter with no published spread is held at its value
in every draw and is listed, because the bands therefore understate the real
uncertainty. Nothing here widens a spread to make the bands look safer, and a
draw the model refuses is counted and left out, never clipped to fit.

Reproducibility. Each parameter has its own random stream, derived from the seed
and the parameter's fixed place in CANONICAL_KEYS, so the same seed gives the same
draws, and holding one more parameter fixed does not change the draws of the others.

A paired comparison runs both scenarios on the same draws and reports the
difference worked out draw by draw, so the effect of the parameters being uncertain
cancels in the part the two scenarios share.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, replace
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

from engine1.environment import CardinalTemps, cardinal_spreads, working_cardinals
from engine1.parameters import PARAM_KEYS, KineticParams, Refusal
from engine1.simulate import DRAW_ATOL, DRAW_RTOL, Conditions, Environment, TimeCourse, compute_metrics, simulate_conditions

FloatArray = NDArray[np.float64]

CARDINAL_KEYS = ("T_min", "T_opt", "T_max")
# The fixed order that decides which random stream a parameter gets.
CANONICAL_KEYS = PARAM_KEYS + CARDINAL_KEYS

DEFAULT_SEED = 2026
DEFAULT_DRAWS = 100
# Too few draws make a 5th and 95th percentile meaningless; the upper limit is a technical one,
# because every draw is a full solve and one request must not tie up the server.
MIN_DRAWS = 20
MAX_DRAWS = 200
LOW_PERCENT, HIGH_PERCENT = 5, 95

# The curves and the summary numbers that are kept for every draw.
CURVES = ("biomass", "sugar", "ethanol", "glycerol")
METRICS = ("depletion_time_h", "final_ethanol_g_L", "final_biomass_g_L")


@dataclass(frozen=True)
class Spread:
    """How one parameter is drawn. `normal` uses mean and sd, `uniform` uses low and high."""

    key: str
    kind: Literal["normal", "uniform"]
    mean: float | None = None
    sd: float | None = None
    low: float | None = None
    high: float | None = None


@dataclass(frozen=True)
class HeldFixed:
    """A parameter that is the same in every draw. `reason` is "no_published_spread" or "typed"."""

    key: str
    value: float
    reason: str


@dataclass(frozen=True)
class SpreadPlan:
    varied: tuple[Spread, ...]
    held_fixed: tuple[HeldFixed, ...]


def plan_from_config(kinetics: dict[str, Any], env_config: dict[str, Any], typed: set[str] | frozenset[str] = frozenset()) -> SpreadPlan:
    """What is drawn and what is held fixed, read from the records' own published spreads.

    A value the user typed has no published spread, so it is held fixed whatever the config says."""
    varied: list[Spread] = []
    held: list[HeldFixed] = []
    for key in PARAM_KEYS:
        spec = kinetics["parameters"][key]
        spread = spec["uncertainty"]
        if key in typed:
            held.append(HeldFixed(key, float(spec["value"]), "typed"))
        elif spread["kind"] == "sd":
            varied.append(Spread(key, "normal", mean=float(spec["value"]), sd=float(spread["value"])))
        elif spread["kind"] == "range":
            varied.append(Spread(key, "uniform", low=float(spread["low"]), high=float(spread["high"])))
        else:
            held.append(HeldFixed(key, float(spec["value"]), "no_published_spread"))
    centres, sds = working_cardinals(env_config), cardinal_spreads(env_config)
    for key in CARDINAL_KEYS:
        varied.append(Spread(key, "normal", mean=getattr(centres, key), sd=getattr(sds, key)))
    return SpreadPlan(tuple(varied), tuple(held))


@dataclass(frozen=True)
class DrawSet:
    seed: int
    n: int
    values: dict[str, FloatArray]


def draw(plan: SpreadPlan, seed: int, n: int) -> DrawSet:
    """`n` draws of every varied parameter. The same seed gives the same numbers."""
    values: dict[str, FloatArray] = {}
    for spread in plan.varied:
        rng = np.random.default_rng([seed, CANONICAL_KEYS.index(spread.key)])
        if spread.kind == "normal":
            assert spread.mean is not None and spread.sd is not None
            values[spread.key] = rng.normal(spread.mean, spread.sd, n)
        else:
            assert spread.low is not None and spread.high is not None
            values[spread.key] = rng.uniform(spread.low, spread.high, n)
    return DrawSet(seed, n, values)


def draw_inputs(params: KineticParams, cardinals: CardinalTemps, draws: DrawSet, i: int) -> tuple[KineticParams, CardinalTemps]:
    """Draw `i` laid over the base values: drawn numbers replace theirs and nothing else changes."""
    changes = {key: float(values[i]) for key, values in draws.values.items()}
    kinetic = {k: v for k, v in changes.items() if k in PARAM_KEYS}
    cardinal = {k: v for k, v in changes.items() if k in CARDINAL_KEYS}
    return replace(params, **kinetic), replace(cardinals, **cardinal)


@dataclass(frozen=True)
class RefusedDraw:
    draw: int
    reason: str


@dataclass(frozen=True)
class Ensemble:
    """The draws that ran, in draw order. Row `r` of every array is draw `used[r]`."""

    seed: int
    n_requested: int
    draws: DrawSet
    used: NDArray[np.int_]
    refused: tuple[RefusedDraw, ...]
    t: FloatArray
    curves: dict[str, FloatArray]
    metrics: dict[str, FloatArray]

    def band(self, name: str) -> tuple[FloatArray, FloatArray, FloatArray]:
        """The 5th percentile, the median and the 95th percentile of one curve at every time."""
        low, median, high = np.percentile(self.curves[name], [LOW_PERCENT, 50, HIGH_PERCENT], axis=0)
        return low, median, high


def _check_cardinals(c: CardinalTemps) -> str | None:
    if not c.T_min < c.T_opt < c.T_max:
        return (
            f"This draw has the lowest, best and highest growth temperatures at {c.T_min:.2f}, {c.T_opt:.2f} and {c.T_max:.2f} °C, "
            "which are not in increasing order, so the temperature curve is undefined. The draw was left out."
        )
    return None


def _run_one(conditions: Conditions, params: KineticParams, env: Environment, draws: DrawSet, i: int) -> TimeCourse | RefusedDraw:
    drawn_params, drawn_cardinals = draw_inputs(params, env.cardinals, draws, i)
    problem = _check_cardinals(drawn_cardinals)
    if problem is not None:
        return RefusedDraw(i, problem)
    try:
        return simulate_conditions(
            conditions, drawn_params, replace(env, cardinals=drawn_cardinals), rtol=DRAW_RTOL, atol=DRAW_ATOL
        )
    except Refusal as refusal:
        return RefusedDraw(i, " ".join(refusal.reasons) + " The draw was left out.")


def _ensemble(draws: DrawSet, results: dict[int, TimeCourse], refused: list[RefusedDraw], keep: list[int]) -> Ensemble:
    first = results[keep[0]]
    metrics = {name: np.empty(len(keep)) for name in METRICS}
    for row, i in enumerate(keep):
        m = compute_metrics(results[i])
        metrics["depletion_time_h"][row] = np.nan if m.depletion_time_h is None else m.depletion_time_h
        metrics["final_ethanol_g_L"][row] = m.final_ethanol_g_L
        metrics["final_biomass_g_L"][row] = float(results[i].biomass[-1])
    return Ensemble(
        seed=draws.seed,
        n_requested=draws.n,
        draws=draws,
        used=np.array(keep, dtype=int),
        refused=tuple(refused),
        t=first.t,
        curves={name: np.array([getattr(results[i], name) for i in keep]) for name in CURVES},
        metrics=metrics,
    )


def check_request(seed: int, n: int) -> None:
    if not MIN_DRAWS <= n <= MAX_DRAWS:
        raise Refusal(
            [f"The number of draws must be between {MIN_DRAWS} and {MAX_DRAWS}: fewer than {MIN_DRAWS} cannot give a stable 5th and 95th percentile, "
             f"and more than {MAX_DRAWS} would slow the tool down for everyone else. Enter a whole number from {MIN_DRAWS} to {MAX_DRAWS}."],
            "draws",
        )
    if seed < 0:
        raise Refusal(["The random seed must be a whole number of zero or more. Enter a number such as 2026."], "seed")


def _no_draws_ran(refused: list[RefusedDraw], n: int) -> Refusal:
    return Refusal([f"None of the {n} draws could be run, for example: {refused[0].reason} Check the parameter spreads."])


def run_ensemble(
    conditions: Conditions, params: KineticParams, env: Environment, plan: SpreadPlan, seed: int, n: int, deadline: float | None = None
) -> Ensemble:
    """The batch under `n` seeded draws of the parameters with a published spread.

    `deadline` is a time.monotonic() value; passing it raises TimeoutError instead of returning bands that stopped part way."""
    check_request(seed, n)
    draws = draw(plan, seed, n)
    results: dict[int, TimeCourse] = {}
    refused: list[RefusedDraw] = []
    for i in range(n):
        if deadline is not None and time.monotonic() > deadline:
            raise TimeoutError
        outcome = _run_one(conditions, params, env, draws, i)
        if isinstance(outcome, RefusedDraw):
            refused.append(outcome)
        else:
            results[i] = outcome
    if not results:
        raise _no_draws_ran(refused, n)
    return _ensemble(draws, results, refused, sorted(results))


@dataclass(frozen=True)
class Comparison:
    """Two scenarios on the same draws. `difference[name]` is B minus A, draw by draw."""

    seed: int
    n_requested: int
    draws: DrawSet
    used: NDArray[np.int_]
    refused: tuple[RefusedDraw, ...]
    a: Ensemble
    b: Ensemble
    difference: dict[str, FloatArray]
    # How many draws each difference is defined for (a depletion time needs both batches to reach it).
    defined: dict[str, int]


def compare(a: Conditions, b: Conditions, params: KineticParams, env: Environment, plan: SpreadPlan, seed: int, n: int) -> Comparison:
    """Scenario B against scenario A on the same draws. A draw either scenario refuses is left out of both."""
    check_request(seed, n)
    draws = draw(plan, seed, n)
    results_a: dict[int, TimeCourse] = {}
    results_b: dict[int, TimeCourse] = {}
    refused: list[RefusedDraw] = []
    for i in range(n):
        out_a = _run_one(a, params, env, draws, i)
        out_b = _run_one(b, params, env, draws, i)
        if isinstance(out_a, RefusedDraw):
            refused.append(out_a)
        elif isinstance(out_b, RefusedDraw):
            refused.append(out_b)
        else:
            results_a[i], results_b[i] = out_a, out_b
    if not results_a:
        raise _no_draws_ran(refused, n)
    keep = sorted(results_a)
    ensemble_a = _ensemble(draws, results_a, refused, keep)
    ensemble_b = _ensemble(draws, results_b, refused, keep)
    difference = {name: ensemble_b.metrics[name] - ensemble_a.metrics[name] for name in METRICS}
    defined = {name: int(np.count_nonzero(~np.isnan(values))) for name, values in difference.items()}
    return Comparison(seed, n, draws, ensemble_a.used, tuple(refused), ensemble_a, ensemble_b, difference, defined)


def summarise(values: FloatArray) -> tuple[float, float, float]:
    """The 5th percentile, median and 95th percentile, leaving out undefined (NaN) values."""
    kept = values[~np.isnan(values)]
    if kept.size == 0:
        return (float("nan"),) * 3
    low, median, high = np.percentile(kept, [LOW_PERCENT, 50, HIGH_PERCENT])
    return float(low), float(median), float(high)
