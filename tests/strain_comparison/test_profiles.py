"""Process profiles: relevance hints are flags from a separate mapping file."""

import re

from fastapi.testclient import TestClient

from strain_comparison.data import all_conditions
import csv

import pytest

from strain_comparison import profiles
from strain_comparison.profiles import (
    HINTS_PATH,
    NOTES_PATH,
    Hint,
    HintStatus,
    Profile,
    hints_for,
    notes_for,
)

STATUSES = {
    "lignocellulosic": "literature-based, untested by us",
}


def post(client: TestClient, profile=None, conditions=("HMF_6",)):
    body = {"phenotype": "CDW", "condition_ids": list(conditions)}
    if profile is not None:
        body["profile"] = profile
    return client.post("/comparison", json=body)


def visible_hint_slots(html: str) -> list[tuple[str, str]]:
    """(condition ID, text) for each hint slot that is shown (not `hidden`)."""
    return re.findall(r'<span class="condition-hint" data-hint-for="([^"]+)" title="[^"]*">([^<]*)</span>', html)


def _hint(profile: str, condition: str) -> str | None:
    h = hints_for(Profile(profile)).get(condition)
    return h.hint if h else None


def test_hints_live_in_a_separate_mapping_file():
    assert HINTS_PATH.suffix == ".csv"
    assert HINTS_PATH.read_text().splitlines()[0] == "profile,condition,hint,rationale,source,status"


def test_sourced_hint_does_not_render_as_unsourced(client: TestClient):
    html = client.get("/", params={"profile": "lignocellulosic"}).text
    label = html.split('value="HMF_6"')[1].split("</label>")[0]
    assert "relevant" in label
    assert "unsourced" not in label


def test_none_profile_renders_no_hints(client: TestClient):
    html = client.get("/").text
    assert visible_hint_slots(html) == []


def test_every_condition_in_the_hints_file_is_a_known_condition():
    known = {c.id for c in all_conditions()}
    with HINTS_PATH.open(newline="") as f:
        assert {row["condition"] for row in csv.DictReader(f)} <= known


def test_hint_status_is_one_of_the_enum_values():
    assert {h.status for p in Profile for h in hints_for(p).values()} <= set(HintStatus)


def test_loader_rejects_an_unknown_hint_status(real_hints_with_one_defect, monkeypatch):
    # The project's real hints file with one defect: the status of the real HMF_6 row is "made-up",
    # which is not one of the allowed statuses.
    bad = real_hints_with_one_defect("HMF_6", status="made-up")
    monkeypatch.setattr(profiles, "HINTS_PATH", bad)
    profiles._hints.cache_clear()
    try:
        with pytest.raises(ValueError):
            hints_for(Profile.lignocellulosic)
    finally:
        profiles._hints.cache_clear()


def test_notes_live_beside_the_hints_file_and_each_has_a_source():
    assert NOTES_PATH.parent == HINTS_PATH.parent
    assert NOTES_PATH.read_text(encoding="utf-8").splitlines()[0] == "profile,note,source"
    for p in Profile:
        assert all(n.note and n.source for n in notes_for(p))


def test_none_profile_has_no_notes():
    assert notes_for(Profile.none) == []


def test_lignocellulosic_notes_cover_status_verification_and_lactic_acid():
    text = " ".join(n.note for n in notes_for(Profile.lignocellulosic))
    assert "untested by us" in text
    assert "Verified:" in text
    assert "not read by us" in text
    assert "HMF doses are 0.5 and 6 g/L" in text and "contained 0.6 g/L HMF" in text
    assert '"Lactic acid is encountered during bioethanol production because of contamination with Lactobacillus spp."' in text


def test_lignocellulosic_note_claims_match_the_hints_file():
    # The note says all 8 chemicals are verified; keep it true or change the note.
    hints = hints_for(Profile.lignocellulosic)
    assert {h.status for h in hints.values()} == {HintStatus.sourced}
    assert len({c.split("_")[0] for c in hints}) == 8
    text = " ".join(n.note for n in notes_for(Profile.lignocellulosic))
    assert "for each of the 8 chemicals" in text


def test_data_md_holds_the_wet_lab_medium_the_gap_statement_derives_from():
    data_md = (HINTS_PATH.parents[1] / "docs" / "DATA.md").read_text(encoding="utf-8")
    assert "in 1000 mL total" in data_md and "300 g/L sucrose at the start of fermentation" in data_md
    assert "~250 g/L alternative" in data_md and "is withdrawn" in data_md


def test_no_profile_note_mentions_a_process_temperature():
    for p in Profile:
        for n in notes_for(p):
            assert "°C" not in n.note and "temperature" not in n.note.lower()


@pytest.mark.parametrize("profile", [p.value for p in Profile])
def test_selecting_a_profile_pre_fills_no_process_input(client: TestClient, profile):
    for params in ({"profile": profile}, {"profile": profile, "phenotype": "CDW", "condition": "HMF_6"}):
        html = client.get("/", params=params).text
        assert 'id="sugar_g_per_l" name="sugar_g_per_l" type="number" step="any" min="0" value=""' in html
        assert 'id="process_temperature_c" name="process_temperature_c" type="number" step="any" value=""' in html
        sugar = html.split('id="sugar_type"')[1].split("</select>")[0]
        assert '<option value="" selected>' in sugar
        assert sugar.count(" selected") == 1
    body = post(client, profile, ["HMF_6"]).json()
    assert body["gaps"] is None



