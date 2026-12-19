"""Maximum specific growth rate by Trivellin et al.'s method: a smoothing spline on log signal.

Trivellin, Rugbjerg and Olsson (2023, doi:10.26508/lsa.202302215) computed µmax with the R package
growthrates' `all_splines(value ~ timeh | ..., spar = 0.7)` and set µmax to zero where the fit's r²
was below 0.985 (their `scripts/strain_phenotype_calc.Rmd`, MIT). That function fits a cubic
smoothing spline to the log-transformed signal and reports the steepest slope of the fitted curve.

This module is written from published documentation and R's documented return values: the R `smooth.spline` help page (the criterion, the
spar to lambda relation, the knot rule in outline), the growthrates help pages and the authors' script. No GPL
source was read or translated; ADR-0010 lists the documents. Two things the documents leave open or state
differently from what R returns were settled by reading R's documented return values (`fit$knot`, `ratio`,
`lambda`, `df`, the fitted values) on the authors' curves and on evenly spaced points, never the published µmax:

* How many knots, and where. All distinct x are knots up to 49 points, fewer beyond. The counts for 50 to 400
  points are data in `data/smooth_spline_knot_counts.csv`, the numbers R's documented `.nknots.smspl(n)` returns
  when called; more than 400 points is refused rather than guessed. The knots sit at the truncated (floor) values
  of evenly spaced indices; this reproduces R's returned knots for every n from 50 to 400.
* What r is. The help page defines r = tr(X'WX)/tr(Sigma). The `ratio` R returns is that quotient with both traces
  taken over the basis functions from the third to the third from last, and not over all of them (which gives a
  ratio about 1.7 times too small). This trace range is inferred from R's returned ratio values (an empirical
  match, not documented). A constant 0.25% gap in r (about 0.03% in µmax) is a known, unexplained gap: lambda is
  that much low.
A third choice was fixed in advance, not read from R:

* Where the maximum of the first derivative is taken: the exact maximum over the observed time range. (`max_search="grid"`
  reads the growthrates `optgrid` description literally, a search over 50 equally spaced times; it is a sensitivity
  check, not the default.) r² is 1 - SS_res/SS_tot of the spline against the log signal (`r2_on="raw"` measures it on
  the raw signal instead).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

if TYPE_CHECKING:
    from scipy.interpolate import BSpline

SPAR_FIRST_CULTIVATION = 0.7
NO_GROWTH_R2 = 0.985
_KNOT_TABLE = Path(__file__).parent / "data" / "smooth_spline_knot_counts.csv"
_MAX_POINTS_WITH_KNOT_TABLE = 400
_ALL_KNOTS_UP_TO = 49
_GRID_STEPS = 50
# smooth.spline help page: results "may become very unreliable" for spar below about -1 or above about 2.
SPAR_SAFE_RANGE = (-1.0, 2.0)
# smooth.spline help page: lambda = r * 256^(3 * spar - 1).
_LAMBDA_BASE = 256.0
# The `ratio` smooth.spline returns is the help page's r = tr(X'WX)/tr(Sigma), but its traces run over the basis
# functions from the third to the third from last (observed from the documented `ratio` value, n = 60 to 300);
# summing all of them gives a ratio 1.7 times too small. See ADR-0010. A constant 0.25% gap remains unexplained.
_RATIO_SKIP_START = 2
_RATIO_SKIP_END = 3


class CurveRefused(ValueError):
    """The curve cannot be fitted by this method; the message says why, in full sentences."""


@dataclass(frozen=True)
class SplineFit:
    """The result of one fit. `mu_max` is in 1/h when time is in hours."""

    mu_max: float
    time_of_max: float
    r_squared: float
    lam: float

    @property
    def no_growth(self) -> bool:
        """Trivellin et al.'s rule: a well whose fit has r² below 0.985 did not grow."""
        return self.r_squared < NO_GROWTH_R2

    @property
    def reported_mu_max(self) -> float:
        """µmax as the authors tabulate it: zero for a no-growth well."""
        return 0.0 if self.no_growth else self.mu_max


@lru_cache(maxsize=1)
def _knot_counts() -> dict[int, int]:
    with _KNOT_TABLE.open(newline="", encoding="utf-8") as handle:
        return {int(row["n"]): int(row["knots"]) for row in csv.DictReader(handle)}


def knot_count(n_points: int) -> int:
    if n_points <= _ALL_KNOTS_UP_TO:
        return n_points
    if n_points > _MAX_POINTS_WITH_KNOT_TABLE:
        raise CurveRefused(
            f"This curve has {n_points} time points. The knot counts of the spline method are recorded "
            f"only up to {_MAX_POINTS_WITH_KNOT_TABLE}, and the method will not guess beyond that."
        )
    return _knot_counts()[n_points]


