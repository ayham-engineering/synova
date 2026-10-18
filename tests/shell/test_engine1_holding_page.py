"""Engine 1's holding page, through the shell's HTTP surface.

The earlier engine was retired and its replacement is not finished, so
Engine 1 shows one page that makes no prediction. These tests check that the
page says so plainly, that no form or result of the retired engine can be
reached, and that every figure on the page is the retired engine's recorded
measurement.
"""

from __future__ import annotations

import json
import pathlib
import re

from fastapi.testclient import TestClient

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
PRODUCT_SOURCE = ("engine1", "engine2", "shell", "strain_comparison", "strains")
PRODUCT_MODULES = ("mountpoint.py", "typography.py", "process_context.py")


def _text(html: str) -> str:
    """The page's visible words with entities and tags flattened."""
    plain = re.sub(r"<[^>]+>", " ", html)
    for entity, char in (("&nbsp;", " "), ("&rsquo;", "’"), ("&mdash;", "—"), ("&middot;", "·"), ("&amp;", "&")):
        plain = plain.replace(entity, char)
    return re.sub(r"\s+", " ", plain)


def test_engine_1_says_in_its_opening_that_it_is_being_rebuilt_and_shows_no_prediction(
    client: TestClient,
) -> None:
    response = client.get("/engine1/")
    text = _text(response.text)

    assert response.status_code == 200
    assert "Engine 1 is being rebuilt" in text
    assert "no form to fill in and shows no prediction" in text
    assert "none shown while it is rebuilt" in text


def test_the_evidence_label_still_names_engine_1_as_predicted(client: TestClient) -> None:
    label = re.search(r'id="engine1-evidence-label"[^>]*>([^<]*)<', client.get("/engine1/").text)

    assert label is not None
    assert "predicted" in label.group(1).lower()


def test_nothing_of_the_retired_engine_can_be_reached(client: TestClient) -> None:
    page = client.get("/engine1/").text

    assert "<form" not in page
    for retired_element in ("condition-ranking", "time-course-figure", "titer-heatmap", "grid-form"):
        assert retired_element not in page
    assert client.post("/engine1/", data={"temperature_c_low": "25"}).status_code in (404, 405)
    assert client.get("/legacy/").status_code == 404
    assert client.get("/engine1/runs").status_code == 404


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
    assert "base those choices on measured evidence" in text


def test_the_terms_a_reader_needs_are_explained_where_they_first_appear(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "a single tank filled once and left to ferment" in text
    assert "kinetics means how fast things change" in text
    assert "Ethanol yield is the mass of ethanol made for each mass of sugar used" in text
    assert "each sugar molecule can make at most two ethanol molecules" in text
    assert "Glycerol is a by-product that yeast makes alongside ethanol" in text


def test_the_pages_definition_of_the_batch_kinetics_model_is_the_glossarys(client: TestClient) -> None:
    """The site and the project glossary must not disagree: the clause that
    defines the term on the page is the one in docs/CONTEXT.md."""
    clause = "describes how the amounts of yeast, sugar, ethanol and glycerol in one batch change hour by hour"
    glossary = _text((REPO_ROOT / "docs" / "CONTEXT.md").read_text(encoding="utf-8"))

    assert clause in glossary
    assert clause in _text(client.get("/engine1/").text)


def test_the_page_does_not_present_one_study_as_proof(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "the only published study of fermenting date-palm waste that the project found" in text.lower()
    assert "not proof that 30 °C is best for every yeast and feedstock" in text
    assert "meaning one whose paper supplied none of the model’s values" in text


def test_the_page_says_why_the_other_two_apps_cannot_stand_in_for_engine_1(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "neither predicts how a fermentation would run" in text
    assert "neither can replace Engine 1 for choosing conditions" in text


def test_the_page_states_what_it_cannot_tell_the_reader(client: TestClient) -> None:
    text = _text(client.get("/engine1/").text)

    assert "What this page cannot tell you" in text
    assert "cannot tell you how a fermentation would run" in text


def test_the_page_points_to_the_engines_that_are_unaffected_when_inside_the_shell(
    client: TestClient,
) -> None:
    page = client.get("/engine1/").text

    assert 'href="/engine2/"' in page and 'href="/strain-comparison/"' in page


def test_the_landing_page_shows_no_engine_1_output_and_says_the_engine_is_being_rebuilt(
    client: TestClient,
) -> None:
    page = client.get("/").text
    summary = re.search(r'id="engine1-summary">(.*?)</p>', page, re.S)

    assert summary is not None
    assert "replacement is being built" in _text(summary.group(1))
    assert 'class="spark"' not in page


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
