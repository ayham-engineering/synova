"""RT-qPCR calculations at their own seam: each published method against what its paper prints, then the checks and the controls.

Sources. Pfaffl MW (2001), "A new mathematical model for relative quantification in real-time RT-PCR", Nucleic Acids Research 29(9):e45
(read in full text through PubMed Central): Table 2 gives mean crossing points and ΔCP, Table 3 gives E = 1.99 (Gst, the reference gene),
2.09 (TyrA) and 2.16 (PyrB) and the ratio R for each cDNA input. The numbers are facts printed in the paper, used here as test values;
no text of the paper is reproduced. Vandesompele J et al. (2002), Genome Biology 3(7):research0034 (CC BY 2.0 open access) defines the
geometric-mean normalisation factor, M and V. Livak KJ and Schmittgen TD (2001), Methods 25:402-408, could not be read in full text, so its
worked example is not reconstructed: the 2^-ΔΔCt formula is checked against Pfaffl's equation with both efficiencies set to 2.
"""

from __future__ import annotations

import math

import pytest

from labdata import qpcr

# Pfaffl 2001, Table 3 (E: Gst 1.99, TyrA 2.09, PyrB 2.16) with Table 2's ΔCP values: (target E, ΔCP target, ΔCP Gst, printed R).
PFAFFL_TABLE_3 = [
    ("TyrA high 80%", 2.09, +5.283, -0.277, 59.476),
    ("TyrA high 100%", 2.09, +5.283, -0.256, 58.625),
    ("TyrA high 120%", 2.09, +5.283, -0.227, 57.459),
    ("PyrB high 80%", 2.16, -4.311, -0.277, 0.04375),
    ("PyrB high 100%", 2.16, -4.311, -0.256, 0.04312),
    ("PyrB high 120%", 2.16, -4.311, -0.227, 0.04226),
    ("TyrA low 16%", 2.09, +5.487, -0.050, 59.104),
    ("TyrA low 24%", 2.09, +5.487, -0.077, 60.208),
    ("PyrB low 16%", 2.16, -4.277, -0.050, 0.03844),
    ("PyrB low 24%", 2.16, -4.277, -0.077, 0.03914),
]
# We could not reproduce the printed R at 4.0 ng of Gst from the formula and our reading of Table 2's ΔCP (ours 62.316 vs 62.102, 0.34%;
# ours 0.040504 vs 0.04031, 0.48%), while the other values agree within 0.1%: recorded in docs/SOURCES.md, not tuned away.
PFAFFL_TABLE_3_INCONSISTENT = [
    ("TyrA low 20%", 2.09, +5.487, -0.127, 62.102),
    ("PyrB low 20%", 2.16, -4.277, -0.127, 0.04031),
]


@pytest.mark.parametrize("name,e_target,d_target,d_ref,printed", PFAFFL_TABLE_3)
def test_the_efficiency_corrected_ratio_reproduces_the_ratio_printed_in_the_paper(name, e_target, d_target, d_ref, printed) -> None:
    assert qpcr.pfaffl_ratio(e_target, 1.99, d_target, d_ref) == pytest.approx(printed, rel=1e-3)


@pytest.mark.xfail(strict=True, reason="We could not reproduce two printed ratios of Pfaffl 2001 Table 3 (4.0 ng of Gst): 0.34% (TyrA) and 0.48% (PyrB) off; see docs/SOURCES.md.")
@pytest.mark.parametrize("name,e_target,d_target,d_ref,printed", PFAFFL_TABLE_3_INCONSISTENT)
def test_two_printed_ratios_of_the_paper_do_not_follow_its_own_formula(name, e_target, d_target, d_ref, printed) -> None:
    assert qpcr.pfaffl_ratio(e_target, 1.99, d_target, d_ref) == pytest.approx(printed, rel=1e-3)


