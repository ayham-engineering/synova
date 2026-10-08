"""Strain comparison's HTTP surface: what a caller posts and what comes back."""

import re

import pandas as pd

from fastapi.testclient import TestClient

from strain_comparison.data import TABLE_PATH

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


def _cells(html: str) -> list[str]:
    return re.findall(r"<td[^>]*>(.*?)</td>", html, flags=re.S)


def test_n1_flag_sits_on_the_n1_cells_and_only_there(client: TestClient):
    label = "n = 1: single replicate, no spread estimate"
    cells = [
        cell
        for c in _all_condition_ids(client)
        for cell in _cells(client.get(f"/?phenotype=CDW&condition={c}").text)
    ]
    single = [cell for cell in cells if "n = 1<" in cell]
    assert single
    assert all(label in cell and "status-flagged" in cell and "±" not in cell for cell in single)
    assert not any(label in cell for cell in cells if "n = 1<" not in cell)


def test_n2_sd_carries_the_weak_spread_tooltip(client: TestClient):
    html = "".join(
        client.get(f"/?phenotype=CDW&condition={c}").text for c in _all_condition_ids(client)
    )
    assert "very weak estimate of spread" in html


def test_page_marks_no_growth(client: TestClient):
    html = "".join(client.get(f"/?phenotype=umax&condition={c}").text for c in _all_condition_ids(client))
    assert "no growth" in html


def _all_condition_ids(client: TestClient) -> list[str]:
    html = client.get("/").text
    return re.findall(r'name="condition" value="([^"]+)"', html)


def _partial_no_growth_cell(client: TestClient, phenotype: str):
    for cond in _all_condition_ids(client):
        for row in post(client, phenotype, [cond]).json()["strains"]:
            cell = row["cells"][cond]
            if "some_no_growth" in cell["flags"]:
                return row["strain"], cond, cell
    raise AssertionError("no partial no-growth cell")


def test_partial_no_growth_keeps_the_zeros_for_umax(client: TestClient):
    """The paper's table holds umax = 0 for a well that did not grow, so
    the mean includes it and n counts it."""
    strain, cond, cell = _partial_no_growth_cell(client, "umax")
    table = pd.read_csv(TABLE_PATH)
    wells = table[(table["strain"] == strain) & (table["condition"] == cond)]
    assert cell["n"] == len(wells)
    grew = wells[~wells["no_growth"]]["umax"]
    assert abs(cell["mean"] - wells["umax"].mean()) < 1e-12
    assert cell["mean"] < grew.mean()
    lag = next(r for r in post(client, "lag", [cond]).json()["strains"] if r["strain"] == strain)
    lag_cell = lag["cells"][cond]
    # lag is NA where a well did not grow, so it covers only wells that grew.
    assert lag_cell["n"] == cell["n"] - cell["n_no_growth"]


def test_lag_cells_say_the_mean_covers_only_wells_that_grew(client: TestClient):
    html = client.get("/?phenotype=lag&condition=HMF_6").text
    assert "Mean covers only the wells that grew" in html
    assert "Mean covers only the wells that grew" not in client.get(
        "/?phenotype=umax&condition=HMF_6"
    ).text


def test_partial_no_growth_is_flagged_beside_the_value(client: TestClient):
    _, cond, cell = _partial_no_growth_cell(client, "umax")
    html = client.get(f"/?phenotype=umax&condition={cond}").text
    assert f"{cell['n_no_growth']} replicate(s) no growth" in html


def _sorted_column_cells(html: str) -> list[str]:
    """The sorted condition's cell in each body row, in page order."""
    rows = re.findall(r"<tr>(.*?)</tr>", html, flags=re.S)
    return [_cells(row)[1] for row in rows if "<td" in row]


def test_sorted_page_says_ranked_last_on_no_growth_cells_and_not_ranked_on_no_data(
    client: TestClient,
):
    seen = set()
    for cond in _all_condition_ids(client):
        for phenotype in ("umax", "CDW"):
            strains = post(client, phenotype, [cond]).json()["strains"]
            html = client.get(f"/?phenotype={phenotype}&condition={cond}").text
            cells = _sorted_column_cells(html)
            assert len(cells) == len(strains)
            for row, cell in zip(strains, cells):
                status = row["cells"][cond]["status"]
                seen.add(status)
                assert ("ranked last (no growth)" in cell) == (status == "no_growth")
                assert ("not ranked (no data)" in cell) == (status == "no_data")
                assert "unranked" not in cell
    assert {"no_growth", "no_data"} <= seen


