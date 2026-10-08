"""Robustness R: reproduction against Trivellin's own script, the paper/tool
mode difference, and the edge cases over HTTP."""

import re
from pathlib import Path
from typing import cast

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from strain_comparison.data import _table, all_conditions
from strain_comparison.robustness import RobustnessMode, robustness
from strain_comparison.schemas import YP_ETHANOL_NOTE, Phenotype

FIXTURE = Path(__file__).resolve().parent.parent / "strains" / "fixtures" / "trivellin_robustness_upstream.csv"
ALL = [c.id for c in all_conditions()]
ETHANOL = ["EtOH_45", "EtOH_90"]


def post(client, phenotype, conditions):
    return client.post("/comparison", json={"phenotype": phenotype, "condition_ids": conditions})


@pytest.mark.parametrize("phenotype", list(Phenotype))
def test_paper_mode_reproduces_trivellins_script_over_all_29_conditions(phenotype):
    fixture = pd.read_csv(FIXTURE).query("phenotype == @phenotype.value").set_index("strain").mean_R
    got = robustness(_table(), phenotype, ALL, RobustnessMode.PAPER)
    assert set(got) == set(fixture.index) and len(got) == 24
    for strain, entry in got.items():
        assert entry.k == 3
        assert entry.r == pytest.approx(fixture[strain], rel=1e-9, abs=1e-12), (strain, phenotype)


@pytest.mark.parametrize("phenotype", list(Phenotype))
@pytest.mark.parametrize("selection", [ALL, ETHANOL + ["HMF_6"], ["HMF_6", "Glu_20"], ["Glu_20", "Gal_2", "Van_2"]])
def test_tool_and_paper_modes_differ_only_for_yp_with_ethanol_selected(phenotype, selection):
    paper = robustness(_table(), phenotype, selection, RobustnessMode.PAPER)
    tool = robustness(_table(), phenotype, selection, RobustnessMode.TOOL)
    differs = any(paper[s].r != tool[s].r for s in paper)
    assert differs == (phenotype is Phenotype.Yp and bool(set(ETHANOL) & set(selection)))


def test_tool_mode_yp_over_all_conditions_equals_paper_mode_on_the_27_non_ethanol_ones():
    non_ethanol = [c for c in ALL if c not in ETHANOL]
    tool = robustness(_table(), Phenotype.Yp, ALL, RobustnessMode.TOOL)
    paper27 = robustness(_table(), Phenotype.Yp, non_ethanol, RobustnessMode.PAPER)
    assert {s: e.r for s, e in tool.items()} == {s: e.r for s, e in paper27.items()}


def test_r_is_disabled_below_two_conditions(client: TestClient):
    body = post(client, "CDW", ["HMF_6"]).json()
    assert body["robustness"] == {
        "enabled": False,
        "label": None,
        "disabled_message": "Select 2 or more conditions to see robustness scores",
        "yp_ethanol_note": None,
    }
    assert all(r["robustness"] is None for r in body["strains"])
    page = client.get("/", params={"phenotype": "CDW", "condition": ["HMF_6"]}).text
    assert "Select 2 or more conditions to see robustness scores" in page
    assert "closer to zero = more robust" not in page


def test_page_labels_the_column_and_notes_the_paper_uses_29_conditions(client: TestClient):
    page = client.get("/", params={"phenotype": "CDW", "condition": ["HMF_6", "Glu_20"]}).text
    assert "Robustness R (over your 2 selected conditions)" in page
    assert "closer to zero = more robust" in page
    assert "full set of 29 conditions" in page


def test_r_is_negative_and_never_used_for_ranking(client: TestClient):
    body = post(client, "CDW", ["HMF_6", "Glu_20"]).json()
    assert all(r["robustness"]["r"] < 0 for r in body["strains"])
    order = [r["strain"] for r in body["strains"]]
    ranked = sorted(body["strains"], key=lambda r: (r["avg_rank"], r["strain"]))
    assert order == [r["strain"] for r in ranked]