def _pfaffl_run() -> qpcr.Run:
    """Pfaffl's Table 2 mean crossing points at 20 ng (one value per cell: the paper prints means), as a run: 'control' is the calibrator."""
    rows = []
    for gene, sample_ct, control_ct in (("TyrA", 15.020, 20.303), ("Gst", 14.533, 14.277)):
        rows.append(("sample", "sample", gene, 1, sample_ct))
        rows.append(("sample", "control", gene, 1, control_ct))
    return qpcr.Run(tuple(rows), {"TyrA": 2.09, "Gst": 1.99}, {})


def test_the_whole_pipeline_gives_the_ratio_the_paper_prints_for_its_own_table_2_values() -> None:
    analysis = qpcr.analyse(_pfaffl_run(), qpcr.Settings(("Gst",), "control"))
    fold = next(f for f in analysis.folds if f.gene == "TyrA")
    assert fold.pfaffl == pytest.approx(58.625, rel=1e-3)
    # The same data by the other two methods: with the paper's efficiencies the normalised ratio is Pfaffl's, and 2^-ΔΔCt assumes 2.
    assert fold.normalised == pytest.approx(fold.pfaffl)
    assert fold.ddct == pytest.approx(2 ** (5.283 + 0.256), rel=1e-6)


def test_2_to_the_minus_delta_delta_ct_is_pfaffls_equation_with_both_efficiencies_equal_to_two() -> None:
    ddct = qpcr.delta_delta_ct_fold(ct_target_sample=15.0, ct_ref_sample=14.5, ct_target_calibrator=20.3, ct_ref_calibrator=14.3)
    pfaffl = qpcr.pfaffl_ratio(2.0, 2.0, 20.3 - 15.0, 14.3 - 14.5)
    assert ddct == pytest.approx(pfaffl, rel=1e-12)
    # By hand: ΔCt(sample) = 0.5, ΔCt(calibrator) = 6.0, ΔΔCt = -5.5, fold = 2^5.5.
    assert ddct == pytest.approx(2 ** 5.5)


def test_the_normalisation_factor_is_the_geometric_and_not_the_arithmetic_mean() -> None:
    assert qpcr.geometric_mean([2.0, 8.0]) == pytest.approx(4.0)
    assert qpcr.geometric_mean([1.0, 1.0, 8.0]) == pytest.approx(2.0)
    assert qpcr.geometric_mean([2.0, 8.0]) != pytest.approx((2.0 + 8.0) / 2)
    with pytest.raises(ValueError):
        qpcr.geometric_mean([1.0, 0.0])


def test_two_ideal_control_genes_with_a_constant_ratio_have_m_zero_and_a_noisy_one_has_a_larger_m() -> None:
    steady = [1.0, 2.0, 0.5, 4.0]  # the quantity of gene A in four samples
    quantities = {"A": steady, "B": [3 * x for x in steady], "C": [1.0, 1.2, 3.0, 0.4]}
    m = qpcr.gene_stability_m(quantities)
    clean = qpcr.gene_stability_m({"A": quantities["A"], "B": quantities["B"]})
    assert clean["A"] == pytest.approx(0.0, abs=1e-12) and clean["B"] == pytest.approx(0.0, abs=1e-12)
    assert m["C"] > m["A"] and m["C"] > m["B"]
    assert qpcr.stability_order(quantities)[-1] == "C"


def test_m_is_the_mean_over_the_other_genes_of_the_standard_deviation_of_the_log2_ratio() -> None:
    q = {"A": [1.0, 2.0, 4.0], "B": [1.0, 1.0, 1.0], "C": [2.0, 2.0, 8.0]}
    import statistics

    ab = statistics.stdev([math.log2(a / b) for a, b in zip(q["A"], q["B"])])
    ac = statistics.stdev([math.log2(a / c) for a, c in zip(q["A"], q["C"])])
    assert qpcr.gene_stability_m(q)["A"] == pytest.approx((ab + ac) / 2)


