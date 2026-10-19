"""Strain-condition growth ratio, checked directly against the committed Trivellin et al. 2023 table (seam 3).

Source: strains/data/trivellin_phenotypes.csv, derived from Trivellin, Rugbjerg and Olsson (2023), Life Science Alliance,
doi:10.26508/lsa.202302215 (CC BY 4.0; upstream code and data MIT), see strains/data/trivellin_phenotypes.provenance.json.
The expected values are computed here from that table with pandas, independently of engine1.strain_condition, and a few are
also written out from the table's own rows (CEN.PK113-7D on 20 g/L glucose: 0.133082, 0.136436, 0.136946 1/h).
"""

from __future__ import annotations

import pandas as pd
import pytest

from engine1 import strain_condition as sc
from engine1.parameters import Refusal

TABLE = pd.read_csv(sc.TABLE_PATH)


def _reference_mean() -> float:
    ref = TABLE[(TABLE.strain == "CENPK7D") & (TABLE.condition == "Glu_20")]
    return float(ref.umax.mean())


def test_the_reference_is_cenpk7d_on_20_g_per_l_glucose_with_its_three_published_replicates() -> None:
    reference = sc.ratio_set("CENPK7D", "Glu_20")
    assert [round(r.umax, 6) for r in reference.reference] == [0.133082, 0.136436, 0.136946]
    assert reference.ratio == pytest.approx(1.0)
    assert reference.k_no_growth == 0


@pytest.mark.parametrize("strain", ["LBCM1001", "ETRED", "S288C", "Thermosacc", "PE2"])
@pytest.mark.parametrize("condition", ["Glu_20", "AcAcid_4.5", "AcAcid_6", "Furf_3", "HMF_6", "NaCl_80", "Van_2", "LacAcid_7"])
def test_the_ratio_and_the_replicate_set_equal_the_table(strain: str, condition: str) -> None:
    rows = TABLE[(TABLE.strain == strain) & (TABLE.condition == condition)]
    ratios = sc.ratio_set(strain, condition)

    assert ratios.n == len(rows)
    assert ratios.k_no_growth == int(rows.no_growth.sum())
    assert sorted(r.umax for r in ratios.replicates) == sorted(rows.umax)
    grew = rows[~rows.no_growth]
    if grew.empty:
        assert ratios.ratio is None
    else:
        assert ratios.ratio == pytest.approx(grew.umax.mean() / _reference_mean())


def test_a_partial_failure_is_counted_as_k_of_n() -> None:
    """LBCM1001 on 3 g/L furfural: one of its three replicates was flagged no growth by the authors."""
    ratios = sc.ratio_set("LBCM1001", "Furf_3")
    assert (ratios.k_no_growth, ratios.n) == (1, 3)
    assert ratios.ratio is not None and 0 < ratios.ratio < 1


def test_a_strain_that_did_not_grow_at_all_has_no_ratio() -> None:
    ratios = sc.ratio_set("LBCM1001", "AcAcid_6")
    assert (ratios.k_no_growth, ratios.n) == (3, 3)
    assert ratios.ratio is None


def test_seventeen_conditions_are_enabled_and_twelve_disabled_each_with_a_reason() -> None:
    infos = sc.conditions()
    assert len(infos) == 29 == TABLE.condition.nunique()
    enabled = {c.condition for c in infos if c.enabled}
    disabled = {c.condition: c.reason for c in infos if not c.enabled}
    assert len(enabled) == 17 and len(disabled) == 12
    assert all(reason for reason in disabled.values())
    # Checked against the table's own chemical and group columns.
    chemical = TABLE.drop_duplicates("condition").set_index("condition")
    assert enabled == {"Glu_20"} | set(chemical[chemical.group.isin(["acid", "aldehyde", "salt"])].index)
    assert set(disabled) == set(chemical[chemical.chemical.isin(["ethanol", "galactose", "mannose", "xylose", "arabinose"])].index) | {"Glu_30", "Glu_65"}
    for name, reason in disabled.items():
        chem = chemical.loc[name, "chemical"]
        if chem == "ethanol":
            assert "twice" in reason and "product" in reason
        elif chem == "glucose":
            assert "substrate inhibition" in reason
        else:
            assert "does not have" in reason


@pytest.mark.parametrize("condition", ["EtOH_45", "Glu_65", "Xyl_36"])
def test_a_disabled_condition_is_refused_with_its_reason_and_never_run(condition: str) -> None:
    with pytest.raises(Refusal) as refused:
        sc.ratio_set("CENPK7D", condition)
    assert refused.value.field == "condition" and "cannot be run through the model" in refused.value.reasons[0]
