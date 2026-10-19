"""Seam 4: the µmax method reproduces Trivellin et al.'s published values from their own raw curves.

The curves, the plate legend and the published µmax are real data from github.com/cectri/Robustness_Trade-offs
at commit 923a2e8 (MIT, copyright 2023 cectri; the article, Life Science Alliance 7(1):e202302215, is CC BY 4.0;
see tests/labdata/fixtures/PROVENANCE.json and LICENSE-Trivellin). The tolerance and the wells were fixed in the
engineering log (cycle 22, step 4) before any fit was run:

* the six 20 g/L glucose wells (H1 to H3) of CEN.PK113-7D and Ethanol Red, first cultivation, each within 0.5%
  of the published µmax;
* every no-growth call (published µmax of exactly 0, r² below 0.985) agrees in both directions on all 174 wells
  of the two plates.

Attempt 1 missed on all six wells; attempt 2 (the pre-registered diagnosis, same criteria) is what the tests below run.
Attempt 1's recorded values are kept in `ATTEMPT_1_UMAX` and fail the same criterion as a strict expected failure.
"""

from __future__ import annotations

import pytest

from labdata.umax import SplineFit, fit_umax
from tests.labdata.curves import STRAIN_FILES, load_plate, published_umax

TOLERANCE = 0.005

# µmax (1/h) that attempt 1 of the method gave for the six wells, transcribed from the table in the engineering log
# (cycle 22, step 4). A static record: it does not run the method, so it stays an expected failure whatever the code does.
# Ours was 6.6% (CEN.PK113-7D) and 1.5% (Ethanol Red) above the published values.
ATTEMPT_1_UMAX = {
    ("CENPK7D", "H1"): 0.1419, ("CENPK7D", "H2"): 0.1455, ("CENPK7D", "H3"): 0.1460,
    ("ETRED", "H1"): 0.1460, ("ETRED", "H2"): 0.1452, ("ETRED", "H3"): 0.1331,
}


def _fit_plate(code: str) -> dict[str, SplineFit]:
    hours, plate = load_plate(code)
    return {str(well): fit_umax(hours, plate[well].to_numpy()) for well in plate.columns}


@pytest.fixture(scope="module")
def fits() -> dict[str, dict[str, SplineFit]]:
    return {code: _fit_plate(code) for code in STRAIN_FILES}


def _published(strain: str, well: str) -> float:
    table = published_umax()
    return float(table[(table["strain"] == strain) & (table["well"] == well)]["umax_published"].iloc[0])


def _glu20_wells() -> list[tuple[str, str]]:
    rows = published_umax()
    rows = rows[rows["condition"] == "Glu_20"]
    return list(zip(rows["strain"].astype(str), rows["well"].astype(str)))


def test_the_listed_wells_are_the_six_20_g_per_l_glucose_wells_of_the_two_strains() -> None:
    assert _glu20_wells() == [
        ("CENPK7D", "H1"), ("CENPK7D", "H2"), ("CENPK7D", "H3"),
        ("ETRED", "H1"), ("ETRED", "H2"), ("ETRED", "H3"),
    ]


@pytest.mark.parametrize("strain,well", _glu20_wells())
def test_umax_of_each_20_g_per_l_glucose_well_is_within_half_a_percent_of_the_published_value(
    fits: dict[str, dict[str, SplineFit]], strain: str, well: str
) -> None:
    published = _published(strain, well)
    ours = fits[strain][well].reported_mu_max

    assert published > 0
    assert abs(ours - published) <= TOLERANCE * published, (
        f"{strain} {well}: ours {ours:.6f}, published {published:.6f}, "
        f"difference {100 * (ours - published) / published:+.3f}%"
    )


@pytest.mark.xfail(
    strict=True,
    reason="Recorded finding, attempt 1: the first version of the method was 1.5% to 6.6% above the published values.",
)
@pytest.mark.parametrize("strain,well", sorted(ATTEMPT_1_UMAX))
def test_attempt_1_values_were_not_within_half_a_percent_of_the_published_value(strain: str, well: str) -> None:
    published = _published(strain, well)

    assert abs(ATTEMPT_1_UMAX[(strain, well)] - published) <= TOLERANCE * published


def test_every_no_growth_call_agrees_with_the_published_one_on_all_174_wells(
    fits: dict[str, dict[str, SplineFit]]
) -> None:
    table = published_umax()
    disagreements = []
    for strain, well, condition, value in zip(
        table["strain"].astype(str), table["well"].astype(str), table["condition"].astype(str),
        table["umax_published"].astype(float),
    ):
        published_no_growth = value == 0
        if fits[strain][well].no_growth != published_no_growth:
            disagreements.append((strain, well, condition, published_no_growth))

    assert len(table) == 174
    assert int((table["umax_published"] == 0).sum()) == 14
    assert disagreements == []