def test_lag_cell_with_one_grown_well_and_two_no_growth_wells(client: TestClient):
    """LBCM1001 x Ara_4: 3 wells, 2 did not grow. Lag is NA where a well
    did not grow, so the lag mean rests on one value."""
    body = post(client, "lag", ["Ara_4"]).json()
    cell = next(r for r in body["strains"] if r["strain"] == "LBCM1001")["cells"]["Ara_4"]
    assert (cell["n"], cell["n_no_growth"], cell["sd"]) == (1, 2, None)
    html = client.get("/?phenotype=lag&condition=Ara_4").text
    row = next(
        r for r in re.findall(r"<tr>(.*?)</tr>", html, flags=re.S) if "LBCM1001 (" in r
    )
    lag = _cells(row)[1]
    assert "n = 1: single replicate, no spread estimate" in lag
    assert "2 replicate(s) no growth" in lag


def test_single_condition_order_is_means_then_no_growth_then_no_data(client: TestClient):
    for cond in _all_condition_ids(client):
        statuses = [r["cells"][cond]["status"] for r in post(client, "umax", [cond]).json()["strains"]]
        order = {"ok": 0, "no_growth": 1, "no_data": 2}
        assert [order[s] for s in statuses] == sorted(order[s] for s in statuses)


def test_json_conditions_carry_a_condition_label(client: TestClient):
    condition = post(client, "CDW", ["HMF_6"]).json()["conditions"][0]
    assert condition["condition_label"] == "HMF 6 g/L (high)"


# --- multi-condition average rank (#36) ---


def test_ranks_are_consistent_with_the_means_and_ties_share_a_rank(client: TestClient):
    conds = ["HMF_6", "AcAcid_4.5"]
    for phenotype in ("CDW", "lag"):
        body = post(client, phenotype, conds).json()
        lower = body["direction"] == "lower_better"
        for cond in conds:
            ok = [
                (r["ranks"][cond], r["cells"][cond]["mean"])
                for r in body["strains"]
                if r["cells"][cond]["status"] == "ok"
            ]
            for rank_a, mean_a in ok:
                for rank_b, mean_b in ok:
                    ahead = mean_a < mean_b if lower else mean_a > mean_b
                    assert (rank_a < rank_b) == ahead
                    assert (rank_a == rank_b) == (mean_a == mean_b)
            assert min(rank for rank, _ in ok) == 1


def test_equal_means_share_a_rank():
    from strain_comparison.data import _ranks
    from strain_comparison.schemas import Cell, CellStatus, StrainRow

    def row(name, status, mean=None):
        return StrainRow(strain=name, strain_category="lab", cells={"c": Cell(status=status, mean=mean)})

    rows = [
        row("a", CellStatus.OK, 2.0),
        row("b", CellStatus.OK, 2.0),
        row("c", CellStatus.OK, 1.0),
        row("d", CellStatus.NO_GROWTH),
        row("e", CellStatus.NO_GROWTH),
        row("f", CellStatus.NO_DATA),
    ]
    assert _ranks(rows, "c", lower_better=False) == {"a": 1, "b": 1, "c": 3, "d": 4, "e": 4}
    assert _ranks(rows, "c", lower_better=True) == {"c": 1, "a": 2, "b": 2, "d": 4, "e": 4}


def test_lag_ranks_shortest_first_and_cdw_largest_first(client: TestClient):
    for phenotype, sign in (("lag", 1), ("CDW", -1)):
        body = post(client, phenotype, ["HMF_6", "AcAcid_4.5"]).json()
        ranked = sorted(
            (r["ranks"]["HMF_6"], r["cells"]["HMF_6"]["mean"])
            for r in body["strains"]
            if r["cells"]["HMF_6"]["status"] == "ok"
        )
        means = [m * sign for _, m in ranked]
        assert means == sorted(means)


def test_no_growth_ranks_last_in_the_condition_and_tied(client: TestClient):
    found = False
    for cond in _all_condition_ids(client):
        partner = "HMF_6" if cond != "HMF_6" else "Furf_1"  # a condition may not repeat
        body = post(client, "umax", [cond, partner]).json()
        grown = [r for r in body["strains"] if r["cells"][cond]["status"] == "ok"]
        dead = [r for r in body["strains"] if r["cells"][cond]["status"] == "no_growth"]
        if not dead or not grown:
            continue
        found = True
        assert len({r["ranks"][cond] for r in dead}) == 1
        assert dead[0]["ranks"][cond] > max(r["ranks"][cond] for r in grown)
    assert found