def test_undefined_when_the_strain_grew_in_none_of_the_selected_conditions(client: TestClient):
    t = _table()
    cond = t[t.no_growth].groupby(["strain", "condition"]).size()
    # a strain with no growth in every well of two conditions
    full = t.groupby(["strain", "condition"]).size()
    sizes = full.to_dict()
    dead: list[tuple[str, str]] = [cast(tuple[str, str], k) for k, n in cond.items() if n == sizes[k]]
    by_strain: dict[str, list[str]] = {}
    for strain, c in dead:
        by_strain.setdefault(strain, []).append(c)
    strain, conds = next((s, c) for s, c in by_strain.items() if len(c) >= 2)
    body = post(client, "umax", conds[:2]).json()
    row = next(r for r in body["strains"] if r["strain"] == strain)
    assert row["robustness"]["r"] is None and row["robustness"]["k"] == 0
    assert row["robustness"]["undefined_reason"] == "no_growth"
    assert row["robustness"]["undefined_text"].startswith("undefined (no growth in: ")
    assert all(c in row["robustness"]["undefined_text"] for c in conds[:2])
    page = client.get("/", params={"phenotype": "umax", "condition": conds[:2]}).text
    assert "undefined (no growth in: " in page


def test_partial_replicates_are_averaged_and_marked_k_of_3(client: TestClient):
    t = _table()
    # replicate 1 of one strain grew in neither condition; replicates 2, 3 did.
    pair = None
    for strain, g in t.groupby("strain"):
        for c1 in g.condition.unique():
            for c2 in g.condition.unique():
                if c1 >= c2:
                    continue
                sub = g[g.condition.isin([c1, c2])]
                z = sub.groupby("replicate").no_growth.all()
                if z.sum() == 1 and len(z) == 3:
                    pair = (strain, [c1, c2])
                    break
            if pair:
                break
        if pair:
            break
    assert pair, "dataset has no strain with exactly one all-no-growth replicate in a pair"
    strain, conds = pair
    body = post(client, "umax", conds).json()
    entry = next(r for r in body["strains"] if r["strain"] == strain)["robustness"]
    assert entry["k"] == 2 and entry["r"] is not None
    page = client.get("/", params={"phenotype": "umax", "condition": conds}).text
    assert "(2 of 3 replicates)" in page


def test_yp_with_ethanol_selected_says_it_excludes_and_differs_from_the_paper(client: TestClient):
    body = post(client, "Yp", ["EtOH_45", "Glu_20", "HMF_6"]).json()
    assert body["robustness"]["yp_ethanol_note"] == YP_ETHANOL_NOTE
    page = client.get("/", params={"phenotype": "Yp", "condition": ["EtOH_45", "Glu_20", "HMF_6"]}).text
    assert "Excludes EtOH_45/EtOH_90, where Yp is not a measurement; differs from the paper&#39;s published Yp R." in page


def test_no_ethanol_note_for_other_phenotypes_or_selections(client: TestClient):
    assert post(client, "CDW", ["EtOH_45", "Glu_20"]).json()["robustness"]["yp_ethanol_note"] is None
    assert post(client, "Yp", ["Glu_20", "HMF_6"]).json()["robustness"]["yp_ethanol_note"] is None


def test_yp_over_only_ethanol_conditions_is_undefined_not_a_number(client: TestClient):
    body = post(client, "Yp", ETHANOL).json()
    assert all(r["robustness"]["r"] is None for r in body["strains"])


def test_yp_r_cells_show_the_note_in_the_cell(client: TestClient):
    page = client.get("/", params={"phenotype": "Yp", "condition": ["EtOH_45", "Glu_20", "HMF_6"]}).text
    cells = re.findall(r'<td data-column-key="robustness">(.*?)</td>', page, flags=re.S)
    assert len(cells) == 24
    assert all(
        "Excludes EtOH_45/EtOH_90, where Yp is not a measurement; differs from the paper&#39;s published Yp R."
        in c
        for c in cells
    )


def test_yp_tool_vs_paper_mode_over_all_29_matches_the_figures_in_data_md():
    paper = robustness(_table(), Phenotype.Yp, ALL, RobustnessMode.PAPER)
    tool = robustness(_table(), Phenotype.Yp, ALL, RobustnessMode.TOOL)
    p = pd.Series({s: e.r for s, e in paper.items()})
    t = pd.Series({s: e.r for s, e in tool.items()})
    assert (t - p).abs().max() == pytest.approx(0.26, abs=0.005)
    assert p.mean() == pytest.approx(-0.92, abs=0.005)
    assert t.mean() == pytest.approx(-0.79, abs=0.005)
    assert (p.rank(ascending=False) != t.rank(ascending=False)).sum() == 6
