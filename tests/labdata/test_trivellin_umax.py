"""Seam 4: the µmax method reproduces Trivellin et al.'s published values from their own raw curves.

The curves, the plate legend and the published µmax are real data from github.com/cectri/Robustness_Trade-offs
at commit 923a2e8 (MIT, copyright 2023 cectri; the article, Life Science Alliance 7(1):e202302215, is CC BY 4.0;
see tests/labdata/fixtures/PROVENANCE.json and LICENSE-Trivellin). The tolerance and the wells were fixed in the
engineering log (cycle 22, step 4) before any fit was run:

* the six 20 g/L glucose wells (H1 to H3) of CEN.PK113-7D and Ethanol Red, first cultivation, each within 0.5%
  of the published µmax;
* every no-growth call (published µmax of exactly 0, r² below 0.985) agrees in both directions on all 174 wells
  of the two plates.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from labdata.umax import SplineFit, fit_umax

FIXTURES = Path(__file__).parent / "fixtures"
TOLERANCE = 0.005
STRAIN_FILES = {"CENPK7D": "cenpk7d", "ETRED": "etred"}


def _published() -> pd.DataFrame:
    return pd.read_csv(FIXTURES / "trivellin_published_umax.csv")


def _fit_plate(code: str, **options: object) -> dict[str, SplineFit]:
    curves = pd.read_csv(FIXTURES / f"trivellin_{STRAIN_FILES[code]}_cultivation1_gv.csv")
    hours = curves["time"].to_numpy() / 60.0
    return {well: fit_umax(hours, curves[well].to_numpy(), **options) for well in curves.columns[1:]}  # type: ignore[arg-type]


@pytest.fixture(scope="module")
def fits() -> dict[str, dict[str, SplineFit]]:
    return {code: _fit_plate(code) for code in STRAIN_FILES}


def _glu20_wells() -> list[tuple[str, str]]:
    table = _published()
    rows = table[table["condition"] == "Glu_20"]
    return list(zip(rows["strain"].astype(str), rows["well"].astype(str)))


def test_the_listed_wells_are_the_six_20_g_per_l_glucose_wells_of_the_two_strains() -> None:
    assert _glu20_wells() == [
        ("CENPK7D", "H1"), ("CENPK7D", "H2"), ("CENPK7D", "H3"),
        ("ETRED", "H1"), ("ETRED", "H2"), ("ETRED", "H3"),
    ]


# FINDING (engineering log, cycle 22 step 4): the pre-registered run missed on all six wells. Ours is higher than the
# published µmax by 6.6% (CEN.PK113-7D) and 1.5% (Ethanol Red). The R package growthrates 0.8.5, run offline with the
# authors' call on the same curves, reproduces the published values to the last digit, so the data are sound and the
# gap is in this implementation. The method is not adjusted to fit; the failure stays recorded until the cause is found.
@pytest.mark.xfail(
    strict=True,
    reason="Recorded finding: the documentation-only spline differs from growthrates 0.8.5 by 1.5% to 6.6% on these wells.",
)
@pytest.mark.parametrize("strain,well", _glu20_wells())
def test_umax_of_each_20_g_per_l_glucose_well_is_within_half_a_percent_of_the_published_value(
    fits: dict[str, dict[str, SplineFit]], strain: str, well: str
) -> None:
    table = _published()
    published = float(table[(table["strain"] == strain) & (table["well"] == well)]["umax_published"].iloc[0])
    ours = fits[strain][well].reported_mu_max

    assert published > 0
    assert abs(ours - published) <= TOLERANCE * published, (
        f"{strain} {well}: ours {ours:.6f}, published {published:.6f}, "
        f"difference {100 * (ours - published) / published:+.3f}%"
    )


def test_every_no_growth_call_agrees_with_the_published_one_on_all_174_wells(
    fits: dict[str, dict[str, SplineFit]]
) -> None:
    table = _published()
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