def _second_derivative_penalty(knots: NDArray[np.float64], n_basis: int) -> NDArray[np.float64]:
    """Sigma[i, j] = integral of B''_i(t) B''_j(t) dt over the knot span, exact for cubic splines."""
    from scipy.interpolate import BSpline  # here, not at the top: keeps scipy out of app start

    identity = BSpline(knots, np.eye(n_basis), 3)
    second = identity.derivative(2)
    # B'' is piecewise linear, so each product is piecewise quadratic: two Gauss points are exact.
    nodes, weights = np.polynomial.legendre.leggauss(2)
    sigma = np.zeros((n_basis, n_basis))
    for left, right in zip(knots[:-1], knots[1:]):
        if right <= left:
            continue
        half, mid = (right - left) / 2, (right + left) / 2
        points = mid + half * nodes
        values = second(points)
        sigma += half * (values.T * weights) @ values
    return sigma


def _max_slope(spline: BSpline, grid: bool) -> tuple[float, float]:
    """The largest first derivative on [0, 1] and where it is."""
    slope = spline.derivative()
    if grid:
        points = np.linspace(0.0, 1.0, _GRID_STEPS)
        values = slope(points)
        best = int(np.argmax(values))
        return float(values[best]), float(points[best])
    # The slope is piecewise quadratic, so its maximum is at a knot or where the curvature crosses zero.
    knots = np.unique(spline.t[3:-3])
    curvature = spline.derivative(2)
    candidates = list(knots)
    for left, right in zip(knots[:-1], knots[1:]):
        a, b = float(curvature(left)), float(curvature(np.nextafter(right, left)))
        if a * b < 0:
            candidates.append(left + (right - left) * a / (a - b))
    points = np.array(candidates)
    values = slope(points)
    best = int(np.argmax(values))
    return float(values[best]), float(points[best])


def fit_umax(
    time: ArrayLike,
    signal: ArrayLike,
    spar: float = SPAR_FIRST_CULTIVATION,
    *,
    max_search: Literal["exact", "grid"] = "exact",
    r2_on: Literal["log", "raw"] = "log",
) -> SplineFit:
    """Fit a smoothing spline to ln(signal) and return its steepest slope, as Trivellin et al. did.

    `time` is in hours, so µmax is in 1/h. No blank is subtracted: the signal goes in as measured.
    """
    if not SPAR_SAFE_RANGE[0] <= spar <= SPAR_SAFE_RANGE[1]:
        raise CurveRefused(
            f"The smoothing parameter {spar} is outside {SPAR_SAFE_RANGE[0]} to {SPAR_SAFE_RANGE[1]}, the range in which "
            "the R smoothing-spline help page says its results can be relied on. Use a value inside that range; "
            "Trivellin et al. used 0.7."
        )
    t = np.asarray(time, dtype=float)
    y = np.asarray(signal, dtype=float)
    if t.shape != y.shape or t.ndim != 1:
        raise CurveRefused("Time and signal must be two lists of the same length.")
    if not (np.isfinite(t).all() and np.isfinite(y).all()):
        raise CurveRefused("The curve has a missing or infinite value, which the spline method cannot fit.")
    if (y <= 0).any():
        raise CurveRefused("The signal has a value of zero or below, and its logarithm does not exist.")
    if len(t) < 4 or (np.diff(t) <= 0).any():
        raise CurveRefused("The times must increase strictly and there must be at least four of them.")

    z = np.log(y)
    span = t[-1] - t[0]
    x = (t - t[0]) / span
    n = len(x)
    n_knots = knot_count(n)
    chosen = np.floor(np.linspace(0, n - 1, n_knots)).astype(int)
    if len(np.unique(chosen)) != n_knots:
        raise CurveRefused("The evenly spaced knot positions collide on this curve.")
    interior = x[chosen[1:-1]]
    knots = np.concatenate([np.zeros(4), interior, np.ones(4)])
    n_basis = len(knots) - 4

    from scipy.interpolate import BSpline  # here, not at the top: keeps scipy out of app start

    design = BSpline.design_matrix(x, knots, 3).toarray()
    sigma = _second_derivative_penalty(knots, n_basis)
    gram = design.T @ design
    inner = slice(_RATIO_SKIP_START, n_basis - _RATIO_SKIP_END)
    ratio = np.trace(gram[inner, inner]) / np.trace(sigma[inner, inner])
    lam = float(ratio * _LAMBDA_BASE ** (3.0 * spar - 1.0))
    coefficients = np.linalg.solve(gram + lam * sigma, design.T @ z)
    spline = BSpline(knots, coefficients, 3)

    slope, where = _max_slope(spline, grid=max_search == "grid")
    fitted = spline(x)
    if r2_on == "log":
        observed, predicted = z, fitted
    else:
        observed, predicted = y, np.exp(fitted)
    total = float(np.sum((observed - observed.mean()) ** 2))
    r_squared = 1.0 - float(np.sum((observed - predicted) ** 2)) / total
    return SplineFit(
        mu_max=slope / span,
        time_of_max=t[0] + where * span,
        r_squared=r_squared,
        lam=lam,
    )
