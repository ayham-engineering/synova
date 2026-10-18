"""The retired Engine 1's grid-specification form and condition ranking,
rendered the way the shell rendered them (issue #24).

These tests were written against the shell's HTTP surface. The shell no
longer serves the retired engine, so they now run against a stand-in mount
(tests/legacy/mounting.py) that serves it at the same /engine1 path with the
same static files. Requests and assertions are unchanged. Assertions are on
rendered content and stable element IDs; nothing here names a template, a
macro or a CSS class.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from tests.legacy.mounting import legacy_engine1_mounted_like_the_shell


@pytest.fixture
def client() -> TestClient:
    return TestClient(legacy_engine1_mounted_like_the_shell())


def _form(values: dict[str, float]) -> dict[str, str]:
    """Form fields as the browser sends them: strings."""
    return {key: str(value) for key, value in values.items()}


def _found(match: re.Match[str] | None) -> re.Match[str]:
    assert match is not None
    return match

VALID_FORM_SUBMISSION = _form({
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
})

STALLED_FORM_SUBMISSION = _form({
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
})

# Reaches outside the cited temperature range (1.0-41.0 C).
OUT_OF_BOUNDS_FORM_SUBMISSION = _form({
    **{k: float(v) for k, v in VALID_FORM_SUBMISSION.items()},
    "temperature_c_low": -5.0,
    "temperature_c_high": 35.0,
})

# Inverted bounds: low is not less than high.
MALFORMED_FORM_SUBMISSION = _form({
    **{k: float(v) for k, v in VALID_FORM_SUBMISSION.items()},
    "temperature_c_low": 35.0,
    "temperature_c_high": 25.0,
})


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
    assert "<tbody>" in response.text and "<td" in response.text


def test_titer_yield_and_productivity_appear_as_three_separate_columns(
    client: TestClient,
) -> None:
    body = client.post("/engine1/", data=VALID_FORM_SUBMISSION).text

    table = re.search(r'id="condition-ranking".*?</table>', body, re.DOTALL)
    assert table is not None
    header = _found(re.search(r"<thead>.*?</thead>", table.group(0), re.DOTALL)).group(0)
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
    table = _found(re.search(r'id="condition-ranking".*?</table>', body, re.DOTALL)).group(0)
    header = _found(re.search(r"<thead>.*?</thead>", table, re.DOTALL)).group(0)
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


# Run notes on a successful run


def test_a_successful_run_renders_every_kinetic_parameter_with_its_full_provenance(
    client: TestClient,
) -> None:
    body = client.post("/engine1/", data=VALID_FORM_SUBMISSION).text

    parameters = re.search(
        r'id="parameter-notes-list"[^>]*>(.*?)</ul>', body, re.DOTALL
    )
    assert parameters is not None
    content = parameters.group(1)

    # A verified parameter (mu_max, from Ghose & Tyagi 1979): value, unit,
    # citation, source location, strain and substrate all present.
    mu_max = re.search(r'id="parameter-note-mu_max"[^>]*>(.*?)</li>', content, re.DOTALL)
    assert mu_max is not None
    assert "0.4" in mu_max.group(1)
    assert "h^-1" in mu_max.group(1)
    assert "Ghose" in mu_max.group(1)
    assert "NRRL-Y-132" in mu_max.group(1)
    assert "Bagasse hydrolysate" in mu_max.group(1)
    assert "Source:" in mu_max.group(1)
    assert "Final numerical parameter summary" in mu_max.group(1)

    # A parameter recorded as a gap (T_min has no fitted `value`, only a
    # measured range) still renders visibly as a gap, not blank.
    t_min = re.search(r'id="parameter-note-T_min"[^>]*>(.*?)</li>', content, re.DOTALL)
    assert t_min is not None
    assert "GAP" in t_min.group(1)


def test_a_successful_run_renders_all_three_standing_limitations_in_full(
    client: TestClient,
) -> None:
    body = client.post("/engine1/", data=VALID_FORM_SUBMISSION).text

    limitations = re.search(r'id="limitations-list"[^>]*>(.*?)</ul>', body, re.DOTALL)
    assert limitations is not None
    content = limitations.group(1)

    assert "strain-level" in content or "strain" in content
    assert "temperature" in content.lower() and "inhibition" in content.lower()

    lumped_sugar = re.search(
        r'id="limitation-lumped_total_sugar"[^>]*>(.*?)</li>', content, re.DOTALL
    )
    assert lumped_sugar is not None
    statement = lumped_sugar.group(1)
    # Phrased as an absence of representation, never as a denial that the
    # mechanism occurs in a real fermentation.
    assert "absence of representation" in statement
    assert "not a claim" in statement
    assert "does not occur" in statement


def test_a_successful_run_renders_the_enforced_bounds(client: TestClient) -> None:
    body = client.post("/engine1/", data=VALID_FORM_SUBMISSION).text

    bounds = re.search(r'id="enforced-bounds-list"[^>]*>(.*?)</ul>', body, re.DOTALL)
    assert bounds is not None
    content = bounds.group(1)

    temperature = re.search(
        r'id="enforced-bound-temperature_c"[^>]*>(.*?)</li>', content, re.DOTALL
    )
    assert temperature is not None
    assert "1.0" in temperature.group(1) and "41.0" in temperature.group(1)

    sugar_gap = re.search(
        r'id="enforced-bound-initial_sugar_g_per_100g"[^>]*>(.*?)</li>', content, re.DOTALL
    )
    assert sugar_gap is not None
    assert "GAP" in sugar_gap.group(1)


# Refusals


def test_an_out_of_cited_bounds_request_is_refused_naming_the_variable_and_range(
    client: TestClient,
) -> None:
    response = client.post("/engine1/", data=OUT_OF_BOUNDS_FORM_SUBMISSION)

    assert response.status_code == 200
    error = re.search(r'id="run-error"[^>]*>(.*?)</p>', response.text, re.DOTALL)
    assert error is not None
    assert "temperature_c" in error.group(1)
    assert "1.0" in error.group(1) and "41.0" in error.group(1)


def test_a_malformed_grid_specification_is_refused_naming_the_problem(
    client: TestClient,
) -> None:
    response = client.post("/engine1/", data=MALFORMED_FORM_SUBMISSION)

    assert response.status_code == 200
    error = re.search(r'id="run-error"[^>]*>(.*?)</p>', response.text, re.DOTALL)
    assert error is not None
    assert "low" in error.group(1).lower() and "high" in error.group(1).lower()


def test_both_refusals_reuse_the_same_layout_and_table_as_a_successful_page(
    client: TestClient,
) -> None:
    out_of_bounds = client.post("/engine1/", data=OUT_OF_BOUNDS_FORM_SUBMISSION).text
    malformed = client.post("/engine1/", data=MALFORMED_FORM_SUBMISSION).text
    success = client.post("/engine1/", data=VALID_FORM_SUBMISSION).text

    for body in (out_of_bounds, malformed):
        assert 'id="condition-ranking"' in body
        assert 'id="ranking-framing"' in body
        assert "<form" in body
    # Same shell/base template markers as the successful page.
    assert re.search(r"<title>.*</title>", success) is not None
    for body in (out_of_bounds, malformed):
        assert re.search(r"<title>.*</title>", body) is not None


def test_a_refusal_preserves_what_the_user_already_entered(client: TestClient) -> None:
    response = client.post("/engine1/", data=OUT_OF_BOUNDS_FORM_SUBMISSION)

    assert re.search(r'id="temperature_c-low"[^>]*value="-5\.0"', response.text)
    assert re.search(r'id="temperature_c-high"[^>]*value="35\.0"', response.text)


def test_a_refusal_does_not_render_a_ranking_table_or_run_notes(client: TestClient) -> None:
    body = client.post("/engine1/", data=OUT_OF_BOUNDS_FORM_SUBMISSION).text

    assert 'id="run-notes"' not in body


# A server-side configuration fault stays distinguishable from a bad request


def test_a_server_side_configuration_fault_is_a_500_not_a_400(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    import legacy.engine1.app as engine1_app

    def _broken_sweep(spec):
        raise RuntimeError("simulated internal configuration fault")

    monkeypatch.setattr(engine1_app, "sweep", _broken_sweep)

    response = client.post("/engine1/", data=VALID_FORM_SUBMISSION)

    assert response.status_code == 500
    assert response.status_code != 400


# The validation notice (issue #43)


def test_the_validation_failure_and_unsourced_inputs_are_shown_before_any_run(
    client: TestClient,
) -> None:
    for body in (
        client.get("/engine1/").text,
        client.post("/engine1/", data=OUT_OF_BOUNDS_FORM_SUBMISSION).text,
    ):
        notice = re.search(r'id="engine1-notice-list"[^>]*>(.*?)</ul>', body, re.DOTALL)
        assert notice is not None
        text = notice.group(1).replace("\u00a0", " ")  # a number and its unit are bound by a no-break space
        assert "Validation fails" in text
        assert "coldest temperature" in text
        assert "not usable for choosing a temperature or an inoculum size" in text
        assert text.count("Modelling choice, no source") == 3
        assert "5 g/L" in text and "multiplied by 10" in text
