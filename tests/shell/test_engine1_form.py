"""Engine 1's grid-specification form and condition ranking, rendered
through the shell (issue #24).

Driven through the shell's HTTP surface, the highest seam in the
codebase, per the shared-frontend spec's "Testing Decisions". Assertions
are on rendered content and stable element IDs; nothing here names a
template, a macro or a CSS class.
"""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

VALID_FORM_SUBMISSION = {
    "temperature_c_low": 25.0,
    "temperature_c_high": 35.0,
    "temperature_c_step": 5.0,
    "initial_sugar_g_per_100g_low": 20.0,
    "initial_sugar_g_per_100g_high": 40.0,
    "initial_sugar_g_per_100g_step": 10.0,
    "inoculum_percent_low": 10.0,
    "inoculum_percent_high": 30.0,
    "inoculum_percent_step": 10.0,
    "duration_hours": 72.0,
}

STALLED_FORM_SUBMISSION = {
    "temperature_c_low": 30.0,
    "temperature_c_high": 31.0,
    "temperature_c_step": 1.0,
    "initial_sugar_g_per_100g_low": 80.0,
    "initial_sugar_g_per_100g_high": 81.0,
    "initial_sugar_g_per_100g_step": 1.0,
    "inoculum_percent_low": 20.0,
    "inoculum_percent_high": 21.0,
    "inoculum_percent_step": 1.0,
    "duration_hours": 96.0,
}


# The form


def test_the_form_exposes_low_high_step_for_all_three_variables_and_the_horizon(
    client: TestClient,
) -> None:
    body = client.get("/engine1/").text

    for variable in ("temperature_c", "initial_sugar_g_per_100g", "inoculum_percent"):
        for suffix in ("low", "high", "step"):
            assert f'name="{variable}_{suffix}"' in body, f"missing {variable}_{suffix} input"
    assert 'name="duration_hours"' in body


def test_each_cited_variable_shows_its_bounds_and_citation(client: TestClient) -> None:
    body = client.get("/engine1/").text

    temperature_bounds = re.search(r'id="temperature_c-bounds"[^>]*>(.*?)</p>', body, re.DOTALL)
    assert temperature_bounds is not None
    assert "1.0" in temperature_bounds.group(1) and "41.0" in temperature_bounds.group(1)
    assert "Lip" in temperature_bounds.group(1)  # the citation's author

    inoculum_bounds = re.search(r'id="inoculum_percent-bounds"[^>]*>(.*?)</p>', body, re.DOTALL)
    assert inoculum_bounds is not None
    assert "5.0" in inoculum_bounds.group(1) and "50.0" in inoculum_bounds.group(1)
    assert "Ahmad" in inoculum_bounds.group(1)


def test_a_variable_with_no_cited_bound_is_shown_as_an_explicit_gap(client: TestClient) -> None:
    body = client.get("/engine1/").text

    sugar_bounds = re.search(r'id="initial_sugar_g_per_100g-bounds"[^>]*>(.*?)</p>', body, re.DOTALL)
    assert sugar_bounds is not None
    assert "GAP" in sugar_bounds.group(1)


def test_the_form_is_prefilled_with_the_cited_bounds(client: TestClient) -> None:
    body = client.get("/engine1/").text

    assert re.search(r'id="temperature_c-low"[^>]*value="1\.0"', body)
    assert re.search(r'id="temperature_c-high"[^>]*value="41\.0"', body)
    assert re.search(r'id="inoculum_percent-low"[^>]*value="5\.0"', body)
    assert re.search(r'id="inoculum_percent-high"[^>]*value="50\.0"', body)


def test_the_form_clamps_verified_variables_to_their_cited_bounds(client: TestClient) -> None:
    body = client.get("/engine1/").text

    assert re.search(r'id="temperature_c-low"[^>]*min="1\.0"[^>]*max="41\.0"', body)
    assert re.search(r'id="inoculum_percent-low"[^>]*min="5\.0"[^>]*max="50\.0"', body)


# A successful sweep


def test_a_successful_sweep_renders_the_ranking_in_the_shared_table(client: TestClient) -> None:
    response = client.post("/engine1/", data=VALID_FORM_SUBMISSION)

    assert response.status_code == 200
    assert 'id="condition-ranking"' in response.text
    assert "<tbody>" in response.text and "<td>" in response.text


def test_titer_yield_and_productivity_appear_as_three_separate_columns(
    client: TestClient,
) -> None:
    body = client.post("/engine1/", data=VALID_FORM_SUBMISSION).text

    table = re.search(r'id="condition-ranking".*?</table>', body, re.DOTALL)
    assert table is not None
    header = re.search(r"<thead>.*?</thead>", table.group(0), re.DOTALL).group(0)
    assert "Titer" in header
    assert "Yield" in header
    assert "Productivity" in header


def test_the_result_carries_the_predicted_evidence_label(client: TestClient) -> None:
    body = client.post("/engine1/", data=VALID_FORM_SUBMISSION).text

    label = re.search(r'id="engine1-evidence-label"[^>]*>([^<]*)<', body)
    assert label is not None
    assert "predicted" in label.group(1).lower()


def test_the_ranking_is_framed_as_relative_ordering_not_absolute_prediction(
    client: TestClient,
) -> None:
    body = client.post("/engine1/", data=VALID_FORM_SUBMISSION).text

    framing = re.search(r'id="ranking-framing"[^>]*>(.*?)</p>', body, re.DOTALL)
    assert framing is not None
    assert "relative" in framing.group(1).lower()
    assert "not" in framing.group(1).lower()


# A stalled condition


def test_a_stalled_condition_is_labelled_stalled_in_words_with_its_residual_sugar(
    client: TestClient,
) -> None:
    body = client.post("/engine1/", data=STALLED_FORM_SUBMISSION).text

    assert "Stalled" in body
    table = re.search(r'id="condition-ranking".*?</table>', body, re.DOTALL).group(0)
    header = re.search(r"<thead>.*?</thead>", table, re.DOTALL).group(0)
    assert "Residual sugar" in header


# The empty state


def test_the_table_renders_an_in_words_empty_state_before_any_sweep(client: TestClient) -> None:
    body = client.get("/engine1/").text

    empty_state = re.search(r'id="condition-ranking-empty-state"[^>]*>(.*?)</td>', body, re.DOTALL)
    assert empty_state is not None
    assert len(empty_state.group(1).split()) >= 4


# Status is always a label and a colour, never a colour alone


def test_a_status_is_always_rendered_as_a_text_label(client: TestClient) -> None:
    body = client.post("/engine1/", data=STALLED_FORM_SUBMISSION).text

    # The word "Stalled" is legible as ordinary table-cell text on its
    # own - a reader who cannot distinguish gold from ochre still reads
    # the status, because the label carries the meaning, not the colour.
    table = re.search(r'id="condition-ranking".*?</table>', body, re.DOTALL)
    assert table is not None
    assert "Stalled" in table.group(0)
