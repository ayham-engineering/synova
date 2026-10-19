"""Properties of the µmax spline that hold whatever the data, checked on one real well (Trivellin et al. 2023,
CEN.PK113-7D, well H1, 20 g/L glucose; see tests/labdata/fixtures/PROVENANCE.json)."""

from __future__ import annotations

import numpy as np
import pytest

from labdata.umax import CurveRefused, fit_umax, knot_count
from tests.labdata.curves import load_plate


def _well() -> tuple[np.ndarray, np.ndarray]:
    hours, plate = load_plate("CENPK7D")
    return hours, plate["H1"].to_numpy()


# The bound is tested inside the range the smooth.spline help page calls safe (spar -1 to 2), at 1.5. At 2, the edge, the
# spline is stiff enough that the numerical solution is a little off the line (1.1e-3), and the help page says results
# beyond about 2 are unreliable; so values outside the range are refused, not tested against a looser bound.
def test_a_very_stiff_spline_is_the_least_squares_line_through_the_log_signal() -> None:
    hours, signal = _well()

    stiff = fit_umax(hours, signal, spar=1.5)

    slope = np.polyfit(hours, np.log(signal), 1)[0]
    assert stiff.mu_max == pytest.approx(slope, rel=1e-3)


def test_a_stiffer_spline_leaves_a_larger_penalty_and_a_lower_r_squared() -> None:
    hours, signal = _well()

    assert fit_umax(hours, signal, spar=0.2).r_squared > fit_umax(hours, signal, spar=0.7).r_squared
    assert fit_umax(hours, signal, spar=0.7).r_squared > fit_umax(hours, signal, spar=1.2).r_squared


def test_a_no_growth_well_reports_zero_as_the_authors_tabulate_it() -> None:
    hours, plate = load_plate("CENPK7D")
    fit = fit_umax(hours, plate["G1"].to_numpy())  # Furf_3, published as no growth

    assert fit.no_growth and fit.mu_max != 0 and fit.reported_mu_max == 0.0


@pytest.mark.parametrize("n,expected", [(10, 10), (49, 49), (50, 49), (87, 59), (96, 61)])
def test_knot_counts_follow_the_help_page_outline(n: int, expected: int) -> None:
    assert knot_count(n) == expected


def test_a_curve_longer_than_the_recorded_knot_table_is_refused_not_guessed() -> None:
    with pytest.raises(CurveRefused, match="will not guess"):
        knot_count(401)


@pytest.mark.parametrize("spar", [-1.5, 2.5])
def test_a_smoothing_parameter_outside_the_help_pages_safe_range_is_refused_with_a_reason(spar: float) -> None:
    hours, signal = _well()

    with pytest.raises(CurveRefused, match="range in which"):
        fit_umax(hours, signal, spar=spar)


def test_a_zero_in_the_signal_is_refused_with_a_reason() -> None:
    hours, signal = _well()
    signal = signal.copy()
    signal[10] = 0.0

    with pytest.raises(CurveRefused, match="logarithm"):
        fit_umax(hours, signal)
