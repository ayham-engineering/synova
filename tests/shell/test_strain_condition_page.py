"""Engine 1's strain-condition simulation through the shell's HTTP surface.

Inputs are a strain and a condition from the committed Trivellin et al. 2023 table (CC BY 4.0; see
tests/engine1/test_strain_condition.py) and the typed starting values of a batch.
"""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
FORM = {
    "sc_temperature_c": "30",
    "sc_initial_sugar_g_per_l": "20",
    "sc_inoculum_g_per_l": "0.1",
    "sc_duration_hours": "72",
    "sc_seed": "2026",
    "sc_draws": "20",
}


def _text(html: str) -> str:
    plain = re.sub(r"<[^>]+>", " ", html)
    for entity, char in (("&nbsp;", " "), ("&rsquo;", "’"), ("&mdash;", "—"), ("&amp;", "&"), ("&#39;", "'")):
        plain = plain.replace(entity, char)
    return re.sub(r"\s+", " ", plain)


def _post(client: TestClient, strain: str, condition: str, **over: str):
    return client.post("/engine1/strain-condition", data={"sc_strain": strain, "sc_condition": condition, **FORM, **over})


def test_the_picker_enables_seventeen_conditions_and_greys_out_twelve_with_reasons(client: TestClient) -> None:
    page = client.get("/engine1/")
    options = re.findall(r'<option value="([^"]+)"([^>]*)>', page.text.split('id="sc_condition"')[1].split("</select>")[0])
    assert sum("disabled" not in attrs for _, attrs in options) == 17
    assert sum("disabled" in attrs for _, attrs in options) == 12
    text = _text(page.text)
    assert "Twelve of the 29 conditions" in text
    assert "count it twice" in text and "substrate inhibition" in text and "a sugar the model does not have" in text


def test_a_simulation_is_labelled_predicted_and_states_the_four_limits(client: TestClient) -> None:
    response = _post(client, "LBCM1001", "Furf_3")
    text = _text(response.text)

    assert response.status_code == 200
    assert 'id="strain-condition-result"' in response.text
    section = response.text.split('id="strain-condition"')[1]
    assert "predicted" in section.lower()
    assert "Engine 1 · Predicted" in response.text.replace("&middot;", "·").replace("&nbsp;", " ") or 'id="engine1-evidence-label"' in response.text
    assert "a modelling choice of the team and is not an established step" in text
    assert "only the speed of a batch changes between conditions, and never the amount of ethanol" in text
    assert "The stressor itself" in text and "is not in the model" in text
    assert "replicates (repeat cultures" in text and "not a full uncertainty estimate" in text
    assert "What this means" in text and "What it cannot tell you" in text


def test_the_predicted_time_course_is_shown_with_units_and_tags(client: TestClient) -> None:
    response = _post(client, "ETRED", "Glu_20")
    text = _text(response.text)
    assert 'id="strain-condition-timecourse"' in response.text
    assert "The predicted time course with the mean growth ratio" in text and "Ethanol (g/L)" in text


def test_a_partial_failure_shows_k_of_n_and_counts_the_no_growth_draws(client: TestClient) -> None:
    text = _text(_post(client, "LBCM1001", "Furf_3").text)
    assert "1 of 3 replicates did not grow" in text
    assert "draws picked a replicate that did not grow" in text
    assert "Maximum growth rate (1/h)" in text and "no growth" in text


def test_a_strain_that_did_not_grow_is_shown_as_no_growth_and_not_as_an_error(client: TestClient) -> None:
    response = _post(client, "LBCM1001", "AcAcid_6")
    text = _text(response.text)

    assert response.status_code == 200
    assert "No growth" in text and "3 of 3 replicates were flagged as no growth" in text
    assert "This is a measured result and not an error" in text
    assert 'id="strain-condition-bands-table"' not in response.text


def test_a_disabled_condition_is_refused_with_its_reason_beside_the_field(client: TestClient) -> None:
    response = _post(client, "CENPK7D", "EtOH_45")
    text = _text(response.text)

    assert response.status_code == 400
    assert "Your simulation was not run" in text
    assert "would count it twice" in text or "so adding it here would count it twice" in text
    assert 'aria-invalid="true"' in response.text


def test_a_missing_number_is_refused_in_a_full_sentence_and_the_values_are_kept(client: TestClient) -> None:
    response = _post(client, "ETRED", "Glu_20", sc_temperature_c="")
    assert response.status_code == 400
    assert "The temperature must be a number, in degrees Celsius." in _text(response.text)
    assert 'value="20"' in response.text


def test_the_same_seed_gives_the_same_bands(client: TestClient) -> None:
    first = _text(_post(client, "PE2", "NaCl_25").text)
    second = _text(_post(client, "PE2", "NaCl_25").text)
    assert first == second


def test_strain_comparison_renders_exactly_as_before_and_never_reads_the_simulation(client: TestClient) -> None:
    before = client.get("/strain-comparison/").text
    _post(client, "LBCM1001", "Furf_3")
    after = client.get("/strain-comparison/").text
    assert before == after
    for path in (REPO_ROOT / "strain_comparison").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "strain_condition" not in source and "strain_view" not in source and "engine1" not in source, path
    for name in ("strain_condition.py", "strain_view.py"):
        assert "strain_comparison" not in (REPO_ROOT / "engine1" / name).read_text(encoding="utf-8")
