"""Lab data growth curves: the template, µmax and the ratio by the Trivellin method, the blank both ways, the protocol check.

Data: the real raw growth-profiler curves (green values) and published µmax of LBCM1001, first cultivation, from Trivellin,
Rugbjerg and Olsson (2023), Life Science Alliance 7(1):e202302215 (CC BY 4.0), github.com/cectri/Robustness_Trade-offs at
commit 923a2e8 (MIT, copyright 2023 cectri); see tests/labdata/fixtures/PROVENANCE.json. The "lab strain" is the three wells of
one condition and the "reference" the three 20 g/L glucose wells of the same plate, so the two are grown together exactly as the
template asks; the expected ratio is computed from the authors' published µmax of those wells. One named defect where a blank
is needed: the authors had no blank wells, so the blank column is half of the signal of the three wells of 6 g/L acetic acid, which
did not grow (a real signal, scaled, standing in for empty medium).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from labdata import growth
from labdata.umax import fit_umax
from tests.labdata.test_heldout_lbcm1001 import FIXTURES, PUBLISHED

CURVES = pd.read_csv(FIXTURES / "trivellin_lbcm1001_cultivation1_gv.csv")
LEGEND = pd.read_csv(FIXTURES / "trivellin_plate_legend.csv")
HOURS = (CURVES["time"] / 60.0).tolist()

PROTOCOL_MATCHING_TRIVELLIN = {
    "strain": "LBCM1001", "reference_strain": "CEN.PK113-7D", "medium": "Delft medium with 20 g/L glucose and furfural",
    "plate_format": "96", "temperature_c": "30", "instrument": "Growth Profiler 960", "signal_type": "green value", "blank_correction": "none", "growth_rate_method": "smoothing spline",
}


def _wells(condition: str) -> list[str]:
    return list(LEGEND[LEGEND["condition"] == condition]["well"])


def _published(wells: list[str]) -> list[float]:
    return [float(PUBLISHED[PUBLISHED["well"] == w]["umax_published"].iloc[0]) for w in wells]


BLANK_SCALE = 0.5


def _template(lab: str, reference: str = "Glu_20", blank: str | None = None, meta: dict[str, str] | None = None) -> str:
    meta = meta or PROTOCOL_MATCHING_TRIVELLIN
    lab_wells, ref_wells = _wells(lab), _wells(reference)
    blank_wells = _wells(blank) if blank else []
    lines = [f"# {k}: {v}" for k, v in meta.items()]
    names = [f"lab_{i + 1}" for i in range(len(lab_wells))] + [f"reference_{i + 1}" for i in range(len(ref_wells))] + [f"blank_{i + 1}" for i in range(len(blank_wells))]
    lines.append("time_h," + ",".join(names))
    source = lab_wells + ref_wells
    for i, t in enumerate(HOURS):
        cells = [f"{CURVES[w].iloc[i]:.6f}" for w in source] + [f"{BLANK_SCALE * CURVES[w].iloc[i]:.6f}" for w in blank_wells]
        lines.append(f"{t:.6f}," + ",".join(cells))
    return "\n".join(lines) + "\n"


def test_the_ratio_is_the_strains_mean_umax_over_the_references_and_matches_the_published_values() -> None:
    outcome = growth.compute(growth.parse(_template("Furf_1")))[0]
    published = np.mean(_published(_wells("Furf_1"))) / np.mean(_published(_wells("Glu_20")))

    assert outcome.lab.n == 3 and outcome.reference.n == 3
    assert outcome.lab.k_no_growth == 0 and outcome.reference.k_no_growth == 0
    assert outcome.ratio == pytest.approx(published, rel=0.002)
    assert [round(w.mu_max or 0, 3) for w in outcome.lab.wells] == pytest.approx([round(u, 3) for u in _published(_wells("Furf_1"))], abs=5e-4)


def test_a_well_that_did_not_grow_is_counted_and_left_out_of_the_mean() -> None:
    """Furf_3: the authors flag one of its three wells as no growth (G2)."""
    outcome = growth.compute(growth.parse(_template("Furf_3")))[0]
    published = _published(_wells("Furf_3"))
    assert (outcome.lab.k_no_growth, outcome.lab.n) == (1, 3)
    assert [w.no_growth for w in outcome.lab.wells] == [u == 0 for u in published]
    grew = [u for u in published if u > 0]
    assert outcome.ratio == pytest.approx(np.mean(grew) / np.mean(_published(_wells("Glu_20"))), rel=0.002)


def test_a_strain_that_did_not_grow_at_all_has_no_ratio_and_a_reason() -> None:
    outcome = growth.compute(growth.parse(_template("AcAcid_6")))[0]
    assert outcome.ratio is None and "None of the strain's wells grew" in outcome.reason
    assert outcome.lab.k_no_growth == 3


def test_without_a_blank_only_the_no_subtraction_value_is_computed() -> None:
    assert [o.label.split(" (")[0] for o in growth.compute(growth.parse(_template("Furf_1")))] == ["No blank subtracted"]


def test_with_a_blank_both_are_computed_and_labelled_and_the_subtracted_one_is_the_blanks_mean_taken_off_at_each_time() -> None:
    run = growth.parse(_template("Furf_1", blank="AcAcid_6"))
    plain, subtracted = growth.compute(run)

    assert plain.label.startswith("No blank subtracted") and subtracted.label.startswith("Blank subtracted")
    assert plain.ratio == pytest.approx(growth.compute(growth.parse(_template("Furf_1")))[0].ratio)
    blank_mean = np.mean([BLANK_SCALE * np.round(CURVES[w].to_numpy(), 6) for w in _wells("AcAcid_6")], axis=0)
    expected = fit_umax(np.array(HOURS), np.round(CURVES["G4"].to_numpy(), 6) - blank_mean).reported_mu_max
    assert subtracted.lab.wells[0].mu_max == pytest.approx(expected)
    assert subtracted.lab.wells[0].mu_max != plain.lab.wells[0].mu_max


def test_a_blank_that_makes_the_signal_zero_or_negative_is_reported_per_well_and_never_clipped() -> None:
    meta = PROTOCOL_MATCHING_TRIVELLIN
    lines = [f"# {k}: {v}" for k, v in meta.items()] + ["time_h,lab_1,reference_1,blank_1"]
    for i, t in enumerate(HOURS):
        lines.append(f"{t:.6f},{CURVES['G4'].iloc[i]:.6f},{CURVES['H1'].iloc[i]:.6f},{CURVES['G4'].iloc[i] + 1.0:.6f}")
    _, subtracted = growth.compute(growth.parse("\n".join(lines) + "\n"))
    assert subtracted.lab.wells[0].mu_max is None and "zero or below" in subtracted.lab.wells[0].refused
    assert subtracted.ratio is None


def test_the_ratio_feeds_engine_1_only_when_the_reference_is_cenpk113_7d() -> None:
    for name in ("CEN.PK113-7D", "cenpk113-7d", "CENPK113-7D", " CEN.PK 113-7D "):
        assert growth.reference_is_cenpk({"reference_strain": name})
    for name in ("S288C", "Ethanol Red", "CEN.PK113-5D", "CEN.PK7D", "CENPK7D", ""):
        assert not growth.reference_is_cenpk({"reference_strain": name})


def test_a_protocol_that_matches_trivellins_has_no_differences_and_each_difference_is_named() -> None:
    assert growth.protocol_differences(PROTOCOL_MATCHING_TRIVELLIN) == []
    different = {**PROTOCOL_MATCHING_TRIVELLIN, "medium": "YPD", "plate_format": "384", "temperature_c": "37", "instrument": "Tecan Spark", "signal_type": "OD600", "blank_correction": "subtracted"}
    differences = growth.protocol_differences(different)
    assert len(differences) == 6  # the growth-rate method is not among them: it still says spline
    assert any(d.startswith("medium:") and "YPD" in d and "Delft" in d for d in differences)
    assert any(d.startswith("blank correction:") for d in differences)


def test_blank_wells_with_a_declared_prior_subtraction_are_refused_so_the_blank_is_never_removed_twice() -> None:
    text = _template("Furf_1", blank="AcAcid_6", meta={**PROTOCOL_MATCHING_TRIVELLIN, "blank_correction": "subtracted"})
    with pytest.raises(growth.GrowthTemplateError, match="removed twice|remove the blank columns"):
        growth.parse(text)


def test_the_blank_template_documents_every_line() -> None:
    text = growth.template_text()
    for key, *_ in growth.META_FIELDS:
        assert f"# {key}:" in text
    with pytest.raises(growth.GrowthTemplateError):
        growth.parse(text)


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda t: t.replace("# medium: Delft medium with 20 g/L glucose and furfural\n", ""), 'The line "# medium:" is missing or empty'),
        (lambda t: t.replace("time_h,lab_1", "hours,lab_1"), "The table needs a column called time_h"),
        (lambda t: t.replace("lab_2", "strain_2"), 'The column "strain_2" is not in the template'),
        (lambda t: t.replace(",reference_1", "").replace(",reference_2", "").replace(",reference_3", ""), "at least one lab_N column and one reference_N column"),
    ],
)
def test_a_file_that_breaks_the_template_is_refused_with_a_sentence_saying_what_to_fix(mutate, expected: str) -> None:
    with pytest.raises(growth.GrowthTemplateError) as refused:
        growth.parse(mutate(_template("Furf_1")))
    assert expected in str(refused.value) and str(refused.value).endswith((".", ")"))
