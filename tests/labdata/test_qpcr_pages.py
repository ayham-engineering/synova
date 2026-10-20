"""RT-qPCR through the shell's HTTP surface: the page, the preset, the checks, and the join to Engine 2.

Data. The uploaded Ct values are Pfaffl's (2001, Nucleic Acids Research 29(9):e45) Table 2 mean crossing points at 20 ng for the sample and
the control, which the paper prints, with his Table 3 efficiencies (TyrA 2.09, Gst 1.99). One named defect: those are E. coli genes, so
for the join to Engine 2 TyrA is labelled with the real yeast systematic name YHL020C (OPI1) and Gst with YLR437C (DIF1), only so that the
join has genes to find; the page's output for them is not a statement about yeast. The Engine 2 side is its own real fixtures (R64 annotation
subset, literature-catalogue subset; see tests/engine2/fixtures/PROVENANCE.json).
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

PFAFFL = """# efficiency_TyrA: 2.09
# efficiency_Gst: 1.99
# systematic_id_TyrA: YHL020C
# systematic_id_Gst: YLR437C
sample_type,sample,gene,replicate,ct
sample,control,TyrA,1,20.303
sample,control,Gst,1,14.277
sample,M9,TyrA,1,15.020
sample,M9,Gst,1,14.533
no_rt,control,TyrA,1,
no_template,control,TyrA,1,undetermined
no_rt,control,Gst,1,
no_template,control,Gst,1,
"""
FORM = {"reference_genes": "Gst", "calibrator": "control"}


def _text(html: str) -> str:
    plain = re.sub(r"<[^>]+>", " ", html)
    for entity, char in (("&nbsp;", " "), ("&rsquo;", "’"), ("&amp;", "&"), ("&#39;", "'"), ("&#34;", '"'), ("&ldquo;", "“"), ("&rdquo;", "”")):
        plain = plain.replace(entity, char)
    return re.sub(r"\s+", " ", plain)


def _upload(client: TestClient, text: str = PFAFFL, path: str = "/lab-data/qpcr", **form: str):
    return client.post(path, files={"file": ("q.csv", text.encode("utf-8"), "text/csv")}, data={**FORM, **form})


def test_the_page_offers_a_blank_template_and_the_teams_panel_as_a_preset_not_a_limit(client: TestClient) -> None:
    page = client.get("/lab-data/")
    assert 'id="qpcr-template-link"' in page.text and 'id="qpcr-preset-link"' in page.text
    blank = client.get("/lab-data/qpcr-template.csv")
    assert blank.status_code == 200 and "sample_type,sample,gene,replicate,ct" in blank.text and "systematic_id_PDC1" not in blank.text

    preset = client.get("/lab-data/?preset=team")
    text = _text(preset.text)
    assert preset.status_code == 200 and 'id="qpcr-preset-table"' in preset.text
    for gene, systematic in (("PDC1", "YLR044C"), ("ADH1", "YOL086C"), ("ALG9", "YNL219C"), ("TAF10", "YDR167W"), ("UBC6", "YER100W")):
        assert gene in text and systematic in text
    assert "a starting point, not a limit" in text and "Teste et al. (2009) report as stable" in text
    assert 'value="ALG9, TAF10, UBC6"' in preset.text
    template = client.get("/lab-data/qpcr-template.csv?preset=team")
    assert "# systematic_id_PDC1: YLR044C" in template.text and "# systematic_id_UBC6: YER100W" in template.text
    assert client.get("/lab-data/?preset=nope").status_code == 400


def test_the_three_methods_are_shown_with_the_papers_ratio_and_the_standing_statements(client: TestClient) -> None:
    response = _upload(client)
    text = _text(response.text)
    assert response.status_code == 200 and 'id="qpcr-folds"' in response.text
    assert "58.6" in text, "Pfaffl's own ratio for these values (printed 58.625) appears"
    assert "Livak and Schmittgen 2001" in text and "assumes 100% efficiency" in text
    assert "Pfaffl 2001" in text and "Vandesompele et al. 2002" in text
    assert "No uncertainty is shown for a fold change, because none of the cited papers we could read gives a method for it" in text
    assert "never change a prediction in Engine 1" in text and "What this means" in text and "What it cannot tell you" in text
    assert "Spread as a share of the mean Ct" in text and "Mean Ct (cycles)" in text


def test_a_method_that_needs_efficiencies_says_so_and_the_assumed_doubling_is_listed(client: TestClient) -> None:
    text = _text(_upload(client, PFAFFL.replace("# efficiency_TyrA: 2.09\n", "")).text)
    assert "Not computed: it needs a measured efficiency for TyrA" in text
    assert "No efficiency was given for TyrA" in text and "a doubling each cycle (100% efficiency) was assumed" in text


def test_the_checks_are_off_until_a_limit_is_set_and_the_page_lists_which(client: TestClient) -> None:
    off = _text(_upload(client).text)
    assert "The replicate-spread flag is off" in off and "The high-Ct flag is off" in off and "The control-gap flag is off" in off
    assert "No check flagged anything" in off
    on = _text(_upload(client, max_ct="14.5").text)
    assert "above your limit of 14.5" in on and "The high-Ct flag is off" not in on


def test_a_control_that_amplifies_is_warned_about_in_words_that_say_what_to_do(client: TestClient) -> None:
    text = _text(_upload(client, PFAFFL.replace("no_rt,control,TyrA,1,", "no_rt,control,TyrA,1,31.2")).text)
    assert "gave a Ct of 31.20" in text and "may be contaminated" in text and "Repeat the control" in text


def test_a_file_or_setting_that_cannot_be_used_is_refused_in_a_full_sentence(client: TestClient) -> None:
    bad = _upload(client, PFAFFL.replace("15.020", "abc"))
    assert bad.status_code == 400 and "must be a Ct between 0 and 60 cycles" in _text(bad.text) and "nothing was changed to make it fit" in _text(bad.text)
    wrong = _upload(client, reference_genes="ACT1")
    assert wrong.status_code == 400 and "The reference gene ACT1 is not in your table" in _text(wrong.text)
    cal = _upload(client, calibrator="nope")
    assert cal.status_code == 400 and "calibrator sample" in _text(cal.text)
    limit = _upload(client, max_ct="-3")
    assert limit.status_code == 400 and "must be a number above zero" in _text(limit.text)
    assert client.post("/lab-data/qpcr", files={"file": ("q.csv", b"\xff\xfe", "text/csv")}, data=FORM).status_code == 400


def test_the_fold_changes_join_engine_2_on_the_systematic_name_in_separate_columns(client: TestClient) -> None:
    page = _upload(client)
    link = re.search(r'class="qpcr-engine2-link" href="([^"]+)"', page.text)
    assert link is not None
    address = link.group(1).replace("&amp;", "&")
    assert urlparse(address).path == "/engine2/lab-genes" and "gene=YHL020C%3A" in address
    joined = client.get(address)
    text = _text(joined.text)
    assert joined.status_code == 200 and 'id="lab-genes-table"' in joined.text
    for header in ("Systematic name", "What SGD says (Engine 2)", "Literature catalogue (Engine 2)", "Fold change, measured by your lab (no unit)"):
        assert header in text
    assert "YHL020C" in text and "OPI1" in text and "overexpression" in text, "the real catalogue entry for OPI1 is shown"
    direct = _text(client.get("/engine2/lab-genes?gene=YLR437C:0.4&method=ddct&sample=M9&calibrator=control").text)
    assert "YLR437C" in direct and "absent from the literature catalogue" in direct
    assert "never combined into one number" in text and "never changes a prediction in Engine 1 or a ranking in Engine 2" in text


def test_engine_2_refuses_an_address_it_cannot_read_and_says_what_to_do(client: TestClient) -> None:
    for query, expected in (
        ("gene=YHL020C:abc&method=normalised&sample=a&calibrator=b", "not a systematic gene name and a fold change above zero"),
        ("gene=YHL020C:2&method=unknown&sample=a&calibrator=b", "names a calculation this page does not know"),
        ("method=normalised&sample=a&calibrator=b", "carries no genes"),
        ("gene=YHL020C:2&method=normalised&sample=a&calibrator=b&extra=1", "a part this page does not use"),
    ):
        response = client.get(f"/engine2/lab-genes?{query}")
        assert response.status_code == 400 and expected in _text(response.text) and "Go back to Lab data" in _text(response.text) or "In Lab data" in _text(response.text)


def test_an_unresolved_gene_is_stated_as_unresolved_and_not_guessed(client: TestClient) -> None:
    text = _text(client.get("/engine2/lab-genes?gene=YAL999C:2&method=ddct&sample=a&calibrator=b").text)
    assert "did not resolve to a gene in the R64 annotation" in text and "not checked: the name did not resolve" in text


def test_the_engine_2_join_page_changes_nothing_in_engine_2(client: TestClient) -> None:
    def stable(html: str) -> str:
        return re.sub(r"explain-\d+", "explain-N", html)

    before = stable(client.get("/engine2/").text)
    client.get("/engine2/lab-genes?gene=YHL020C:2.5&method=ddct&sample=a&calibrator=b")
    assert stable(client.get("/engine2/").text) == before


def test_uploading_rt_qpcr_changes_nothing_in_engine_1(client: TestClient) -> None:
    def stable(html: str) -> str:
        return re.sub(r"explain-\d+", "explain-N", html)  # the hover ids count up through the process

    before = stable(client.get("/engine1/").text)
    _upload(client)
    assert stable(client.get("/engine1/").text) == before
    sim_before = client.post("/engine1/", data={"temperature_c": "30", "initial_sugar_g_per_l": "100", "inoculum_g_per_l": "0.1", "duration_hours": "72", "draws": "20"}).text
    _upload(client, PFAFFL.replace("15.020", "10.000"))
    sim_after = client.post("/engine1/", data={"temperature_c": "30", "initial_sugar_g_per_l": "100", "inoculum_g_per_l": "0.1", "duration_hours": "72", "draws": "20"}).text
    assert stable(sim_before) == stable(sim_after)


def test_run_on_its_own_the_app_says_it_cannot_hand_the_fold_changes_on(monkeypatch: pytest.MonkeyPatch) -> None:
    from labdata.app import app as standalone

    monkeypatch.setattr(standalone.state, "simulate", None)
    text = _text(_upload(TestClient(standalone), path="/qpcr").text)
    assert "This app is running on its own, so it cannot hand the fold changes to Engine 2" in text
