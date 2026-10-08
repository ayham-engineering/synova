"""Gap statements: chemistry through the JSON response, and input isolation."""

import pytest
from fastapi.testclient import TestClient

CONDS = ["HMF_6", "Gal_2"]


def post(client: TestClient, **extra):
    return client.post("/comparison", json={"phenotype": "CDW", "condition_ids": CONDS, **extra})


def gaps(client, sugar, conc):
    return post(client, sugar_type=sugar, sugar_g_per_l=conc).json()["gaps"]


def test_sucrose_300(client):
    g = gaps(client, "sucrose", 300)
    assert (g["hexose_equivalent_g_per_l"], g["ratio"], g["ethanol_max_g_per_l"]) == (315.8, 4.86, 161.4)
    assert (g["osmolarity_osmol_per_l"], g["osmolarity_hydrolysed_osmol_per_l"]) == (0.876, 1.753)
    assert g["basis"] == "315.8 g/L hexose-equivalent (300 g/L sucrose × 1.053)"
    assert g["nacl_reference_osmol_per_l"] == 2.738


def test_glucose_200(client):
    g = gaps(client, "glucose", 200)
    assert (g["ratio"], g["ethanol_max_g_per_l"], g["osmolarity_osmol_per_l"]) == (3.08, 102.2, 1.110)


def test_glucose_50_is_all_no_gap(client):
    g = gaps(client, "glucose", 50)
    assert (g["ratio"], g["ethanol_max_g_per_l"], g["osmolarity_osmol_per_l"]) == (0.77, 25.6, 0.278)
    for k in ("sugar_clause", "ethanol_clause", "osmolarity_clause"):
        assert "no gap" in g[k].lower()


def test_fructose_65_is_no_gap(client):
    g = gaps(client, "fructose", 65)
    assert g["ratio"] == 1.0 and "no gap" in g["sugar_clause"].lower()


@pytest.mark.parametrize("conc", [0, -5])
def test_non_positive_rejected(client, conc):
    assert post(client, sugar_type="glucose", sugar_g_per_l=conc).status_code == 422
    assert client.get("/", params={"phenotype": "CDW", "condition": "HMF_6",
                                   "sugar_type": "glucose", "sugar_g_per_l": conc}).status_code == 400


def test_sugar_needs_both_fields(client):
    assert post(client, sugar_type="glucose").status_code == 422


def test_no_inputs_no_gaps(client):
    assert post(client).json()["gaps"] is None


def test_temperature_clause(client):
    assert "matches the dataset" in post(client, process_temperature_c=30).json()["gaps"]["temperature_clause"]
    t = post(client, process_temperature_c=37).json()["gaps"]["temperature_clause"]
    assert "37 °C" in t and "only 30 °C" in t


def test_inputs_change_no_rank_mean_or_r(client):
    base = post(client).json()
    other = post(client, sugar_type="sucrose", sugar_g_per_l=300, process_temperature_c=37).json()
    base.pop("gaps"), other.pop("gaps")
    assert base == other


def test_html_shows_gaps_url_roundtrip(client):
    r = client.get("/", params={"phenotype": "CDW", "condition": CONDS, "sugar_type": "sucrose",
                                "sugar_g_per_l": "300", "process_temperature_c": "37"})
    assert r.status_code == 200
    for text in ("315.8 g/L hexose-equivalent (300 g/L sucrose × 1.053)", "4.86×",
                 "Your concentration sets the gap statements; the strain data are fixed at the conditions Trivellin tested.",
                 "this dataset tested only 30 °C", 'value="37"', 'value="300"'):
        assert text in r.text


def test_temperature_alone_changes_no_result(client):
    base = post(client).json()
    other = post(client, process_temperature_c=37).json()
    assert other.pop("gaps")["temperature_clause"]
    base.pop("gaps")
    assert base == other


def test_gaps_sit_inside_the_disclosure_panel(client):
    r = client.get("/", params={"phenotype": "CDW", "condition": "HMF_6",
                                "sugar_type": "glucose", "sugar_g_per_l": "200"})
    panel = r.text.split('id="disclosure-panel"')[1].split("</section>")[0]
    assert "gap-statements" in panel and "3.08×" in panel


@pytest.mark.parametrize("params", [
    {"sugar_type": "maltose", "sugar_g_per_l": "5"},
    {"sugar_type": "glucose", "sugar_g_per_l": "abc"},
    {"sugar_type": "glucose"},
    {"sugar_g_per_l": "5"},
    {"sugar_type": "glucose", "sugar_g_per_l": "5", "process_temperature_c": "hot"},
    {"sugar_type": "glucose", "sugar_g_per_l": "nan"},
])
def test_html_rejects_bad_sugar_inputs(client, params):
    r = client.get("/", params={"phenotype": "CDW", "condition": "HMF_6", **params})
    assert r.status_code == 400


def test_displayed_limits_agree_with_the_gap_constants():
    from strain_comparison import gaps as g
    from strain_comparison.schemas import DATASET_LIMITS

    text = " ".join(DATASET_LIMITS)
    assert f"{g.DATASET_TEMPERATURE_C:g} °C" in text
    assert f"{g.LIMIT_SUGAR_G_PER_L:g} g/L" in text


SCREEN_NOTE = (
    "Your concentration sets the gap statements; the strain data are fixed "
    "at the conditions Trivellin tested."
)


@pytest.mark.parametrize("params", [
    {},
    {"phenotype": "CDW", "condition": "HMF_6"},
    {"phenotype": "CDW", "condition": "HMF_6", "process_temperature_c": "37"},
])
def test_screen_note_shown_with_the_process_inputs(client, params):
    html = client.get("/", params=params).text
    fieldset = html.split('class="process-inputs"')[1].split("</fieldset>")[0]
    assert SCREEN_NOTE in fieldset
    assert html.count(SCREEN_NOTE) == 1
