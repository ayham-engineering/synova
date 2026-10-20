"""Conditions optimizer: a grid search over temperature, initial sugar and inoculum, then a bounded refine.

Ported from synova-v7, the team's browser prototype (packages/core/src/optimize.ts).
Copyright iGEM Team Al-Nahrain-IRAQ 2026, licensed under Apache-2.0.

What is kept from the prototype: the grid followed by a pattern-search refine from the
best grid point, inoculum searched on a log scale, a run that leaves more sugar than the
user's limit counted as infeasible, a flat objective answered with no recommendation, and
a recommendation on a search bound flagged. What is left out: the economic objectives
(this model has no costs), the yield objective, and the one-at-a-time slices through the
optimum. What is changed: a time-to-depletion objective is added, the search is capped
at a fixed number of simulations and by a clock, and the answer is a short ranking.

Every point of the search is one as-run simulation with the cited values. Uncertainty
bands are worked out by the caller for the chosen optimum only. The search does not
vary the parameters, so it ranks conditions for the cited values; it does not say how
sure the ranking is.

Nothing here prices anything. No cost is attached to yeast, sugar, time or energy, so an
objective that is better with more of an input pushes that input to its upper bound.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace
from typing import Literal

from engine1.parameters import KineticParams
from engine1.simulate import PAGE_POINTS, Conditions, Environment, Metrics, compute_metrics, simulate_conditions

Objective = Literal["titre", "productivity", "time_to_depletion"]
OBJECTIVES: tuple[Objective, ...] = ("titre", "productivity", "time_to_depletion")
SEARCH_VARS = ("temperature_C", "initial_sugar_g_L", "inoculum_g_L")

# Below this relative spread over the feasible points, the model cannot tell the conditions apart.
# 0.5% is a team choice, agreed in the design questions; it has no published source.
FLAT_TOLERANCE = 0.005

# Grid points per variable, and the most simulations one request may run. A request is limited by
# a number of simulations (so the same request always gives the same answer) and, as a backstop, by a clock.
GRID_POINTS = {"temperature_C": 6, "initial_sugar_g_L": 6, "inoculum_g_L": 4}
MAX_REFINE_EVALUATIONS = 40
MAX_SIMULATIONS = GRID_POINTS["temperature_C"] * GRID_POINTS["initial_sugar_g_L"] * GRID_POINTS["inoculum_g_L"] + MAX_REFINE_EVALUATIONS
# One clock for a whole request: the search and the bands for its top result together.
MAX_SECONDS = 60.0
# A new best must beat the old one by more than this, so rounding noise cannot move the optimum.
IMPROVEMENT_EPSILON = 1e-12
# A best within this fraction of a search range's end counts as sitting on that end, and the refine stops
# when its steps are this fraction of the range.
EDGE_FRACTION = 1e-3
# The same number of points as a run on the page, so the value a ranking shows for a set of conditions is
# the value the page gives for them. (A coarser sample made a time until depletion differ by 0.2 h.)
SEARCH_POINTS = PAGE_POINTS
RANKING_LENGTH = 5


@dataclass(frozen=True)
class Bounds:
    low: float
    high: float


@dataclass(frozen=True)
class SearchRequest:
    objective: Objective
    temperature_C: Bounds
    initial_sugar_g_L: Bounds
    inoculum_g_L: Bounds
    duration_h: float
    max_residual_sugar_g_L: float | None

    def bounds(self, var: str) -> Bounds:
        return getattr(self, var)


@dataclass(frozen=True)
class Evaluation:
    conditions: Conditions
    # Larger is better for every objective (a time is negated); None when the objective has no number
    # for this run, such as a time to depletion for a run that never depletes.
    value: float | None
    feasible: bool
    metrics: Metrics


@dataclass(frozen=True)
class Optimum:
    objective: Objective
    evaluations: int
    # None when the objective is flat, or when no run was feasible.
    best: Evaluation | None
    ranking: tuple[Evaluation, ...]
    relative_spread: float
    flat: bool
    feasible_count: int
    searched: int
    could_not_run: int
    at_bound: tuple[str, ...]


def measure(metrics: Metrics, objective: Objective) -> float | None:
    """The objective as a number to maximise, or None if this run has none."""
    if objective == "titre":
        return metrics.final_ethanol_g_L
    if objective == "productivity":
        return metrics.productivity_g_L_h
    return None if metrics.depletion_time_h is None else -metrics.depletion_time_h


def shown_value(value: float, objective: Objective) -> float:
    """The objective in its own units: g/L, g/L/h or h."""
    return -value if objective == "time_to_depletion" else value


def _usable(e: Evaluation) -> bool:
    return e.feasible and e.value is not None and math.isfinite(e.value)


def _better(a: Evaluation, b: Evaluation | None) -> bool:
    if not _usable(a):
        return False
    return b is None or not _usable(b) or (a.value or 0.0) > (b.value or 0.0) + IMPROVEMENT_EPSILON


def _axis(var: str, bounds: Bounds, n: int) -> list[float]:
    lo, hi = bounds.low, bounds.high
    if hi <= lo or n < 2:
        return [lo]
    if _on_log_scale(var, bounds):  # two orders of magnitude: a log scale
        a, b = math.log(lo), math.log(hi)
        return [math.exp(a + (b - a) * i / (n - 1)) for i in range(n)]
    return [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def _on_log_scale(var: str, bounds: Bounds) -> bool:
    return var == "inoculum_g_L" and bounds.low > 0


def fraction_of_range(var: str, bounds: Bounds, value: float) -> float:
    """Where `value` sits between the ends of its search range, 0 at the lowest and 1 at the highest (on the scale the search uses)."""
    if _on_log_scale(var, bounds):
        return (math.log(value) - math.log(bounds.low)) / (math.log(bounds.high) - math.log(bounds.low))
    return (value - bounds.low) / (bounds.high - bounds.low)


class _Search:
    def __init__(self, request: SearchRequest, params: KineticParams, env: Environment, started: float) -> None:
        self.request, self.params, self.env = request, params, env
        self.evaluated: list[Evaluation] = []
        self.could_not_run = 0
        self.started = started

    def over_budget(self) -> bool:
        return len(self.evaluated) >= MAX_SIMULATIONS

    def evaluate(self, conditions: Conditions) -> Evaluation:
        if time.monotonic() - self.started > MAX_SECONDS:
            raise TimeoutError
        try:
            metrics = compute_metrics(simulate_conditions(conditions, self.params, self.env, n_points=SEARCH_POINTS))
        except RuntimeError:
            # The solver gave up on this point. It is counted and reported, never replaced by a guess.
            self.could_not_run += 1
            empty = Metrics(0.0, 0.0, 0.0, 0.0, 0.0, None, math.inf, 0.0)
            e = Evaluation(conditions, None, False, empty)
        else:
            limit = self.request.max_residual_sugar_g_L
            e = Evaluation(conditions, measure(metrics, self.request.objective), limit is None or metrics.residual_sugar_g_L <= limit, metrics)
        self.evaluated.append(e)
        return e


def _step(var: str, bounds: Bounds) -> float:
    n = GRID_POINTS[var]
    if _on_log_scale(var, bounds):
        return (math.log(bounds.high) - math.log(bounds.low)) / max(1, n - 1)
    return (bounds.high - bounds.low) / max(1, n - 1)


def _refine(search: _Search, best: Evaluation) -> Evaluation:
    """A pattern search from the best grid point; each probe is one simulation."""
    request = search.request
    log_axis = {v: _on_log_scale(v, request.bounds(v)) for v in SEARCH_VARS}
    step = {v: _step(v, request.bounds(v)) for v in SEARCH_VARS}
    while True:
        improved = False
        for var in SEARCH_VARS:
            for direction in (1, -1):
                if search.over_budget():
                    return best
                bounds = request.bounds(var)
                here = getattr(best.conditions, var)
                moved = here * math.exp(direction * step[var]) if log_axis[var] else here + direction * step[var]
                x = min(bounds.high, max(bounds.low, moved))
                if x == here:
                    continue
                e = search.evaluate(replace(best.conditions, **{var: x}))
                if _better(e, best):
                    best, improved = e, True
        if not improved:
            for var in SEARCH_VARS:
                step[var] /= 2
            tiny = {
                v: (math.log(request.bounds(v).high / request.bounds(v).low) if log_axis[v] else request.bounds(v).high - request.bounds(v).low) * EDGE_FRACTION
                for v in SEARCH_VARS
            }
            # A variable whose range has no width cannot move, so it never holds the refine open.
            if all(step[v] < tiny[v] or tiny[v] == 0 for v in SEARCH_VARS):
                break
    return best


def _ranking(grid: list[Evaluation], start: Evaluation, best: Evaluation) -> tuple[Evaluation, ...]:
    """The refined best first, then the best other grid points. The grid point the refine started from is left out,
    because the refined best is at least as good and sits next to it; the grid keeps the rows well apart."""
    others = sorted((e for e in grid if _usable(e) and e is not start), key=lambda e: -(e.value or 0.0))
    return (best, *others[: RANKING_LENGTH - 1])


def optimize(request: SearchRequest, params: KineticParams, env: Environment, started: float | None = None) -> Optimum:
    """Search the three conditions for the best value of one objective.

    `started` is when the request's clock began (time.monotonic()); a search that runs past MAX_SECONDS from it
    raises TimeoutError, never a partial answer."""
    search = _Search(request, params, env, time.monotonic() if started is None else started)
    axes = {v: _axis(v, request.bounds(v), GRID_POINTS[v]) for v in SEARCH_VARS}
    grid = [
        search.evaluate(Conditions(t, s, x, request.duration_h))
        for t in axes["temperature_C"]
        for s in axes["initial_sugar_g_L"]
        for x in axes["inoculum_g_L"]
    ]
    start: Evaluation | None = None
    for e in grid:
        if _better(e, start):
            start = e
    best = _refine(search, start) if start is not None else None

    grid_usable = [e for e in grid if _usable(e)]
    # The spread is read over every feasible run the search tried, refine runs included.
    values = [e.value for e in search.evaluated if _usable(e) and e.value is not None]
    scale = max((abs(v) for v in values), default=0.0)
    spread = (max(values) - min(values)) / scale if values and scale > 0 else 0.0
    # With one usable point the spread is zero because only one set of conditions is admissible, not because the model cannot tell them apart.
    flat = len(values) > 1 and spread < FLAT_TOLERANCE
    chosen = None if flat else best
    at_bound: tuple[str, ...] = ()
    if chosen is not None:
        at_bound = tuple(
            v for v in SEARCH_VARS
            if request.bounds(v).high > request.bounds(v).low
            and not EDGE_FRACTION <= fraction_of_range(v, request.bounds(v), getattr(chosen.conditions, v)) <= 1 - EDGE_FRACTION
        )
    return Optimum(
        objective=request.objective,
        evaluations=len(search.evaluated),
        best=chosen,
        ranking=_ranking(grid, start, chosen) if chosen is not None and start is not None else (),
        relative_spread=spread,
        flat=flat,
        feasible_count=len(grid_usable),
        searched=len(grid),
        could_not_run=search.could_not_run,
        at_bound=at_bound,
    )
