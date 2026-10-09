"""The strain x condition overview prints real medians from the committed
table, with the same no-growth and no-data rules the comparison uses."""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from strain_comparison.app import app
from strain_comparison.data import TABLE_PATH
from strain_comparison.heatmap import PLACES, heatmap_data
from strain_comparison.schemas import Phenotype


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return pd.read_csv(TABLE_PATH)


def test_every_panel_is_the_full_strain_by_condition_grid(table: pd.DataFrame) -> None:
    data = heatmap_data()
    assert len(data["strains"]) == table["strain"].nunique() == 24
    assert len(data["conditions"]) == table["condition"].nunique() == 29
    assert [p["phenotype"] for p in data["panels"]] == [p.value for p in Phenotype]
    for panel in data["panels"]:
        assert len(panel["rows"]) == 24 and all(len(r["cells"]) == 29 for r in panel["rows"])


def test_each_printed_value_is_the_median_of_that_cells_replicates(table: pd.DataFrame) -> None:
    data = heatmap_data()
    checked = 0
    for panel in data["panels"]:
        phenotype = Phenotype(panel["phenotype"])
        for row in panel["rows"]:
            for condition, cell in zip(data["conditions"], row["cells"]):
                if cell["kind"] != "value":
                    continue
                wells = table[(table["strain"] == row["strain"]) & (table["condition"] == condition)]
                expected = float(wells[phenotype.value].dropna().median())
                assert cell["text"] == f"{expected:.{PLACES[phenotype]}f}"
                checked += 1
    assert checked > 2000


def test_no_growth_is_written_as_no_growth_and_ethanol_has_no_yp(table: pd.DataFrame) -> None:
    data = heatmap_data()
    yp = next(p for p in data["panels"] if p["phenotype"] == "Yp")
    by_strain = {r["strain"]: dict(zip(data["conditions"], r["cells"])) for r in yp["rows"]}
    # CENPK7D did not grow in any replicate of HMF_6.
    wells = table[(table["strain"] == "CENPK7D") & (table["condition"] == "HMF_6")]
    assert wells["no_growth"].all()
    assert by_strain["CENPK7D"]["HMF_6"]["kind"] == "nogrowth"
    assert "no growth" in by_strain["CENPK7D"]["HMF_6"]["title"]
    # Ethanol is the stressor in the ethanol conditions, so Yp there is not reported.
    assert by_strain["CENPK7D"]["EtOH_45"]["kind"] == "none"


def test_the_page_prints_a_cell_for_every_strain_and_condition_in_every_panel() -> None:
    page = TestClient(app).get("/").text
    for phenotype in Phenotype:
        assert f'id="hm-panel-{phenotype.value}"' in page
    assert page.count('class="hc ') == 24 * 29 * 5