def test_the_pairwise_variation_between_normalisation_factors_is_defined_from_three_genes_up() -> None:
    q = {g: [1.0, 2.0, 1.5, 3.0, 0.7] for g in "ABCD"}
    q["D"] = [1.0, 2.5, 1.0, 3.0, 0.5]
    order = qpcr.stability_order(q)
    assert qpcr.pairwise_variation_v(q, order, 3) >= 0
    with pytest.raises(ValueError):
        qpcr.pairwise_variation_v(q, order, 2)
    with pytest.raises(ValueError):
        qpcr.pairwise_variation_v(q, order, 4)


# ---------------------------------------------------------------- the template and the analysis


def _table(extra_rows: str = "", header_lines: str = "") -> str:
    rows = [
        "sample_type,sample,gene,replicate,ct",
        "sample,ctrl,ALG9,1,22.0", "sample,ctrl,ALG9,2,22.2", "sample,ctrl,ADH1,1,18.0", "sample,ctrl,ADH1,2,18.1",
        "sample,stress,ALG9,1,22.1", "sample,stress,ALG9,2,22.3", "sample,stress,ADH1,1,16.0", "sample,stress,ADH1,2,16.3",
        "no_rt,ctrl,ADH1,1,undetermined", "no_template,ctrl,ADH1,1,", "no_rt,ctrl,ALG9,1,", "no_template,ctrl,ALG9,1,",
    ]
    return header_lines + "\n".join(rows) + "\n" + extra_rows


def test_a_run_gives_the_three_folds_the_replicate_cv_and_no_fold_uncertainty() -> None:
    run = qpcr.parse(_table(header_lines="# efficiency_ADH1: 1.95\n# efficiency_ALG9: 1.9\n"))
    a = qpcr.analyse(run, qpcr.Settings(("ALG9",), "ctrl"))
    fold = a.folds[0]
    assert (fold.gene, fold.sample) == ("ADH1", "stress")
    ct = a.cells
    assert ct[("stress", "ADH1")].mean == pytest.approx(16.15) and ct[("stress", "ADH1")].n == 2
    sd = ct[("ctrl", "ALG9")].sd
    assert sd is not None and ct[("ctrl", "ALG9")].cv_percent == pytest.approx(100 * sd / 22.1)
    assert fold.ddct == pytest.approx(2 ** (-((16.15 - 22.2) - (18.05 - 22.1))))
    assert fold.pfaffl == pytest.approx(1.95 ** (18.05 - 16.15) / 1.9 ** (22.1 - 22.2))
    assert fold.normalised == pytest.approx(fold.pfaffl)


def test_without_measured_efficiencies_pfaffl_is_not_computed_and_says_what_is_missing() -> None:
    a = qpcr.analyse(qpcr.parse(_table()), qpcr.Settings(("ALG9",), "ctrl"))
    assert a.folds[0].pfaffl is None and "needs a measured efficiency for ADH1 and ALG9" in a.folds[0].pfaffl_reason
    assert sorted(a.assumed_efficiency) == ["ADH1", "ALG9"]


def test_with_several_reference_genes_the_normalised_fold_uses_their_geometric_mean() -> None:
    text = _table().replace("no_rt,ctrl,ADH1", "sample,ctrl,TAF10,1,25.0\nsample,stress,TAF10,1,25.6\nno_rt,ctrl,ADH1", 1)
    a = qpcr.analyse(qpcr.parse(text), qpcr.Settings(("ALG9", "TAF10"), "ctrl"))
    fold = next(f for f in a.folds if f.gene == "ADH1")
    q_alg9 = 2 ** (22.1 - 22.2)
    q_taf10 = 2 ** (25.0 - 25.6)
    nf = math.sqrt(q_alg9 * q_taf10)
    assert fold.normalised == pytest.approx(2 ** (18.05 - 16.15) / nf)
    assert "Gene stability (M) needs at least three samples" in a.stability_reason


