"""Tests over the committed Trivellin et al. (2023) phenotype table.

They read only the committed files, never the network: the table must
already carry the paper's preprocessing, the no-growth flag and the pinned
upstream commit. The expected losses are the list in docs/DATA.md
("Wells removed by the paper's preprocessing").
"""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from strains import build_trivellin_table

# docs/DATA.md, "Wells removed by the paper's preprocessing".
DROPPED_WELLS = {
    ("LBCM1001", "Ara_2"): ["B11", "B12"],
    ("LBCM1003", "Ara_2"): ["B12"],
    ("LBCM1017", "Ara_2"): ["B10", "B11"],
    ("PE2", "Ara_2"): ["B10"],
    ("S288C", "Ara_2"): ["B11", "B12"],
    ("PE2", "Ara_4"): ["B8", "B9"],
    ("ETRED", "Gal_2"): ["B4", "B5", "B6"],
    ("LBCM1001", "Gal_2"): ["B6"],
    ("LBCM1008", "Gal_2"): ["B6"],
    ("LBCM109", "Gal_2"): ["B4"],
    ("S288C", "Gal_2"): ["B6"],
    ("ETRED", "Gal_4.5"): ["B2"],
    ("Redstar", "Gal_4.5"): ["B2"],
    ("LBCM1046", "HMF_6"): ["F7", "F8"],
    ("LBCM1079", "HMF_6"): ["F8", "F9"],
    ("LBCM37", "HMF_6"): ["F8"],
    ("LBCM1046", "LacAcid_7"): ["E7"],
    ("LBCM1046", "NaCl_25"): ["D4", "D5"],
    ("ETRED", "Van_2"): ["G8"],
    ("LBCM109", "Van_2"): ["G9"],
}

# upstream plate_layout/sugar_initial_concentration.xlsx at the pinned
# commit: condition -> (group, glu_conc, other_sugar_conc).
PLATE_LAYOUT = {
    "Glu_65": ("hexose", 65, 0), "Glu_30": ("hexose", 30, 0), "Glu_20": ("hexose", 20, 0),
    "Xyl_36": ("pentose", 5, 36), "Xyl_16": ("pentose", 5, 16),
    "Ara_4": ("pentose", 5, 4), "Ara_2": ("pentose", 5, 2),
    "Gal_4.5": ("hexose", 0, 4.5), "Gal_2": ("hexose", 0, 2),
    "Man_16": ("hexose", 0, 16), "Man_10": ("hexose", 0, 10),
    "EtOH_90": ("alcohol", 20, 0), "EtOH_45": ("alcohol", 20, 0),
    "NaCl_80": ("salt", 20, 0), "NaCl_25": ("salt", 20, 0),
    "FrAcid_3.5": ("acid", 20, 0), "FrAcid_1": ("acid", 20, 0),
    "AcAcid_6": ("acid", 20, 0), "AcAcid_4.5": ("acid", 20, 0),
    "LacAcid_7": ("acid", 20, 0), "LacAcid_2": ("acid", 20, 0),
    "LevAcid_5": ("acid", 20, 0), "LevAcid_2.5": ("acid", 20, 0),
    "HMF_6": ("aldehyde", 20, 0), "HMF_0.5": ("aldehyde", 20, 0),
    "Furf_3": ("aldehyde", 20, 0), "Furf_1": ("aldehyde", 20, 0),
    "Van_2": ("aldehyde", 20, 0), "Van_0.5": ("aldehyde", 20, 0),
}

ONE_REPLICATE_CELLS = {
    ("LBCM1001", "Ara_2"),
    ("LBCM1017", "Ara_2"),
    ("S288C", "Ara_2"),
    ("PE2", "Ara_4"),
    ("LBCM1046", "HMF_6"),
    ("LBCM1079", "HMF_6"),
    ("LBCM1046", "NaCl_25"),
}



@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return pd.read_csv(build_trivellin_table.TABLE_PATH)


def test_table_has_the_documented_columns_and_no_umax2(table):
    expected = {
        "strain", "strain_category", "condition", "chemical", "dose",
        "concentration_g_per_l", "group", "initial_glucose_g_per_l",
        "initial_other_sugar_g_per_l", "well",
        "replicate", "no_growth", "CDW", "Yx", "Yp", "umax", "lag",
    }
    assert set(table.columns) == expected
    assert not any("max2" in c for c in table.columns)


def test_225_no_growth_wells_are_identifiable(table):
    flagged = table[table["no_growth"]]
    assert len(flagged) == 225
    assert (flagged["umax"] == 0).all()


def test_exactly_the_documented_29_wells_145_values_are_absent(table):
    full_grid = 24 * 29 * 3
    assert len(table) == full_grid - 29
    assert (full_grid - len(table)) * 5 == 145
    present = set(zip(table["strain"], table["condition"], table["well"]))
    for (strain, condition), wells in DROPPED_WELLS.items():
        for well in wells:
            assert (strain, condition, well) not in present
    assert sum(len(w) for w in DROPPED_WELLS.values()) == 29