def test_no_data_is_left_out_of_the_rank(client: TestClient):
    body = post(client, "CDW", ["Gal_2", "HMF_6"]).json()
    etred = next(r for r in body["strains"] if r["strain"] == "ETRED")
    assert "Gal_2" not in etred["ranks"]
    assert (etred["n_ranked"], body["n_conditions"]) == (1, 2)
    assert etred["avg_rank"] == etred["ranks"]["HMF_6"]


def test_yp_under_ethanol_conditions_is_no_data_for_every_strain(client: TestClient):
    conditions = post(client, "Yp", _all_condition_ids(client)).json()["conditions"]
    ethanol = [c["id"] for c in conditions if c["chemical"] == "ethanol"]
    assert len(ethanol) == 2
    body = post(client, "Yp", [*ethanol, "HMF_6"]).json()
    for cond in ethanol:
        assert all(r["cells"][cond]["status"] == "no_data" for r in body["strains"])
        assert all(cond not in r["ranks"] for r in body["strains"])


def test_a_strain_with_no_result_anywhere_reads_no_result_and_sorts_last(client: TestClient):
    html = client.get("/?phenotype=Yp&condition=EtOH_45&condition=EtOH_90").text
    rows = _rows_by_strain(html)
    avg, status = _column(html, "avg_rank"), _column(html, "status")
    assert rows and all("no result (0 of 2)" in c[avg] for c in rows.values())
    assert all("0 of 2 conditions" in c[status] for c in rows.values())
    mixed = client.get("/?phenotype=Yp&condition=EtOH_45&condition=HMF_6").text
    assert all("avg rank (1 of 2)" in c[_column(mixed, "avg_rank")] for c in _rows_by_strain(mixed).values())


def test_single_condition_page_has_no_average_rank_columns(client: TestClient):
    html = client.get("/?phenotype=CDW&condition=HMF_6").text
    assert "avg_rank" not in html and "avg rank" not in html


def test_avg_rank_is_the_mean_over_the_k_conditions_with_a_result(client: TestClient):
    body = post(client, "CDW", ["Gal_2", "HMF_6", "AcAcid_4.5"]).json()
    for row in body["strains"]:
        ranks = list(row["ranks"].values())
        assert row["n_ranked"] == len(ranks)
        assert row["avg_rank"] == sum(ranks) / len(ranks)


def test_strains_are_ordered_by_avg_rank_and_k_lt_n_is_not_demoted(client: TestClient):
    body = post(client, "CDW", ["Gal_2", "HMF_6", "AcAcid_4.5"]).json()
    strains = body["strains"]
    avgs = [r["avg_rank"] for r in strains]
    assert None not in avgs and avgs == sorted(avgs)
    partial = [i for i, r in enumerate(strains) if r["n_ranked"] < body["n_conditions"]]
    full = [i for i, r in enumerate(strains) if r["n_ranked"] == body["n_conditions"]]
    assert partial and full
    # A partial strain sits ahead of a full one it beats: not pushed down.
    assert any(p < f for p in partial for f in full)


def _column(html: str, key: str) -> int:
    """Index of the column with `key` (data-column-key), so tests do not depend on column order."""
    keys = re.findall(r"<th[^>]*data-column-key=\"([^\"]+)\"", html)
    return keys.index(key)


def _rows_by_strain(html: str) -> dict[str, list[str]]:
    rows = re.findall(r"<tr>(.*?)</tr>", html, flags=re.S)
    return {_cells(r)[0].split(" (")[0].strip(): _cells(r) for r in rows if "<td" in r}


def test_page_shows_avg_rank_k_of_n_and_ochre_label_only_when_k_lt_n(client: TestClient):
    html = client.get("/?phenotype=CDW&condition=Gal_2&condition=HMF_6&condition=AcAcid_4.5").text
    rows = _rows_by_strain(html)
    avg, status = _column(html, "avg_rank"), _column(html, "status")
    assert "avg rank (2 of 3)" in rows["ETRED"][avg]
    assert "status-flagged" in rows["ETRED"][status] and "2 of 3 conditions" in rows["ETRED"][status]
    assert "avg rank (3 of 3)" in rows["CENPK7D"][avg]
    assert "status-flagged" not in rows["CENPK7D"][status]


def test_page_shows_each_strains_category(client: TestClient):
    body = post(client, "CDW", ["HMF_6", "Gal_2"]).json()
    html = client.get("/?phenotype=CDW&condition=HMF_6&condition=Gal_2").text
    rows = _rows_by_strain(html)
    for row in body["strains"]:
        assert row["strain_category"] in {"lab", "industrial", "culture-collection"}
        assert f"({row['strain_category']})" in rows[row["strain"]][0]
