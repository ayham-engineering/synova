"""Strain comparison's HTTP surface: what a caller posts and what comes back."""

import re

from fastapi.testclient import TestClient

LABEL = "measured — Trivellin et al. 2023"
DOI = "10.26508/lsa.202302215"


def post(client: TestClient, phenotype="CDW", conditions=("HMF_6",)):
    return client.post("/comparison", json={"phenotype": phenotype, "condition_ids": list(conditions)})


def test_health(client: TestClient):
    assert client.get("/health").json() == {"status": "ok"}


def test_json_response_carries_evidence_label_and_doi(client: TestClient):
    body = post(client).json()
    assert body["evidence_label"] == LABEL
    assert body["evidence_type"] == "measured"
    assert body["doi"] == DOI
    assert body["doi_url"] == f"https://doi.org/{DOI}"


def test_phenotype_is_required(client: TestClient):
    assert client.post("/comparison", json={"condition_ids": ["HMF_6"]}).status_code == 422


def test_unknown_phenotype_is_rejected(client: TestClient):
    assert post(client, phenotype="umax2").status_code == 422


def test_condition_ids_must_be_non_empty(client: TestClient):
    assert post(client, conditions=()).status_code == 422


def test_unknown_condition_is_rejected_explicitly(client: TestClient):
    response = post(client, conditions=("HMF_6", "Nope_1"))
    assert response.status_code == 422
    assert "Nope_1" in response.json()["detail"]


def test_json_reports_mean_sd_and_n_per_condition(client: TestClient):
    body = post(client, "lag", ["AcAcid_4.5"]).json()
    row = next(r for r in body["strains"] if r["strain"] == "CENPK7D")
    cell = row["cells"]["AcAcid_4.5"]
    assert cell["n"] == 3
    assert abs(cell["mean"] - 7.3622) < 1e-3
    assert cell["sd"] > 0


def test_lost_replicates_flagged_at_n1_and_n2(client: TestClient):
    cells = [
        cell
        for cond in _all_condition_ids(client)
        for cell in (
            row["cells"][cond]
            for row in post(client, "CDW", [cond]).json()["strains"]
        )
    ]
    single = [c for c in cells if "single_replicate" in c["flags"]]
    double = [c for c in cells if "weak_sd" in c["flags"]]
    assert single and all(c["n"] == 1 and c["sd"] is None for c in single)
    assert double and all(c["n"] == 2 and c["sd"] is not None for c in double)


def test_etred_in_gal_2_is_no_data(client: TestClient):
    body = post(client, "CDW", ["Gal_2"]).json()
    row = next(r for r in body["strains"] if r["strain"] == "ETRED")
    assert row["cells"]["Gal_2"]["status"] == "no_data"


def test_no_growth_is_distinct_from_no_data(client: TestClient):
    statuses = {
        row["cells"][cond]["status"]
        for cond in _all_condition_ids(client)
        for row in post(client, "umax", [cond]).json()["strains"]
    }
    assert {"ok", "no_growth", "no_data"} <= statuses


def test_direction_is_fixed_per_phenotype(client: TestClient):
    assert post(client, "lag").json()["direction"] == "lower_better"
    for p in ("CDW", "Yx", "Yp", "umax"):
        assert post(client, p).json()["direction"] == "higher_better"


def test_single_condition_sorts_by_mean_in_the_better_direction(client: TestClient):
    def means(phenotype):
        body = post(client, phenotype, ["HMF_6"]).json()
        return [r["cells"]["HMF_6"]["mean"] for r in body["strains"]]

    high = [m for m in means("CDW") if m is not None]
    assert high == sorted(high, reverse=True)
    low = [m for m in means("lag") if m is not None]
    assert low == sorted(low)


def test_page_has_unselected_phenotype_and_29_grouped_conditions(client: TestClient):
    html = client.get("/").text
    assert 'value="" selected' in html
    assert len(re.findall(r'type="checkbox" name="condition"', html)) == 29
    assert html.count("<fieldset>") == 14


def test_dose_label_is_shown_with_the_real_concentration(client: TestClient):
    assert "HMF 6 g/L (high)" in client.get("/").text


def test_page_carries_label_doi_and_disclosure_before_any_result(client: TestClient):
    html = client.get("/").text
    assert LABEL in html
    assert f'href="https://doi.org/{DOI}"' in html
    assert 'id="disclosure-panel"' in html


def test_disclosure_lists_the_static_limits(client: TestClient):
    html = client.get("/?phenotype=CDW&condition=HMF_6").text
    for limit in ("30 °C only", "Aerobic shaken microplates", "Glucose 20–65 g/L", "No fructose or sucrose tested"):
        assert limit in html


def test_disclosure_present_whenever_results_render(client: TestClient):
    html = client.get("/?phenotype=CDW&condition=HMF_6&condition=Gal_2").text
    assert 'id="comparison-table"' in html
    assert 'id="disclosure-panel"' in html


def test_disclosure_present_on_rejections(client: TestClient):
    for query in ("?phenotype=CDW", "?condition=HMF_6", "?phenotype=bad&condition=HMF_6", "?phenotype=CDW&condition=Nope"):
        response = client.get("/" + query)
        assert response.status_code == 400
        assert 'id="disclosure-panel"' in response.text
        assert 'id="comparison-table"' not in response.text


def test_header_shows_direction(client: TestClient):
    assert "↓ better" in client.get("/?phenotype=lag&condition=HMF_6").text
    assert "↑ better" in client.get("/?phenotype=CDW&condition=HMF_6").text


def test_page_cells_show_n_and_ochre_flag_with_text(client: TestClient):
    html = "".join(
        client.get(f"/?phenotype=CDW&condition={c}").text for c in _all_condition_ids(client)
    )
    assert "n = 1: no SD" in html and "status-flagged" in html
    assert "no data" in html
    assert "very weak estimate of spread" in html


def test_page_marks_no_growth(client: TestClient):
    html = "".join(client.get(f"/?phenotype=umax&condition={c}").text for c in _all_condition_ids(client))
    assert "no growth" in html


def _all_condition_ids(client: TestClient) -> list[str]:
    html = client.get("/").text
    return re.findall(r'name="condition" value="([^"]+)"', html)
