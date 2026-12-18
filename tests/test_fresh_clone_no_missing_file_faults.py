"""A fresh clone answers everywhere: no missing local file produces a 500.

`make install && make run` is meant to be enough. A fresh clone has no `Data/`
folder, so Engine 2's three full reference files and Lab data's Ensembl
reference are all absent. This module runs every page and every tool of all
four apps in that state and requires that none of them faults: a tool either
works, or refuses the input with a 400, or says plainly that a file is missing
and how to get it.

Engine 1, Strain comparison and the rest of Lab data read only files that are
committed (`engine1/data/*.json`, `strains/data/trivellin_phenotypes.csv`,
`strain_comparison/*.csv`, `labdata/data/smooth_spline_knot_counts.csv`), so
they need nothing installed; these tests are what would notice if that changed.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from shell.app import app
from tests.engine2.real_fixtures import FIXTURES
from tests.labdata.test_fermentation_runs import _template as fermentation_template
from tests.labdata.test_growth_curves import _template as growth_template
from tests.labdata.test_qpcr_pages import FORM as QPCR_FORM
from tests.labdata.test_qpcr_pages import PFAFFL

EXAMPLES = Path(__file__).resolve().parents[1] / "shell" / "static" / "examples"

PAGES = [
    "/",
    "/engine1/",
    "/engine2/",
    "/strain-comparison/",
    "/lab-data/",
    "/engine2/lab-genes",
    "/lab-data/fermentation-run-template.csv",
    "/lab-data/growth-curves-template.csv",
    "/lab-data/qpcr-template.csv",
]


@pytest.fixture
def fresh_clone(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> TestClient:
    """No `ENGINE2_*_PATH`, no `Data/` folder and no installed Ensembl reference."""
    for variable in ("ENGINE2_R64_PATH", "ENGINE2_GAF_PATH", "ENGINE2_CATALOG_PATH"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("LABDATA_REFERENCE_PATH", str(tmp_path / "absent.fa.gz"))
    monkeypatch.chdir(tmp_path)
    return TestClient(app)


@pytest.mark.parametrize("page", PAGES)
def test_every_page_answers_without_a_fault(fresh_clone: TestClient, page: str) -> None:
    assert fresh_clone.get(page).status_code < 500


def test_engine_1_simulates_a_batch(fresh_clone: TestClient) -> None:
    response = fresh_clone.post(
        "/engine1/",
        data={"temperature_c": "30", "initial_sugar_g_per_l": "100", "inoculum_g_per_l": "0.5", "duration_hours": "48"},
    )
    assert response.status_code < 500, response.text


def test_strain_comparison_ranks_the_strains(fresh_clone: TestClient) -> None:
    response = fresh_clone.post("/strain-comparison/comparison", json={"profile": "none", "conditions": []})
    assert response.status_code < 500, response.text


def test_each_lab_data_tool_answers_without_a_fault(fresh_clone: TestClient) -> None:
    run = fresh_clone.post(
        "/lab-data/fermentation-run",
        files={"file": ("run.csv", fermentation_template("R1").encode("utf-8"), "text/csv")},
    )
    assert run.status_code < 500, run.text

    growth = fresh_clone.post(
        "/lab-data/growth-curves",
        files={"file": ("growth.csv", growth_template("Furf_1").encode("utf-8"), "text/csv")},
    )
    assert growth.status_code < 500, growth.text

    qpcr = fresh_clone.post(
        "/lab-data/qpcr",
        files={"file": ("q.csv", PFAFFL.encode("utf-8"), "text/csv")},
        data=QPCR_FORM,
    )
    assert qpcr.status_code < 500, qpcr.text

    sequences = fresh_clone.post(
        "/lab-data/sequences",
        data={"genes": "", "primers": "ADH1,GCTTCTGACAAGATTATTAAG,GTAGTCAACCATTTCTTCAGC", "max_mismatches": "3"},
    )
    assert sequences.status_code < 500, sequences.text
    assert "make reference" in sequences.text


def test_engine_2_runs_both_input_paths(fresh_clone: TestClient) -> None:
    precomputed = fresh_clone.post(
        "/engine2/uploads/precomputed",
        files={"file": (FIXTURES / "schurch2016_deseq2_snf2_vs_wt_200genes.csv").read_bytes()},
    )
    assert precomputed.status_code < 500, precomputed.text

    raw = fresh_clone.post(
        "/engine2/uploads/raw-counts",
        files={"file": (EXAMPLES / "schurch2016_counts_wt_vs_snf2_200genes.csv").read_bytes()},
    )
    assert raw.status_code < 500, raw.text