def test_only_none_and_lignocellulosic_profiles_exist():
    assert {p.value for p in Profile} == {"none", "lignocellulosic"}
    assert profiles.PROFILES[Profile.lignocellulosic].label == "Pretreated lignocellulosic waste"
    assert len(hints_for(Profile.lignocellulosic)) == 16
    assert {h.status for h in hints_for(Profile.lignocellulosic).values()} == {HintStatus.sourced}
    assert {row["profile"] for row in csv.DictReader(HINTS_PATH.open(newline=""))} == {"lignocellulosic"}
    assert {row["profile"] for row in csv.DictReader(NOTES_PATH.open(newline="", encoding="utf-8"))} == {"lignocellulosic"}


REMOVED = ("sucrose", "date_flesh")


def test_selector_offers_only_the_two_profiles(client: TestClient):
    html = client.get("/").text
    select = html.split('id="profile"')[1].split("</select>")[0]
    assert sorted(re.findall(r'<option value="([^"]*)"', select)) == ["lignocellulosic", "none"]
    assert "Pretreated lignocellulosic waste" in select
    for removed in REMOVED:
        assert f'value="{removed}"' not in select and f"profile={removed}" not in html
    for label in ("Sucrose medium", "Date flesh"):
        assert label not in html


@pytest.mark.parametrize("removed", REMOVED)
def test_an_old_url_with_a_removed_profile_falls_back_to_none_with_a_notice(client: TestClient, removed):
    response = client.get("/", params={"profile": removed, "phenotype": "CDW", "condition": "HMF_6"})
    assert response.status_code == 200
    html = response.text
    notice = re.search(r'<p id="profile-notice"[^>]*>(.*?)</p>', html, re.S)
    assert notice is not None and removed in notice.group(1) and "Showing No profile" in notice.group(1)
    assert '<option value="none" selected>' in html
    assert visible_hint_slots(html) == []
    assert 'id="comparison-error"' not in html
    assert client.get("/comparison.csv", params={"profile": removed, "phenotype": "CDW", "condition": "HMF_6"}).status_code == 200
    assert 'id="profile-notice"' not in client.get("/", params={"profile": "lignocellulosic"}).text
    assert 'id="profile-notice"' not in client.get("/").text


def test_a_hostile_profile_value_is_escaped_and_never_a_500(client: TestClient):
    response = client.get("/", params={"profile": "<script>alert(1)</script>" * 5})
    assert response.status_code == 200
    assert "<script>alert(1)</script>" not in response.text


def test_the_json_route_still_refuses_a_removed_profile(client: TestClient):
    assert post(client, "sucrose").status_code == 422


def test_selector_states_hint_count_and_when_they_appear(client: TestClient):
    def summary(profile: str) -> str:
        html = client.get(f"/?profile={profile}").text
        found = re.search(r'<p id="profile-hints">(.*?)</p>', html, re.S)
        assert found is not None
        return found.group(1)

    assert "no hints" in summary("none")
    assert "16 hints (16 sourced)" in summary("lignocellulosic")
    assert "only after you press Compare strains" in summary("lignocellulosic")
    assert "No sourced hints" not in summary("lignocellulosic")


def test_zero_sourced_hint_profile_says_so(monkeypatch):
    monkeypatch.setattr(profiles, "_hints", lambda: {p: {} for p in Profile})
    assert profiles.hint_summary(Profile.lignocellulosic).startswith("No sourced hints for this profile yet. ")


def test_without_script_hints_are_in_the_html_with_their_evidence_label(client: TestClient):
    """Progressive enhancement: the server renders the profile's hints, each
    labelled with what kind of claim it is, with no JavaScript involved."""
    ligno = dict(visible_hint_slots(client.get("/", params={"profile": "lignocellulosic"}).text))
    assert len(ligno) == 16
    assert all(text.endswith("(sourced)") for text in ligno.values())


def test_unsourced_hint_label_survives(monkeypatch):
    h = Hint(hint="x", rationale="r", source="Table S1 (Smith et al. 2010)", status=HintStatus.unsourced)
    assert profiles.hint_label(h) == "unsourced; Trivellin cites Smith et al. 2010, not verified by us"


def test_future_work_line_sits_below_the_dataset_limits(client: TestClient):
    html = client.get("/").text
    line = (
        "Future work: add Iraqi S. cerevisiae isolates, measured under the same 29 conditions "
        "with reference strains as controls, so they can be ranked alongside the published strains."
    )
    assert f'<p id="future-work">{line}</p>' in html
    assert html.index("limits-list") < html.index('id="future-work"')
    # Also present on a result page, since the disclosure panel is in the layout.
    assert 'id="future-work"' in client.get("/", params={"phenotype": "CDW", "condition": "HMF_6"}).text


def test_your_process_sugar_type_sucrose_and_gap_statements_stay(client: TestClient):
    html = client.get("/").text
    assert '<option value="sucrose"' in html.split('id="sugar_type"')[1].split("</select>")[0]
    page = client.get(
        "/", params={"phenotype": "CDW", "condition": "HMF_6", "sugar_type": "sucrose", "sugar_g_per_l": "300"}
    ).text
    assert 'id="gap-sugar"' in page
