"""The dense grid sweep over Engine 1's three decision variables.

See docs/ARCHITECTURE.md ("The conditions optimizer"): a plain, dense,
deterministic grid - no hyperparameters, the whole response surface
rather than a lone argmax, and duration held at the request's fixed
horizon rather than searched. Titer, yield and productivity are kept as
three separate numbers and never scalarized (ADR-0004's discipline
against fusing separate evidence into one number applies here too).

Two conversions are modelling assumptions, not citations, and are kept
local to this module rather than added to `engine1.parameters`:

- `initial_sugar_g_per_100g` (g per 100 g of substrate) is read as
  approximately g per 100 mL and converted to g/L by multiplying by 10 -
  the standard treatment for an aqueous fermentation medium.
- `inoculum_percent` (% v/v of a seed culture) is converted to an initial
  biomass concentration via an assumed seed-culture density. No cited
  source gives this density (see `engine1.bounds` - the sugar bound
  itself is already a stated gap for the same underlying reason), so a
  round, explicitly-labelled value is used rather than one dressed up as
  measured.
"""

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

from legacy.engine1.kinetics import V_MAX, batch_fermentation_rhs, specific_production_rate
from legacy.engine1.schemas import GridSpecification, VariableGrid

SEED_CULTURE_BIOMASS_G_PER_L = 5.0
SUGAR_G_PER_100G_TO_G_PER_L = 10.0
TIME_COURSE_POINTS = 100

# A run is reported as stalled - sugar left untouched by a fermentation that
# has effectively stopped, rather than one that simply needs more time - only
# when both hold: meaningful sugar remains, and ethanol production has
# dropped to a small fraction of its unrestricted rate. See engine1.notes'
# LUMPED_TOTAL_SUGAR limitation: this can only ever detect a stall the model
# is capable of representing (ethanol or substrate inhibition), never a
# fructose-residual stall.
STALL_RESIDUAL_SUGAR_FRACTION = 0.05
STALL_PRODUCTION_RATE_FRACTION = 0.01


def grid_values(variable: VariableGrid) -> list[float]:
    """The inclusive set of grid points a `low`/`high`/`step` triple
    describes, tolerant of floating-point step accumulation."""

    steps = round((variable.high - variable.low) / variable.step)
    return [variable.low + i * variable.step for i in range(steps + 1)]


@dataclass(frozen=True)
class FermentationRun:
    temperature_c: float
    initial_sugar_g_per_100g: float
    inoculum_percent: float
    time_hours: list[float]
    biomass_g_per_l: list[float]
    sugar_g_per_l: list[float]
    ethanol_g_per_l: list[float]

    @property
    def titer_g_per_l(self) -> float:
        return self.ethanol_g_per_l[-1]

    @property
    def yield_g_per_g(self) -> float:
        sugar_consumed = self.sugar_g_per_l[0] - self.sugar_g_per_l[-1]
        if sugar_consumed <= 0.0:
            return 0.0
        return self.titer_g_per_l / sugar_consumed

    @property
    def productivity_g_per_l_per_h(self) -> float:
        duration = self.time_hours[-1]
        if duration <= 0.0:
            return 0.0
        return self.titer_g_per_l / duration

    @property
    def residual_sugar_g_per_l(self) -> float:
        return self.sugar_g_per_l[-1]

    @property
    def stalled(self) -> bool:
        """True when the fermentation has effectively stopped with sugar
        still left, rather than merely running out of horizon while still
        progressing quickly."""

        initial_sugar = self.sugar_g_per_l[0]
        if initial_sugar <= 0.0:
            return False

        residual_fraction = self.residual_sugar_g_per_l / initial_sugar
        if residual_fraction <= STALL_RESIDUAL_SUGAR_FRACTION:
            return False

        rate = specific_production_rate(self.residual_sugar_g_per_l, self.ethanol_g_per_l[-1])
        return bool(rate <= STALL_PRODUCTION_RATE_FRACTION * V_MAX)


def run_batch_fermentation(
    temperature_c: float,
    initial_sugar_g_per_100g: float,
    inoculum_percent: float,
    duration_hours: float,
) -> FermentationRun:
    """Integrates the Ghose-Tyagi batch fermentation ODE at one grid
    point over the fixed horizon, returning its full time-course."""

    sugar0 = initial_sugar_g_per_100g * SUGAR_G_PER_100G_TO_G_PER_L
    biomass0 = (inoculum_percent / 100.0) * SEED_CULTURE_BIOMASS_G_PER_L
    ethanol0 = 0.0

    evaluation_times = np.linspace(0.0, duration_hours, TIME_COURSE_POINTS)
    solution = solve_ivp(
        batch_fermentation_rhs,
        t_span=(0.0, duration_hours),
        y0=(biomass0, sugar0, ethanol0),
        args=(temperature_c,),
        t_eval=evaluation_times,
        method="LSODA",
    )

    biomass, sugar, ethanol = solution.y
    return FermentationRun(
        temperature_c=temperature_c,
        initial_sugar_g_per_100g=initial_sugar_g_per_100g,
        inoculum_percent=inoculum_percent,
        time_hours=list(solution.t),
        biomass_g_per_l=list(biomass),
        sugar_g_per_l=list(sugar),
        ethanol_g_per_l=list(ethanol),
    )


def _surface_point(run: FermentationRun) -> dict:
    return {
        "temperature_c": run.temperature_c,
        "initial_sugar_g_per_100g": run.initial_sugar_g_per_100g,
        "inoculum_percent": run.inoculum_percent,
        "titer_g_per_l": run.titer_g_per_l,
        "yield_g_per_g": run.yield_g_per_g,
        "productivity_g_per_l_per_h": run.productivity_g_per_l_per_h,
        "residual_sugar_g_per_l": run.residual_sugar_g_per_l,
        "stalled": run.stalled,
    }


def _time_course(run: FermentationRun) -> list[dict]:
    return [
        {
            "time_hours": t,
            "biomass_g_per_l": x,
            "sugar_g_per_l": s,
            "ethanol_g_per_l": p,
        }
        for t, x, s, p in zip(
            run.time_hours, run.biomass_g_per_l, run.sugar_g_per_l, run.ethanol_g_per_l
        )
    ]


def sweep(spec: GridSpecification) -> tuple[list[dict], list[dict], list[dict]]:
    """Runs every grid combination and returns the response surface, the
    titer-ordered ranking, and the time-course at the top-ranked point."""

    runs = [
        run_batch_fermentation(temperature_c, initial_sugar, inoculum, spec.duration_hours)
        for temperature_c in grid_values(spec.temperature_c)
        for initial_sugar in grid_values(spec.initial_sugar_g_per_100g)
        for inoculum in grid_values(spec.inoculum_percent)
    ]

    response_surface = [_surface_point(run) for run in runs]
    ranked_runs = sorted(runs, key=lambda run: run.titer_g_per_l, reverse=True)
    ranking = [_surface_point(run) for run in ranked_runs]
    time_course = _time_course(ranked_runs[0])

    return response_surface, ranking, time_course
