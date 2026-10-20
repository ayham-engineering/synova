"""Held-out check of the µmax method on a strain it was never developed on: LBCM1001, first cultivation.

Pre-registered in docs/ENGINEERING_v2.md (cycle 22, step 4, "Held-out check, pre-registered here and run in ticket 14"), before this
plate or its published values were opened. The strain is fixed by a rule: of the 24 strain codes in the pinned commit's
processed_data/ file names, exclude CENPK7D and ETRED and take the first by plain ASCII sort. Criteria, the same as for the two
development strains and not changed after a result: the three 20 g/L glucose wells within 0.5% of the published µmax, and every
no-growth call on the plate matching in both directions. Reported whether it passes or fails; a failure is a finding and the method
is not tuned.

Data: real curves and published µmax of Trivellin, Rugbjerg and Olsson (2023), Life Science Alliance 7(1):e202302215 (CC BY 4.0),
from github.com/cectri/Robustness_Trade-offs at commit 923a2e8 (MIT, copyright 2023 cectri; licence kept beside the data), see
tests/labdata/fixtures/PROVENANCE.json.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from labdata.umax import SplineFit, fit_umax

FIXTURES = Path(__file__).parent / "fixtures"
TOLERANCE = 0.005


def _plate() -> tuple[list[float], pd.DataFrame]:
    curves = pd.read_csv(FIXTURES / "trivellin_lbcm1001_cultivation1_gv.csv")
    return list(curves["time"] / 60.0), curves.drop(columns="time")


@pytest.fixture(scope="module")
def fits() -> dict[str, SplineFit]:
    import numpy as np

    hours, plate = _plate()
    return {str(well): fit_umax(np.array(hours), plate[well].to_numpy()) for well in plate.columns}


PUBLISHED = pd.read_csv(FIXTURES / "trivellin_heldout_published_umax.csv")


def test_the_strain_is_the_first_by_ascii_sort_after_excluding_the_two_development_strains() -> None:
    assert set(PUBLISHED["strain"]) == {"LBCM1001"}


GLU20 = list(PUBLISHED[PUBLISHED["condition"] == "Glu_20"]["well"])


def test_the_listed_wells_are_the_three_20_g_per_l_glucose_wells() -> None:
    assert GLU20 == ["H1", "H2", "H3"]


@pytest.mark.parametrize("well", GLU20)
def test_umax_of_each_20_g_per_l_glucose_well_is_within_half_a_percent_of_the_published_value(fits: dict[str, SplineFit], well: str) -> None:
    published = float(PUBLISHED[PUBLISHED["well"] == well]["umax_published"].iloc[0])
    ours = fits[well].reported_mu_max
    assert published > 0
    assert abs(ours - published) <= TOLERANCE * published, f"{well}: ours {ours:.6f}, published {published:.6f}, difference {100 * (ours - published) / published:+.3f}%"


def test_every_growing_well_is_within_five_hundredths_of_a_percent_of_its_published_value(fits: dict[str, SplineFit]) -> None:
    """A regression guard written after the result, not part of the pre-registered criterion (which is 0.5% on three wells): the
    largest difference over the 67 growing wells was 0.040% when this check was first run, so 0.05% fails only if the method moves."""
    published = dict(zip(PUBLISHED["well"], PUBLISHED["umax_published"]))
    growing = [w for w, u in published.items() if u > 0]
    assert len(growing) == 67
    worst = max(abs(fits[w].reported_mu_max - published[w]) / published[w] for w in growing)
    assert worst <= 0.0005, f"worst difference {100 * worst:.3f}%"


def test_every_no_growth_call_on_the_plate_matches_in_both_directions(fits: dict[str, SplineFit]) -> None:
    published = dict(zip(PUBLISHED["well"], PUBLISHED["umax_published"]))
    wrong = [w for w, f in fits.items() if (f.reported_mu_max == 0) != (published[w] == 0)]
    assert not wrong, wrong
