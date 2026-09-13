"""Enforces the cited measurement range on a grid specification.

See docs/ARCHITECTURE.md: "The search is hard-bounded to the cited
measurement range... an optimum outside those bounds is not reported at
all - not reported with a warning." A variable whose bound is still an
explicit gap (`engine1.bounds.DecisionVariableBounds.status == "gap"`,
currently `initial_sugar_g_per_100g`) has no cited range to enforce yet,
so it is left unvalidated rather than have a bound invented for it.
"""

from engine1.bounds import bounds_for
from engine1.schemas import GridSpecification

DECISION_VARIABLES = ("temperature_c", "initial_sugar_g_per_100g", "inoculum_percent")


class OutOfCitedBoundsError(Exception):
    """A grid reaches outside the cited measurement range for one variable."""

    def __init__(self, variable: str, low: float, high: float):
        self.variable = variable
        self.low = low
        self.high = high
        super().__init__(
            f"{variable} must fall within the cited measurement range "
            f"[{low}, {high}]; the requested grid reaches outside it."
        )


def validate_within_cited_bounds(spec: GridSpecification) -> None:
    """Raises `OutOfCitedBoundsError` for the first variable whose requested
    grid reaches outside its cited measurement range. Variables whose bound
    is still an unresolved gap are skipped."""

    for variable in DECISION_VARIABLES:
        bounds = bounds_for(variable)
        if bounds.status != "verified":
            continue

        assert bounds.low is not None and bounds.high is not None

        grid = getattr(spec, variable)
        if grid.low < bounds.low or grid.high > bounds.high:
            raise OutOfCitedBoundsError(variable, bounds.low, bounds.high)