def test_wells_with_missing_yp_are_dropped(table):
    # The 7 HMF_6 / Van_2 wells: umax > 0 but Yp NA upstream.
    for strain, condition in [("LBCM1046", "HMF_6"), ("LBCM1079", "HMF_6"),
                              ("LBCM37", "HMF_6"), ("ETRED", "Van_2"), ("LBCM109", "Van_2")]:
        cell = table[(table["strain"] == strain) & (table["condition"] == condition)]
        assert set(cell["well"]).isdisjoint(DROPPED_WELLS[(strain, condition)])


def test_replicate_counts_after_preprocessing(table):
    counts = table.groupby(["strain", "condition"]).size()
    assert ("ETRED", "Gal_2") not in counts.index
    assert set(counts[counts == 1].index) == ONE_REPLICATE_CELLS
    assert (counts == 2).sum() == 12
    assert len(counts) == 24 * 29 - 1


def test_preprocessing_matches_the_paper(table):
    assert not (table["lag"] == 0).any()
    assert (table["Yx"] <= 0.61).all()
    assert (table["Yp"] <= 0.61).all()
    assert (table["CDW"] <= 39.65).all()
    assert table[["Yx", "Yp", "CDW"]].notna().all().all()


def test_condition_metadata_and_strain_categories(table):
    conditions = table.drop_duplicates("condition").set_index("condition")
    assert len(conditions) == 29
    assert conditions.loc["NaCl_80", "chemical"] == "NaCl"
    assert conditions.loc["NaCl_80", "concentration_g_per_l"] == 80
    assert conditions.loc["NaCl_80", "dose"] == "high"
    assert conditions.loc["NaCl_25", "dose"] == "low"
    assert conditions.loc["Xyl_36", "initial_glucose_g_per_l"] == 5
    assert conditions.loc["Gal_2", "initial_glucose_g_per_l"] == 0
    categories = table.drop_duplicates("strain").set_index("strain")["strain_category"]
    assert categories["S288C"] == "lab"
    assert categories["PE2"] == "industrial"
    assert categories["LBCM1001"] == "culture-collection"


def test_recorded_upstream_commit_equals_the_pinned_commit():
    provenance = json.loads(build_trivellin_table.PROVENANCE_PATH.read_text())
    assert provenance["upstream_commit"] == build_trivellin_table.PINNED_COMMIT
    assert build_trivellin_table.PINNED_COMMIT == "923a2e872c216c058886bb0678197bf68632dd64"


def test_upstream_licence_is_committed_beside_the_table():
    licence = build_trivellin_table.LICENSE_PATH.read_text()
    assert "MIT License" in licence


def test_table_matches_its_recorded_sha256():
    # Any hand edit to the committed table must go through the build script.
    provenance = json.loads(build_trivellin_table.PROVENANCE_PATH.read_text())
    actual = hashlib.sha256(build_trivellin_table.TABLE_PATH.read_bytes()).hexdigest()
    assert actual == provenance["table_sha256"]


def test_concentration_is_the_upstream_value_for_every_condition(table):
    # Upstream encodes each condition's g/L in its name (e.g. HMF_0.5); the
    # sugar values also agree with plate_layout/sugar_initial_concentration.xlsx.
    conditions = table.drop_duplicates("condition")
    from_name = conditions["condition"].str.split("_").str[1].astype(float)
    assert (conditions["concentration_g_per_l"] == from_name).all()


def test_carbon_background_matches_the_upstream_plate_layout(table):
    conditions = table.drop_duplicates("condition").set_index("condition")
    assert set(conditions.index) == set(PLATE_LAYOUT)
    for condition, (group, glucose, other_sugar) in PLATE_LAYOUT.items():
        row = conditions.loc[condition]
        assert row["group"] == group, condition
        assert row["initial_glucose_g_per_l"] == glucose, condition
        assert row["initial_other_sugar_g_per_l"] == other_sugar, condition


# Fixture from Trivellin's own robusntess.Rmd (sic); see docs/DATA.md,
# "Upstream robustness fixture (#33)". Its input is the same trimmed
# Preprocessing.Rmd output as the committed table above, so a test against it
# proves our R code equals Trivellin's R code on the paper's preprocessed
# data. Whether that also matches the published figures rests on the
# unverified data.rds link, not on this fixture.
FIXTURES = Path(__file__).parent / "fixtures"
ROBUSTNESS_PROVENANCE = FIXTURES / "trivellin_robustness_upstream.provenance.json"
N_STRAINS = 24
N_PHENOTYPES = 5
N_REPLICATES = 3


def test_upstream_robustness_fixture_matches_its_recorded_sha256():
    files = json.loads(ROBUSTNESS_PROVENANCE.read_text())["files"]
    assert len(files) == 2
    for name, meta in files.items():
        actual = hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest()
        assert actual == meta["sha256"], name


def test_upstream_robustness_fixture_covers_every_strain_and_phenotype():
    robustness = pd.read_csv(FIXTURES / "trivellin_robustness_upstream.csv")
    replicates = pd.read_csv(FIXTURES / "trivellin_robustness_upstream_replicates.csv")
    assert len(robustness) == N_STRAINS * N_PHENOTYPES
    assert len(replicates) == N_STRAINS * N_PHENOTYPES * N_REPLICATES
    assert robustness.strain.nunique() == N_STRAINS
    assert robustness.phenotype.nunique() == N_PHENOTYPES
    # R = -variance/mean, normalised by a positive m, so it is negative
    # (closer to zero = more robust); a NaN would also fail this.
    assert (robustness.mean_R < 0).all()
