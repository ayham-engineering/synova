"""Engine 1's page, through the shell's HTTP surface.

The batch kinetics model ported from synova-v7, the team's browser prototype.
These tests post real conditions and assert on the page: that a run is labelled
predicted, that each number carries its unit and provenance tag, that the two
standing statements are made, that an input the model cannot run is refused
with a reason beside its field and never clipped, and that everything the
page says about the retired engine is the recorded measurement.

Inputs here are conditions a user types, not data. The parameter values come
from the cited config the page itself uses.
"""

from __future__ import annotations

import json
import pathlib
import re

import pytest

from fastapi.testclient import TestClient
from httpx import Response

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
PRODUCT_SOURCE = ("engine1", "engine2", "shell", "strain_comparison", "strains")
PRODUCT_MODULES = ("mountpoint.py", "typography.py", "process_context.py")


PREDICT = {
    "temperature_c": "30",
    "initial_sugar_g_per_l": "100",
    "inoculum_g_per_l": "0.1",
    "duration_hours": "72",
    "ethanol_yield_g_per_g": "",
}


def _text(html: str) -> str:
    """The page's visible words with entities and tags flattened."""
    plain = re.sub(r"<[^>]+>", " ", html)
    for entity, char in (("&nbsp;", " "), ("&rsquo;", "’"), ("&mdash;", "—"), ("&middot;", "·"), ("&amp;", "&")):
        plain = plain.replace(entity, char)
    return re.sub(r"\s+", " ", plain)





def test_the_figures_on_the_page_are_the_recorded_measurement_of_the_retired_engine(
    client: TestClient,
) -> None:
    recorded = json.loads((REPO_ROOT / "engine1" / "retirement_findings.json").read_text(encoding="utf-8"))
    finished = [run for run in recorded["runs"] if run["finished"]]
    low = min(100 * run["sugar_mass_accounted_for"] for run in finished)
    high = max(100 * run["sugar_mass_accounted_for"] for run in finished)
    yield_low = min(run["ethanol_yield_g_per_g"] for run in finished)
    yield_high = max(run["ethanol_yield_g_per_g"] for run in finished)
    text = _text(client.get("/engine1/").text)

    assert f"between {low:.0f}% and {high:.0f}% of the sugar’s mass" in text
    assert f"between {100 - high:.0f}% and {100 - low:.0f}% of the sugar’s mass not accounted for at those conditions" in text
    assert "between 40% and 55% of the sugar’s mass not accounted for at those conditions" in text, "the recorded figure, 40 to 55%"
    assert "almost all of the sugar" not in text
    assert f"between {yield_low:.2f} and {yield_high:.2f} g of ethanol per g of sugar" in text
    assert f"the yield it cites from its source (Ghose and Tyagi 1979) is {recorded['cited_ethanol_yield_g_per_g']:.2f} g/g" in text


