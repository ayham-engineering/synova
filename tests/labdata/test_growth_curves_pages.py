"""Lab data growth curves through the shell's HTTP surface: the result page, the transfers to Engine 1 and to Strain comparison.

Data: the real LBCM1001 first-cultivation plate of Trivellin et al. (2023) (CC BY 4.0; MIT repository, see
tests/labdata/fixtures/PROVENANCE.json), arranged by tests/labdata/test_growth_curves.py (the three wells of furfural at 1 g/L as
the "lab strain" and the three 20 g/L glucose wells of the same plate as the reference).
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

from tests.labdata.test_growth_curves import PROTOCOL_MATCHING_TRIVELLIN, _template

_SETTINGS = {
    "sc_temperature_c": "30", "sc_initial_sugar_g_per_l": "20", "sc_inoculum_g_per_l": "0.1",
    "sc_duration_hours": "72", "sc_seed": "2026", "sc_draws": "20",
}


def _text(html: str) -> str:
    plain = re.sub(r"<[^>]+>", " ", html)
    for entity, char in (("&nbsp;", " "), ("&rsquo;", "’"), ("&amp;", "&"), ("&#39;", "'"), ("&#34;", '"'), ("&ldquo;", "“"), ("&rdquo;", "”")):
        plain = plain.replace(entity, char)
    return re.sub(r"\s+", " ", plain)


def _upload(client: TestClient, text: str):
    return client.post("/lab-data/growth-curves", files={"file": ("growth.csv", text.encode("utf-8"), "text/csv")})


def _href(html: str, element_id: str) -> str:
    return re.search(rf'id="{element_id}" href="([^"]+)"', html).group(1).replace("&amp;", "&")  # type: ignore[union-attr]


def test_the_page_offers_the_growth_template_and_names_trivellins_protocol(client: TestClient) -> None:
    page = client.get("/lab-data/")
    text = _text(page.text)
    assert "Work out a growth ratio from growth curves" in text
    assert "96-well microtiter plates" in text and "30 °C" in text and "Growth Profiler 960" in text and "no blank subtraction" in text
    assert "r² below 0.985" in text
    download = client.get("/lab-data/growth-curves-template.csv")
    assert download.status_code == 200 and "# reference_strain:" in download.text


def test_a_plate_gives_the_ratio_the_well_table_and_the_two_standing_lines(client: TestClient) -> None:
    response = _upload(client, _template("Furf_1"))
    text = _text(response.text)
    assert response.status_code == 200
    assert "What your plate gives for LBCM1001" in text and "Growth ratio: 0.8" in text
    assert "Maximum growth rate (1/h)" in text and "Fit quality (r², no unit)" in text
    assert "0 of your strain’s 3 wells and 0 of the reference’s 3 wells showed no growth" in text
    assert "What this means" in text and "What it cannot tell you" in text
    assert "has not been checked on other instruments" in text and "LBCM1001" in text
    assert 'id="growth-both-note"' not in response.text


def test_with_a_blank_both_values_are_shown_labelled_and_the_unsubtracted_one_is_the_one_for_trivellins_table(client: TestClient) -> None:
    response = _upload(client, _template("Furf_1", blank="AcAcid_6"))
    text = _text(response.text)
    assert "No blank subtracted (computed as Trivellin et al. computed theirs)" in text
    assert "Blank subtracted (your blank wells' mean taken off at each time)" in text
    assert "the first value, with nothing subtracted, is the one to put beside their table" in text


def test_a_protocol_that_matches_says_so_and_one_that_differs_is_flagged_not_directly_comparable(client: TestClient) -> None:
    same = _text(_upload(client, _template("Furf_1")).text)
    assert "Every protocol field you recorded matches" in same and "Different protocol" not in same
    meta = {**PROTOCOL_MATCHING_TRIVELLIN, "medium": "YPD", "instrument": "Tecan Spark", "signal_type": "OD600"}
    different = _text(_upload(client, _template("Furf_1", meta=meta)).text)
    assert "Different protocol" in different and "not directly comparable with theirs" in different
    assert "The ratio is still meaningful, because your strain and its reference were grown together" in different
    assert "medium: you recorded “YPD”" in different or 'medium: you recorded "YPD"' in different


def test_the_ratio_feeds_engine_1_only_when_the_reference_is_cenpk113_7d(client: TestClient) -> None:
    allowed = _upload(client, _template("Furf_1"))
    assert 'id="growth-engine1-link"' in allowed.text
    other = _upload(client, _template("Furf_1", meta={**PROTOCOL_MATCHING_TRIVELLIN, "reference_strain": "S288C"}))
    text = _text(other.text)
    assert 'id="growth-engine1-link"' not in other.text
    assert "is not sent to Engine 1" in text and "is not CEN.PK113-7D" in text and "grow CEN.PK113-7D beside your strain" in text
    assert 'id="growth-strain-comparison-link"' in other.text, "the lab row may still be shown in Strain comparison"


def test_the_engine_1_transfer_simulates_the_lab_strain_labelled_predicted_with_the_data_tag(client: TestClient) -> None:
    link = _href(_upload(client, _template("Furf_1")).text, "growth-engine1-link")
    page = client.get(link)
    text = _text(page.text)
    assert page.status_code == 200 and 'id="lab-strain"' in page.text
    assert "was measured by your lab against CEN.PK113-7D on one plate, in 3 wells, and 0 of them did not grow" in text
    query = parse_qs(urlparse(link).query)
    result = client.post("/engine1/strain-lab", data={
        "lab_name": query["lab_name"][0], "lab_ratios": query["lab_ratios"][0], "lab_reference_ratios": query["lab_reference_ratios"][0], **_SETTINGS,
    })
    out = _text(result.text)
    assert result.status_code == 200 and 'id="strain-condition-result"' in result.text
    assert "your lab's own plate conditions" in out or "your lab’s own plate conditions" in out
    assert "the rate of CEN.PK113-7D grown beside it on your plate" in out
    assert "From your data" in out and "predicted" in out.lower()


def test_a_damaged_transfer_address_is_refused_in_a_sentence(client: TestClient) -> None:
    response = client.get("/engine1/?lab_name=X&lab_ratios=0.9,abc")
    assert response.status_code == 400 and "Go back to Lab data and use its link again" in _text(response.text)


def test_the_lab_row_appears_beside_the_ranked_table_and_leaves_the_ranking_exactly_as_it_was(client: TestClient) -> None:
    link = _href(_upload(client, _template("Furf_1", meta={**PROTOCOL_MATCHING_TRIVELLIN, "medium": "YPD"})).text, "growth-strain-comparison-link")
    query = urlparse(link).query
    base = "phenotype=umax&condition=Glu_20&condition=Furf_1"
    without = client.get(f"/strain-comparison/?{base}")
    with_row = client.get(f"/strain-comparison/?{base}&{query}")

    assert with_row.status_code == 200 and 'id="lab-row"' in with_row.text and 'id="lab-row"' not in without.text
    def table(html: str) -> str:
        found = re.search(r'<section id="comparison-result">.*?</section>', html, re.S)
        assert found is not None
        return found.group(0)

    assert table(with_row.text) == table(without.text), "the ranked table must not change"
    text = _text(with_row.text)
    assert "Measured, your lab" in text and "Different protocol, not directly comparable" in text
    assert "left out of the average rank and of the robustness number" in text
    assert "grew at 0.8" in text and "3 wells, 0 of which did not grow" in text


def test_a_lab_row_with_a_matching_protocol_does_not_carry_the_different_protocol_flag(client: TestClient) -> None:
    link = _href(_upload(client, _template("Furf_1")).text, "growth-strain-comparison-link")
    text = _text(client.get(link).text)
    assert 'Different protocol' not in text and "Every protocol field you recorded matches" in text


def test_a_damaged_lab_row_is_refused_and_a_partial_one_too(client: TestClient) -> None:
    broken = client.get("/strain-comparison/?lab_name=X&lab_ratio=-1&lab_reference=Y&lab_n=3&lab_k=0&lab_differs=1")
    assert broken.status_code == 400 and "lab row's numbers are not usable" in _text(broken.text).replace("’", "'")
    partial = client.get("/strain-comparison/?lab_name=X")
    assert partial.status_code == 400 and "part of a lab row" in _text(partial.text)


def test_strain_comparison_renders_exactly_as_before_when_there_is_no_lab_row(client: TestClient) -> None:
    page = client.get("/strain-comparison/?phenotype=umax&condition=Glu_20")
    assert page.status_code == 200 and "lab-row" not in page.text