def test_thresholds_are_off_until_the_lab_sets_them_and_the_page_says_which() -> None:
    a = qpcr.analyse(qpcr.parse(_table()), qpcr.Settings(("ALG9",), "ctrl"))
    assert not [f for f in a.flags if f.kind in ("replicate_spread", "high_ct")]
    assert len(a.off) == 3 and all("no cited source gives a limit" in o for o in a.off)
    b = qpcr.analyse(qpcr.parse(_table()), qpcr.Settings(("ALG9",), "ctrl", max_replicate_sd=0.1, max_ct=20))
    kinds = [f.kind for f in b.flags]
    assert "replicate_spread" in kinds and "high_ct" in kinds
    assert any("ALG9 in ctrl" in f.message and "0.14" in f.message for f in b.flags if f.kind == "replicate_spread")


def test_a_control_that_amplifies_is_always_flagged_in_a_full_sentence_with_what_to_do() -> None:
    text = _table().replace("no_rt,ctrl,ADH1,1,undetermined", "no_rt,ctrl,ADH1,1,33.5")
    a = qpcr.analyse(qpcr.parse(text), qpcr.Settings(("ALG9",), "ctrl"))
    flag = next(f for f in a.flags if f.kind == "control_amplified")
    assert "no-RT control for ADH1 gave a Ct of 33.50" in flag.message and "contaminated" in flag.message and flag.message.rstrip().endswith("ADH1.")


def test_a_missing_control_and_a_missing_reference_gene_are_flagged_without_any_threshold() -> None:
    text = "\n".join(l for l in _table().splitlines() if not l.startswith("no_template,ctrl,ADH1")) + "\n"
    text = "\n".join(l for l in text.splitlines() if not l.startswith("sample,stress,ALG9")) + "\n"
    a = qpcr.analyse(qpcr.parse(text), qpcr.Settings(("ALG9",), "ctrl"))
    assert any(f.kind == "control_missing" and "no-template control was given for ADH1" in f.message for f in a.flags)
    assert any(f.kind == "missing_reference" and f.where == "stress" for f in a.flags)
    assert a.folds[0].normalised is None and "reference gene Ct is missing" in a.folds[0].normalised_reason


def test_the_template_is_documented_and_every_breakage_is_refused_with_a_sentence() -> None:
    text = qpcr.template_text(())
    assert "sample_type,sample,gene,replicate,ct" in text and "no_rt" in text and "# efficiency_GENE" in text
    with pytest.raises(qpcr.QpcrError):
        qpcr.parse(text)
    cases = {
        "sample,ctrl,ADH1,1,abc": "must be a Ct between 0 and 60",
        "bogus,ctrl,ADH1,1,20": "Use sample, no_rt or no_template",
        "sample,ctrl,ADH1,x,20": "not a whole number",
        "sample,ctrl,ADH1,1,": "A sample reaction needs its Ct",
    }
    for row, expected in cases.items():
        with pytest.raises(qpcr.QpcrError, match=expected):
            qpcr.parse("sample_type,sample,gene,replicate,ct\n" + row + "\n")
    with pytest.raises(qpcr.QpcrError, match="efficiency_ADH1"):
        qpcr.parse("# efficiency_ADH1: 3.4\n" + _table())
    with pytest.raises(qpcr.QpcrError, match="systematic name"):
        qpcr.parse("# systematic_id_ADH1: notagene\n" + _table())


def test_settings_that_name_a_gene_or_sample_that_is_not_there_are_refused() -> None:
    run = qpcr.parse(_table())
    with pytest.raises(qpcr.QpcrError, match="reference gene ACT1 is not in your table"):
        qpcr.analyse(run, qpcr.Settings(("ACT1",), "ctrl"))
    with pytest.raises(qpcr.QpcrError, match="calibrator sample \"nope\""):
        qpcr.analyse(run, qpcr.Settings(("ALG9",), "nope"))
    with pytest.raises(qpcr.QpcrError, match="at least one reference gene"):
        qpcr.analyse(run, qpcr.Settings((), "ctrl"))