def test_each_figure_says_where_it_came_from(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "model output of the retired engine, computed by the team" in text
    assert "conditions the team chose for the check and did not take from a paper" in text
    assert "Pagliardini et al. 2010" in text and "Ghose and Tyagi 1979" in text
    assert "They are not measurements of a real fermentation" in text


def test_the_warning_about_earlier_results_says_what_to_do_instead(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "do not use it to choose a temperature, a sugar level or an amount of yeast" in text




def test_the_page_does_not_present_one_study_as_proof(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "the only published study of fermenting date-palm waste that the project found" in text.lower()
    assert "not proof that 30 °C is best for every yeast and feedstock" in text



def test_the_page_points_to_the_engines_that_are_unaffected_when_inside_the_shell(
    client: TestClient,
) -> None:
    page = client.get("/engine1/").text

    assert 'href="/engine2/"' in page and 'href="/strain-comparison/"' in page



def test_no_product_code_imports_the_retired_engine() -> None:
    sources = [path for package in PRODUCT_SOURCE for path in (REPO_ROOT / package).rglob("*.py")]
    sources += [REPO_ROOT / name for name in PRODUCT_MODULES]

    for source_file in sources:
        source = source_file.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+legacy\b", source, re.MULTILINE), (
            f"{source_file.relative_to(REPO_ROOT)} imports the retired engine"
        )


def test_the_shell_does_not_mount_the_retired_engine() -> None:
    from shell.app import app

    mounted = {getattr(route, "path", "") for route in app.routes}
    assert "/engine1" in mounted
    assert not any(path.startswith("/legacy") for path in mounted)


# ---------------------------------------------------------------- the form


def test_the_opening_says_what_engine_1_predicts_and_that_it_failed_validation(client: TestClient) -> None:
    page = client.get("/engine1/")
    text = _text(page.text)

    assert page.status_code == 200
    assert "predicts how yeast in one batch" in text
    assert "failed its pre-registered validation, its one comparison with a real fermentation, so every line it draws is a prediction" in text
    assert 'id="batch-form"' in page.text and "result-summary" not in page.text


def test_the_evidence_label_names_engine_1_as_predicted_and_explains_itself(client: TestClient) -> None:
    page = client.get("/engine1/").text
    label = re.search(r'id="engine1-evidence-label"[^>]*>([^<]*)<', page)

    assert label is not None and "predicted" in label.group(1).lower()
    assert "A model worked this out; nobody measured it" in page


def test_the_two_standing_statements_are_on_the_page_before_any_run(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "The ethanol yield is an input" in text
    assert "is a number taken from a paper, measured in an aerated fed-batch (see the table of values below). The model does not work it out" in text
    assert "Temperature changes speed, not the amount" in text
    assert "never how much ethanol a finished batch makes" in text


# --------------------------------------------------------------- a result


def test_a_run_is_labelled_predicted_and_summarised_in_plain_words(client: TestClient) -> None:
    response = client.post("/engine1/", data=PREDICT)
    text = _text(response.text)

    assert response.status_code == 200
    assert 'id="result-summary"' in response.text
    assert "With 100.0 g/L of sugar and 0.10 g/L of yeast at the start, at 30.0 °C for 72.0 h" in text
    assert "the model predicts that the sugar is used up after" in text
    assert "What this means" in text and "What it cannot tell you" in text


def test_every_number_in_the_outputs_table_has_a_unit_and_a_provenance_tag(client: TestClient) -> None:
    page = client.post("/engine1/", data=PREDICT).text
    table = page.split('id="run-outputs"')[1].split("</table>")[0]
    rows = re.findall(r"<tr>(.*?)</tr>", table, re.S)[1:]

    assert len(rows) >= 8
    for row in rows:
        cells = re.findall(r'<td data-column-key="(\w+)">(.*?)</td>', row, re.S)
        by_key = {key: _text(cell).strip() for key, cell in cells}
        assert by_key["value"] and by_key["unit"], row
        assert re.search(r"From a paper|Your setting|From your data|Modelling choice", by_key["tags"]), row


def test_the_depletion_threshold_is_stated_as_a_definition_from_the_prototype(client: TestClient) -> None:
    text = _text(client.post("/engine1/", data=PREDICT).text)

    assert "Sugar at or below 1 g/L counts as used up" in text
    assert "a definition taken from the prototype and not a measurement" in text


def test_the_ethanol_made_per_gram_of_sugar_equals_the_cited_yield(client: TestClient) -> None:
    """The yield is an input: the model ties ethanol to sugar use, so the
    yield it reports back is the cited 0.43 g/g, not a finding."""
    text = _text(client.post("/engine1/", data=PREDICT).text)

    assert re.search(r"Ethanol made per gram of sugar used 0\.430 g/g", text)


def test_temperature_changes_how_long_a_batch_takes_and_not_the_ethanol_it_makes(client: TestClient) -> None:
    """A property of the model's structure (temperature scales only the growth
    rate), stated on the page. Both batches run long enough to finish."""

    def read(temperature: str) -> tuple[float, float]:
        page = client.post("/engine1/", data={**PREDICT, "temperature_c": temperature, "duration_hours": "400"}).text
        text = _text(page)
        final = float(re.search(r"Ethanol at the end of the run ([\d.]+) g/L", text).group(1))  # type: ignore[union-attr]
        hours = float(re.search(r"Time until the sugar is used up \(at or below 1 g/L\) ([\d.]+) h", text).group(1))  # type: ignore[union-attr]
        return final, hours

    ethanol_30, time_30 = read("30")
    ethanol_38, time_38 = read("38")

    assert time_38 > time_30
    assert abs(ethanol_38 - ethanol_30) < 0.2


def test_a_temperature_with_no_growth_is_a_result_and_not_an_error(client: TestClient) -> None:
    response = client.post("/engine1/", data={**PREDICT, "temperature_c": "45"})
    text = _text(response.text)

    assert response.status_code == 200
    assert "the model predicts no growth" in text
    assert "outside the 3.1 to 41.2 °C range" in text


def test_the_table_of_values_names_every_parameter_with_its_unit_source_and_tag(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    for words in ("Ethanol made per gram of sugar (Yps)", "Maximum growth rate (µmax)", "Yeast death rate (kd)"):
        assert words in text
    assert "Pagliardini J et al. (2010) Microb Cell Fact 9:36" in text
    assert "Modelling choice" in text and "From a paper" in text
    assert "fed air all the time" in text


def _values_rows(page: str) -> dict[str, str]:
    """The text of each row of the table of values, keyed by its parameter's name in words."""
    table = page.split('id="values-used-table"')[1].split("</table>")[0]
    rows = {}
    for row in re.findall(r"<tr>(.*?)</tr>", table, re.S)[1:]:
        text = _text(row).strip()
        rows[text.split(" Aerated fed-batch")[0].split(" Check the conditions")[0].split(" Technical note")[0].strip()[:60]] = text
    return rows


def test_every_row_of_the_table_of_values_shows_where_in_the_source_the_conditions_and_the_checking(
    client: TestClient,
) -> None:
    page = client.get("/engine1/").text
    table = page.split('id="values-used-table"')[1].split("</table>")[0]
    rows = re.findall(r"<tr>(.*?)</tr>", table, re.S)[1:]

    assert len(rows) == 15
    for row in rows:
        text = _text(row)
        assert "Where in it:" in text and "Published spread:" in text, text[:80]
        for label in ("Yeast", "Air", "How it was grown", "Medium", "Acidity (pH)", "Temperature"):
            assert label in text, (label, text[:80])
        assert re.search(r"Full text read|Abstract only|Source not reached|No source", text), text[:80]


def test_the_aerated_fed_batch_warning_sits_in_the_row_of_each_pagliardini_value(client: TestClient) -> None:
    page = client.get("/engine1/").text
    table = page.split('id="values-used-table"')[1].split("</table>")[0]
    rows = re.findall(r"<tr>(.*?)</tr>", table, re.S)[1:]
    pagliardini = [r for r in rows if "Pagliardini J et al. (2010)" in _text(r)]

    assert len(pagliardini) == 5
    for row in pagliardini:
        text = _text(row)
        assert "Aerated fed-batch" in text
        assert "aerated fed-batch: the tank was fed air all the time and sugar was added in portions" in text
        assert "one closed batch with no air" in text
        assert 'class="param-warning"' in row and "<details" not in row.split('class="param-warning"')[1].split("</span>")[0]


def test_the_sentence_above_the_table_counts_what_the_table_shows(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "Of the 15 values below, 5 were measured in a fed-batch" in text
    assert "9 were read in the full text of the paper, 5 in its abstract only, 0 cite a paper that could not be reached, and 1 has no source" in text
    assert "about 6 mmol of oxygen per gram of yeast made while it grew" in text
    assert "So growth, yeast yield and ethanol yield may differ without air" in text
    assert "Not yet verified by the team: the sources were read with AI assistance, and no team member has yet re-checked them against the papers" in text


def test_a_typed_yield_replaces_the_papers_row_and_drops_the_warning_that_belonged_to_the_paper(
    client: TestClient,
) -> None:
    page = client.post("/engine1/", data={**PREDICT, "ethanol_yield_g_per_g": "0.40"}).text
    table = page.split('id="values-used-table"')[1].split("</table>")[0]
    row = next(r for r in re.findall(r"<tr>(.*?)</tr>", table, re.S)[1:] if "Ethanol made per gram of sugar" in r)
    text = _text(row)

    assert "You typed this value." in text
    assert "You typed this value, so it has no source record." in text
    assert "fed-batch" not in text


def test_a_condition_the_source_does_not_give_is_shown_as_not_stated_and_not_filled_in(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "CEN.PK113-7D" in text and "CEN.PK113–7D" not in text
    assert "2026-10-19" in text and "2026–10–19" not in text
    assert text.count("Not stated in the abstract") >= 6
    assert "A condition shown as “not stated”" in text.replace("&ldquo;", "“").replace("&rdquo;", "”")


def test_the_page_no_longer_says_the_cardinal_temperatures_came_from_chemostats(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "aerobic microtiter-plate" in text.replace("Aerobic", "aerobic") or "microtiter" in text
    assert "Measured on growth in chemostats" not in text


# ---------------------------------------------------------------- refusals


def test_a_yield_above_the_gay_lussac_limit_is_refused_with_the_reason_beside_its_field(client: TestClient) -> None:
    response = client.post("/engine1/", data={**PREDICT, "ethanol_yield_g_per_g": "0.55"})
    page = response.text
    text = _text(page)

    assert response.status_code == 400
    assert "result-summary" not in page
    assert "An ethanol yield of 0.5500 g per g of sugar is more than chemistry allows" in text
    assert "Your batch was not run, and no value was changed to make it fit" in text
    beside = page.split('id="ethanol_yield_g_per_g-field"')[1].split("</fieldset>")[0]
    assert 'id="run-error"' in beside and 'aria-invalid="true"' in beside
    assert 'value="0.55"' in beside, "the refused value is shown back as typed"


def test_a_set_of_yields_that_adds_up_to_more_than_the_sugar_is_refused(client: TestClient) -> None:
    response = client.post("/engine1/", data={**PREDICT, "ethanol_yield_g_per_g": "0.47"})
    text = _text(response.text)

    assert response.status_code == 400
    assert "would add up to 1.0250 g for every 1 g of sugar, which is more than the sugar supplies" in text
    assert "more than chemistry allows" not in text, "0.47 is under the Gay-Lussac limit; only the mass balance is broken"


def test_a_yield_just_under_both_limits_is_run_not_clipped(client: TestClient) -> None:
    response = client.post("/engine1/", data={**PREDICT, "ethanol_yield_g_per_g": "0.45"})
    text = _text(response.text)

    assert response.status_code == 200
    assert re.search(r"Ethanol made per gram of sugar used 0\.450 g/g", text)
    assert "Your setting" in text


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("temperature_c", "warm", "The temperature must be a number, in degrees Celsius"),
        ("initial_sugar_g_per_l", "0", "The initial sugar must be a number greater than zero"),
        ("initial_sugar_g_per_l", "-5", "The initial sugar must be a number greater than zero"),
        ("inoculum_g_per_l", "", "The yeast at the start must be a number"),
        ("duration_hours", "0", "The run length must be a number greater than zero"),
        ("duration_hours", "5000", "The run length is limited to 1000 h"),
    ],
)
def test_an_input_the_model_cannot_run_is_refused_with_a_reason_beside_its_field(
    client: TestClient, field: str, value: str, reason: str
) -> None:
    response = client.post("/engine1/", data={**PREDICT, field: value})
    page = response.text
    beside = page.split(f'id="{field}-field"')[1].split("</fieldset>")[0]

    assert response.status_code == 400
    assert reason in _text(beside)
    assert "result-summary" not in page


def test_measured_against_predicted_is_explained_on_the_landing_page_and_not_repeated_here(client: TestClient) -> None:
    """The distinction is explained once, on the landing page; this page shows
    only its evidence tag, whose own explanation opens beside it."""
    engine1 = _text(client.get("/engine1/").text)
    landing = _text(client.get("/").text)

    assert "Measured and predicted evidence" in landing and "computed by a model" in landing
    assert "Measured evidence, which Engine 2 reports" not in engine1
    assert "A model worked this out; nobody measured it" in client.get("/engine1/").text


def test_a_row_that_carries_both_a_source_and_the_modelling_choice_tag_is_explained(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "Ki,S, nx and np carry both a source and the tag “Modelling choice”" in text.replace("&ldquo;", "“").replace("&rdquo;", "”")
    assert "kd has no source at all" in text
    assert "read it before using the number" in text


def test_the_five_fed_batch_rows_carry_their_own_label_and_the_other_warned_rows_carry_another(client: TestClient) -> None:
    page = client.get("/engine1/").text
    table = page.split('id="values-used-table"')[1].split("</table>")[0]
    rows = re.findall(r"<tr>(.*?)</tr>", table, re.S)[1:]
    warned = [r for r in rows if 'class="param-warning"' in r]

    assert len(warned) == 14
    assert sum("Aerated fed-batch" in _text(r).split("Technical note")[0] for r in warned) == 5
    assert sum("Check the conditions" in _text(r).split("Technical note")[0] for r in warned) == 9
    assert len(rows) - len(warned) == 1, "only kd, which has no source and no conditions, carries no warning"


def test_the_yield_box_says_the_cited_yield_was_measured_in_an_aerated_fed_batch(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "a number taken from a paper, measured in an aerated fed-batch" in text


def test_the_table_is_compact_the_record_sits_in_a_closed_detail_and_no_warning_ever_does(client: TestClient) -> None:
    page = client.get("/engine1/").text
    table = page.split('id="values-used-table"')[1].split("</table>")[0]
    rows = re.findall(r"<tr>(.*?)</tr>", table, re.S)[1:]

    assert re.findall(r'<th data-column-key="(\w+)"', table) == ["quantity", "value", "unit", "tag"]
    assert len(rows) == 15
    for row in rows:
        assert "<details class=\"param-detail\">" in row and "open" not in re.search(r"<details[^>]*>", row).group(0)  # type: ignore[union-attr]
        detail = row.split("<details")[1].split("</details>")[0]
        outside = row.replace(detail, "")
        for needle in ("Where in it:", "Reading level:", "Acidity (pH)", "Published spread:"):
            assert needle in detail and needle not in outside, needle
        assert "Technical note" not in outside
        if 'class="param-warning"' in row:
            assert 'class="param-warning"' not in detail and ("Aerated fed-batch" in outside or "Check the conditions" in outside)
        assert "param-source" in outside, "the short citation stays beside the number"
    assert 'class="param-warning"' in table and table.count('class="param-warning"') == 14


# ------------------------------------------------- modelling choices and their sensitivity (ticket 07)


def _table_rows(page: str, table_id: str) -> list[str]:
    table = page.split(f'id="{table_id}"')[1].split("</table>")[0]
    return re.findall(r"<tr>(.*?)</tr>", table, re.S)[1:]


def test_the_four_modelling_choices_are_listed_before_any_run_with_unit_tag_and_search_finding(client: TestClient) -> None:
    page = client.get("/engine1/").text
    rows = _table_rows(page, "choices-table")

    assert len(rows) == 4
    for row, symbol, unit in zip(rows, ("Ki,S", "nx", "np", "kd"), ("g/L", "no unit", "no unit", "1/h"), strict=True):
        text = _text(row)
        assert f"({symbol})" in text and unit in text
        assert "Modelling choice" in text
        assert "No paper" in text or "none whose text we could read" in text or "Neither full text could be reached" in text
        assert "(np)" not in text or "upkeep" in text
    text = _text(page)
    assert "listed as an open failure of the project’s rule that no number shown as evidence may lack a source, in its requirements document" in text
    assert "docs/research/engine1-modelling-choices-source-search.md" in text
    assert "no team member has yet re-read them" in text and "with eleven searches in two literature databases (PubMed and Consensus) and two attempts to read full texts" in text
    assert "sensitivity-section" not in page, "no table of effects before a run"


def test_a_run_shows_each_choice_moved_twenty_percent_down_and_up_on_the_same_conditions(client: TestClient) -> None:
    from engine1.sensitivity import analyse
    from engine1.simulate import Conditions
    from engine1.view import _environment
    from engine1.parameters import params_from_config

    page = client.post("/engine1/", data=PREDICT).text
    rows = _table_rows(page, "sensitivity-table")
    env, kinetics, _ = _environment()
    expected = analyse(Conditions(30.0, 100.0, 0.1, 72.0), params_from_config(kinetics), env)
    ki = next(r for r in expected.rows if r.key == "Ki_S")

    assert len(rows) == 3 * 3 + 1, "three outputs for each of Ki,S, nx and np, and one row for kd"
    first = _text(rows[0])
    assert "Ki,S" in first and "150 g/L, moved to 120 and 180" in first
    assert "Time until the sugar is used up" in first
    assert ki.low is not None and ki.high is not None and ki.low.depletion_time_h is not None and ki.high.depletion_time_h is not None
    assert re.search(rf"{expected.baseline.depletion_time_h:.1f} {ki.low.depletion_time_h:.1f} {ki.high.depletion_time_h:.1f} h", first)
    text = _text(page)
    assert "moved on its own to 80% and to 120% of the value this run used" in text
    assert "What this means" in text and "does not say how wrong a choice may be" in text
    assert "20% is a size picked for comparison and not a published spread" in text


def test_kd_reads_not_computed_with_its_reason_when_nothing_was_entered(client: TestClient) -> None:
    rows = _table_rows(client.post("/engine1/", data=PREDICT).text, "sensitivity-table")
    kd = _text(rows[-1])

    assert "Yeast death rate (kd)" in kd
    assert kd.count("not computed") == 2 and "nothing to compare" in kd
    assert "20% of zero is zero" in kd
    assert "Enter a death rate above zero in the form" in kd


def test_a_death_rate_the_user_enters_is_used_moved_and_labelled_as_their_setting(client: TestClient) -> None:
    page = client.post("/engine1/", data={**PREDICT, "death_rate_per_h": "0.01"}).text
    kd_rows = [r for r in _table_rows(page, "sensitivity-table") if "Yeast death rate (kd)" in _text(r) or "kd, continued" in _text(r)]
    text = _text(page)

    assert len(kd_rows) == 3
    assert "0.01 1/h, moved to 0.008 and 0.012" in _text(kd_rows[0])
    assert "Your setting" in _text(kd_rows[0])
    assert "not computed" not in _text(kd_rows[0])
    assert "This run uses the yeast death rate you typed, not zero." in text
    values = _table_rows(page, "values-used-table")
    kd_value = next(r for r in values if "Yeast death rate" in r)
    assert "You typed this value." in _text(kd_value)


def test_a_death_rate_of_zero_typed_by_the_user_is_still_not_computed(client: TestClient) -> None:
    rows = _table_rows(client.post("/engine1/", data={**PREDICT, "death_rate_per_h": "0"}).text, "sensitivity-table")

    assert "not computed" in _text(rows[-1])
    assert "You entered a death rate of 0, and 20% of zero is zero" in _text(client.post("/engine1/", data={**PREDICT, "death_rate_per_h": "0"}).text)


def test_a_negative_death_rate_is_refused_beside_its_field_and_never_adjusted(client: TestClient) -> None:
    response = client.post("/engine1/", data={**PREDICT, "death_rate_per_h": "-0.5"})
    text = _text(response.text)

    assert response.status_code == 400
    assert "Your batch was not run, and no value was changed to make it fit" in text
    assert "The yeast death rate must be zero or more, in 1/h" in text
    assert 'value="-0.5"' in response.text
    assert "sensitivity-section" not in response.text


def test_a_death_rate_that_is_not_a_number_is_refused_with_what_to_enter(client: TestClient) -> None:
    response = client.post("/engine1/", data={**PREDICT, "death_rate_per_h": "slow"})

    assert response.status_code == 400
    assert "The yeast death rate must be a number, in 1/h, per hour. Enter a number such as 0.01" in _text(response.text)


def test_a_run_where_the_sugar_is_not_used_up_says_so_instead_of_comparing_times(client: TestClient) -> None:
    page = client.post("/engine1/", data={**PREDICT, "duration_hours": "5"}).text
    text = _text(page)

    assert "the sugar is not used up in the time given, so the time until it is used up cannot be compared" in text
    assert "not reached" in _text(_table_rows(page, "sensitivity-table")[0])


# ------------------------------------------- uncertainty bands and comparison (ticket 08)

BANDS = {**PREDICT, "seed": "7", "draws": "20"}


def test_a_run_carries_its_bands_with_the_seed_the_draws_and_the_plain_statement(client: TestClient) -> None:
    page = client.post("/engine1/", data=BANDS).text
    text = _text(page)

    assert 'class="band-fill bf-ethanol"' in page and 'class="band-fill bf-biomass"' in page
    assert "from 20 of 20 seeded draws with the random seed 7" in text
    assert "the middle 90% of the predictions: the 5th to the 95th percentile" in text
    assert "These bands understate the real uncertainty." in text
    assert "Every value with no published spread is held at its single value in every draw" in text
    assert 'id="bands-understate"' in page, "the statement is always visible, not in a closed detail"


def test_the_same_seed_gives_the_same_page_numbers_and_another_seed_does_not(client: TestClient) -> None:
    def rows(data: dict[str, str]) -> list[str]:
        return [_text(r) for r in _table_rows(client.post("/engine1/", data=data).text, "band-table")]

    assert rows(BANDS) == rows(BANDS)
    assert rows(BANDS) != rows({**BANDS, "seed": "8"})


def test_every_held_fixed_value_is_listed_with_its_unit_and_tag_and_no_drawn_value_is(client: TestClient) -> None:
    page = client.post("/engine1/", data=BANDS).text
    held = " ".join(_text(r) for r in _table_rows(page, "held-fixed-table"))
    drawn = " ".join(_text(r) for r in _table_rows(page, "drawn-table"))

    for name in ("Ki,S", "(nx)", "(ms)", "(Pmax,p)", "(np)", "(Ygs)", "(kd)"):
        assert name in held
    for name in ("(µmax)", "(Ks)", "(Pmax,x)", "(Yxs)", "(Yps)", "(Tmin)", "(Topt)", "(Tmax)"):
        assert name in drawn and name not in held
    assert len(_table_rows(page, "held-fixed-table")) == 7 and len(_table_rows(page, "drawn-table")) == 8
    assert "a standard deviation of 0.02 1/h" in drawn and "Any value from 11.4 to 11.7 g/L" in drawn
    assert "g/L" in held and "provenance" not in held


def test_a_yield_the_user_typed_moves_from_the_drawn_list_to_the_held_fixed_list(client: TestClient) -> None:
    page = client.post("/engine1/", data={**BANDS, "ethanol_yield_g_per_g": "0.40"}).text
    held = " ".join(_text(r) for r in _table_rows(page, "held-fixed-table"))
    drawn = " ".join(_text(r) for r in _table_rows(page, "drawn-table"))

    assert "(Yps)" in held and "(Yps)" not in drawn
    assert "You typed this value, so the bands do not vary it." in held


COMPARE = {**BANDS, "b_initial_sugar_g_per_l": "150"}


def test_two_batches_are_compared_on_the_same_draws_with_the_difference_and_its_range(client: TestClient) -> None:
    from engine1.parameters import params_from_config
    from engine1.simulate import Conditions
    from engine1.uncertainty import compare, plan_from_config, summarise
    from engine1.view import _environment
    from engine1.parameters import load_environment_config

    page = client.post("/engine1/", data=COMPARE).text
    env, kinetics, _ = _environment()
    expected = compare(Conditions(30.0, 100.0, 0.1, 72.0), Conditions(30.0, 150.0, 0.1, 72.0), params_from_config(kinetics), env,
                       plan_from_config(kinetics, load_environment_config()), seed=7, n=20)
    low, median, high = summarise(expected.difference["final_ethanol_g_L"])
    rows = _table_rows(page, "comparison-table")
    ethanol = _text(rows[1])

    assert 'id="comparison-section"' in page and len(rows) == 3
    assert f"+{median:.1f}" in ethanol and f"+{low:.1f} to +{high:.1f}" in ethanol
    assert "Difference, B minus A" in _text(page) and "Range of the difference (5th to 95th percentile)" in _text(page)
    assert "Both were worked out on the same 20 draws" in _text(page)
    assert "20 of 20" in ethanol, "draws where B is higher"


def test_two_identical_batches_differ_by_zero_in_every_draw_on_the_page(client: TestClient) -> None:
    page = client.post("/engine1/", data={**BANDS, "b_temperature_c": "30"}).text
    text = _text(page)

    assert "so every difference is exactly zero" in text
    for row in _table_rows(page, "comparison-table"):
        assert "0.0 to 0.0" in _text(row)


def test_without_a_second_batch_there_is_no_comparison(client: TestClient) -> None:
    assert "comparison-section" not in client.post("/engine1/", data=BANDS).text


def test_a_second_batch_the_model_cannot_run_is_refused_beside_its_own_field(client: TestClient) -> None:
    response = client.post("/engine1/", data={**BANDS, "b_initial_sugar_g_per_l": "-5"})
    page = response.text

    assert response.status_code == 400
    assert 'id="b_initial_sugar_g_per_l"' in page and 'aria-invalid="true"' in page
    assert "The second batch cannot be run." in _text(page)


@pytest.mark.parametrize("field,value", [("draws", "5"), ("draws", "1000"), ("draws", "ten"), ("seed", "-1"), ("seed", "1.5")])
def test_a_seed_or_a_number_of_draws_outside_what_is_allowed_is_refused_not_adjusted(client: TestClient, field: str, value: str) -> None:
    response = client.post("/engine1/", data={**BANDS, field: value})

    assert response.status_code == 400
    assert f'id="{field}"' in response.text and 'aria-invalid="true"' in response.text
    assert "result-summary" not in response.text


def test_a_blank_seed_and_draws_use_the_defaults_and_say_so(client: TestClient) -> None:
    text = _text(client.post("/engine1/", data={**PREDICT, "draws": "20"}).text)

    assert "with the random seed 2026" in text


# ----------------------------------------------------------------- conditions optimizer (ticket 09)

SEARCH = {
    "opt_objective": "productivity",
    "opt_temperature_low": "20",
    "opt_temperature_high": "38",
    "opt_sugar_low": "50",
    "opt_sugar_high": "200",
    "opt_inoculum_low": "0.05",
    "opt_inoculum_high": "5",
    "opt_duration_hours": "72",
    "opt_max_residual": "5",
    "opt_seed": "",
    "opt_draws": "20",
}


@pytest.fixture(autouse=True)
def small_search_grid(monkeypatch: pytest.MonkeyPatch) -> None:
    """Three points per condition keep each search to a few seconds; the limit test uses the real numbers."""
    from engine1 import optimizer

    for var in optimizer.GRID_POINTS:
        monkeypatch.setitem(optimizer.GRID_POINTS, var, 3)


def _search(client: TestClient, **changes: str) -> Response:
    return client.post("/engine1/optimize", data={**SEARCH, **changes})


def test_the_search_form_is_on_the_page_and_says_what_one_request_is_limited_to(client: TestClient) -> None:
    from engine1 import optimizer

    text = _text(client.get("/engine1/").text)

    assert "Find better conditions" in text and "relative ranking" in text
    assert f"at most {optimizer.MAX_SIMULATIONS} times" in text
    assert f"longer than {optimizer.MAX_SECONDS:g} s in all is stopped, and the page says so instead of giving an answer" in text
    assert "no cost goal" in text


def test_a_search_names_the_best_conditions_as_a_ranking_with_units_and_bands_for_the_top_only(client: TestClient) -> None:
    response = _search(client)
    text = _text(response.text)

    assert response.status_code == 200
    assert "the model ranks first" in text and "not as the amount a real batch would give" in text
    assert 'id="optimizer-ranking"' in response.text and "Compared with the best (g/L/h)" in text
    assert "worked out for the top result only" in text
    assert "What this means" in text and "What it cannot tell you" in text


def test_the_same_search_gives_the_same_page_numbers(client: TestClient) -> None:
    def ranking(html: str) -> str:
        return _text(html.split('id="optimizer-ranking"')[1].split("</table>")[0])

    assert ranking(_search(client).text) == ranking(_search(client).text)


def test_a_flat_objective_is_refused_in_words_and_no_best_is_named(client: TestClient) -> None:
    response = _search(client, opt_objective="titre", opt_sugar_low="100", opt_sugar_high="100.1", opt_max_residual="1",
                       opt_temperature_low="30", opt_temperature_high="34", opt_inoculum_low="1", opt_inoculum_high="5")
    text = _text(response.text)

    assert response.status_code == 200
    assert "The model cannot tell these conditions apart on the ethanol at the end of the run" in text
    assert "so no best conditions are given" in text
    assert "the sugar a batch uses times the cited yield" in text
    assert "the model ranks first" not in text and 'id="optimizer-ranking"' not in response.text and 'id="optimizer-bands"' not in response.text


def test_a_goal_other_than_titre_that_is_flat_gives_no_titre_explanation(client: TestClient) -> None:
    text = _text(_search(client, opt_objective="productivity", opt_sugar_low="100", opt_sugar_high="100", opt_temperature_low="30",
                         opt_temperature_high="30", opt_inoculum_low="1", opt_inoculum_high="1.0001").text)
    assert "the sugar a batch uses times the cited yield" not in text


def test_a_best_on_the_edge_of_the_range_is_flagged_and_inoculum_says_nothing_makes_it_cost(client: TestClient) -> None:
    text = _text(_search(client, opt_objective="time_to_depletion").text)

    assert "On the edge of the range" in text
    assert "is the highest value that was searched, so a better one may lie outside the range" in text
    assert "Nothing in this model makes yeast at the start cost anything" in text


def test_a_best_inside_the_range_has_no_edge_flag(client: TestClient) -> None:
    text = _text(_search(client, opt_temperature_low="5", opt_temperature_high="45", opt_inoculum_low="0.1", opt_inoculum_high="0.1001").text)
    assert "temperature found" not in text


def test_a_run_that_leaves_more_sugar_than_the_limit_is_never_in_the_ranking(client: TestClient) -> None:
    from engine1 import view

    changes = {"opt_objective": "titre", "opt_sugar_low": "100", "opt_sugar_high": "300", "opt_max_residual": "1"}
    text = _text(_search(client, **changes).text)
    searched = view.run_optimizer({**view.DEFAULT_VALUES, **SEARCH, **changes})

    assert "the model ranks first" in text and "your limit of at most 1.0 g/L of sugar left over" in text
    assert searched.optimum.ranking and all(e.metrics.residual_sugar_g_L <= 1.0 for e in searched.optimum.ranking)
    unlimited = view.run_optimizer({**view.DEFAULT_VALUES, **SEARCH, **changes, "opt_max_residual": ""})
    assert unlimited.optimum.best is not None and unlimited.optimum.best.metrics.residual_sugar_g_L > 1.0, "the limit changed the answer"


def test_when_no_combination_is_within_the_limit_the_page_says_so_and_names_nothing(client: TestClient) -> None:
    text = _text(_search(client, opt_max_residual="0", opt_sugar_low="250", opt_sugar_high="300", opt_temperature_low="12", opt_temperature_high="14",
                         opt_inoculum_low="0.05", opt_inoculum_high="0.06", opt_duration_hours="5").text)
    assert "None of the" in text and "can be recommended" in text and "the model ranks first" not in text


@pytest.mark.parametrize(
    "field,value,words",
    [
        ("opt_objective", "cost", "Choose what to optimise"),
        ("opt_temperature_low", "warm", "must be a number"),
        ("opt_temperature_high", "20", "must be greater than the lowest"),
        ("opt_sugar_low", "0", "must be greater than zero"),
        ("opt_inoculum_low", "-1", "must be greater than zero"),
        ("opt_duration_hours", "0", "greater than zero and at most"),
        ("opt_max_residual", "-1", "zero or more"),
        ("opt_draws", "5", "between 20 and 200"),
    ],
)
def test_a_search_input_the_model_cannot_use_is_refused_beside_its_field_and_never_adjusted(client: TestClient, field: str, value: str, words: str) -> None:
    response = _search(client, **{field: value})
    text = _text(response.text)

    assert response.status_code == 400
    assert "Your search was not run, and no value was changed to make it fit" in text
    assert words in text
    assert f'id="{field}" name="{field}"' in response.text and 'aria-invalid="true"' in response.text


def test_a_search_that_takes_longer_than_the_time_limit_is_stopped_with_no_answer(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from engine1 import optimizer

    monkeypatch.setattr(optimizer, "MAX_SECONDS", 0.0)
    response = _search(client)

    assert response.status_code == 400
    assert "took longer than the 0 s allowed for the search and the bands together" in _text(response.text) and "the model ranks first" not in _text(response.text)


def test_the_value_the_ranking_gives_the_top_conditions_is_the_value_the_bands_table_gives_as_run(client: TestClient) -> None:
    from engine1 import view

    changes = {"opt_objective": "time_to_depletion"}
    searched = view.run_optimizer({**view.DEFAULT_VALUES, **SEARCH, **changes})
    shown = view.optimizer_view(searched)

    assert shown["ranking"][0]["value"] == shown["bands"][0]["as_run"], "one set of conditions, one time until the sugar is used up"


def test_the_residual_sugar_limit_starts_at_the_amount_the_page_counts_as_used_up(client: TestClient) -> None:
    from engine1 import view
    from engine1.simulate import DEPLETION_THRESHOLD_G_L

    html = client.get("/engine1/").text
    text = _text(html)

    assert view.DEFAULT_VALUES["opt_max_residual"] == f"{DEPLETION_THRESHOLD_G_L:g}" == "1"
    assert re.search(r'id="opt_max_residual" name="opt_max_residual" value="1"', html)
    assert "The box starts at 1 g/L, the same amount at or below which this page counts the sugar as used up" in text
    assert "never recommends a batch that leaves sugar unused" in text and "Raise it" in text


@pytest.mark.parametrize("objective", ["titre", "productivity", "time_to_depletion"])
def test_a_search_with_the_starting_values_never_recommends_a_batch_that_leaves_sugar_unused(objective: str) -> None:
    from engine1 import view
    from engine1.simulate import DEPLETION_THRESHOLD_G_L

    searched = view.run_optimizer({**view.DEFAULT_VALUES, "opt_objective": objective, "opt_draws": "20"})

    assert searched.optimum.best is not None and searched.optimum.ranking
    assert all(e.metrics.residual_sugar_g_L <= DEPLETION_THRESHOLD_G_L for e in searched.optimum.ranking)


def test_the_page_states_failed_validation_with_the_recorded_numbers_and_the_limits(client: TestClient) -> None:
    """The recorded engine-validation result (tests/engine1/test_engine_validation.py) is shown, and the status wording
    matches it: this test fails if the record ever says passed, so the wording is reviewed then."""
    record = json.loads((REPO_ROOT / "engine1" / "engine_validation.json").read_text(encoding="utf-8"))
    assert record["passed"] is False
    page = client.get("/engine1/")
    text = _text(page.text)
    assert 'id="engine-validation"' in page.text
    assert "Failed validation" in text
    assert f"{record['measured']['ethanol_made_g_per_l']:.1f}" in text
    assert f"{record['model']['ethanol_made_g_per_l']:.1f}" in text
    for words in ("What this means", "What it cannot tell you", "written down before the model was run", "CC BY 4.0"):
        assert words in text
    assert "not been compared with a real fermentation" not in text
