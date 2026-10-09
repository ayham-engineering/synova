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
    "sucrose": "wet-lab process (Tasneem, 2026-10-06)",
    "date_flesh": "planned, untested",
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


def test_sugar_profiles_hints():
    for profile in ("sucrose", "date_flesh"):
        assert {_hint(profile, c) for c in ("Glu_20", "Glu_30", "Glu_65")} == {"related sugar"}
        assert {_hint(profile, c) for c in ("HMF_0.5", "HMF_6", "Furf_1", "Furf_3")} == {
            "possibly relevant"
        }
        context = [
            "AcAcid_4.5", "AcAcid_6", "FrAcid_1", "FrAcid_3.5", "LacAcid_2", "LacAcid_7",
            "LevAcid_2.5", "LevAcid_5", "Ara_2", "Ara_4", "Xyl_16", "Xyl_36",
            "Gal_2", "Gal_4.5", "Man_10", "Man_16",
        ]
        assert {_hint(profile, c) for c in context} == {"context only"}
        assert _hint(profile, "NaCl_80") is None


TRIVELLIN = "Trivellin et al. 2023, Life Sci Alliance 7(1):e202302215"


def test_lignocellulosic_hints_are_relevant_and_each_cites_its_table_s1_row():
    hints = hints_for(Profile.lignocellulosic)
    expected = {
        "HMF_0.5", "HMF_6", "Furf_1", "Furf_3", "AcAcid_4.5", "AcAcid_6", "FrAcid_1",
        "FrAcid_3.5", "LacAcid_2", "LacAcid_7", "LevAcid_2.5", "LevAcid_5",
        "Ara_2", "Ara_4", "Xyl_16", "Xyl_36",
    }
    assert set(hints) == expected
    for h in hints.values():
        assert h.hint == "relevant"
        assert h.source.startswith(f"{TRIVELLIN}, Table S1 (inline-supplementary-material-1.xls) row ")


def test_a_sourced_hint_quotes_the_text_that_was_read():
    for h in hints_for(Profile.lignocellulosic).values():
        if h.status is HintStatus.sourced:
            assert "Read in full text:" in h.rationale
            assert '"' in h.rationale


def test_none_profile_has_no_hints():
    assert hints_for(Profile.none) == {}


def test_json_carries_profile_status_and_hints(client: TestClient):
    for profile, status in STATUSES.items():
        body = post(client, profile, ["Glu_20", "HMF_6"]).json()
        assert body["profile"] == profile
        assert body["profile_status"] == status
    body = post(client, "lignocellulosic", ["HMF_6", "NaCl_80"]).json()
    assert body["hints"]["HMF_6"]["hint"] == "relevant"
    assert body["hints"]["HMF_6"]["unsourced"] is False
    assert "NaCl_80" not in body["hints"]


def test_profile_defaults_to_none_with_no_hints(client: TestClient):
    body = post(client).json()
    assert body["profile"] == "none"
    assert body["hints"] == {}


def test_unknown_profile_is_rejected(client: TestClient):
    assert post(client, "beer").status_code == 422
    r = client.get("/", params={"phenotype": "CDW", "condition": "HMF_6", "profile": "beer"})
    assert r.status_code == 400
    assert "Unknown profile: beer" in r.text


def test_hints_never_filter_conditions(client: TestClient):
    ids = [c.id for c in all_conditions()]
    for profile in ("none", *STATUSES):
        html = client.get("/", params={"profile": profile}).text
        assert html.count('name="condition"') == 29
        body = post(client, profile, ids).json()
        assert [c["id"] for c in body["conditions"]] == ids


def _panel(html: str) -> str:
    return html.split('id="disclosure-panel"')[1].split("</section>")[0]


def test_profile_status_shown_on_screen_and_in_the_disclosure_panel(client: TestClient):
    for profile, status in STATUSES.items():
        r = client.get("/", params={"phenotype": "CDW", "condition": "HMF_6", "profile": profile})
        assert r.status_code == 200
        assert status in _panel(r.text)
        form = r.text.split('id="comparison-form"')[1]
        assert status in form


def test_profile_selector_lists_every_profile_with_its_status(client: TestClient):
    html = client.get("/").text
    selector = html.split('id="profile"')[1].split("</select>")[0]
    for profile, status in STATUSES.items():
        assert f'value="{profile}"' in selector
        assert status in selector
    assert 'value="none" selected' in selector


@pytest.fixture
def hints_file(tmp_path, monkeypatch):
    """Point the loader at a temporary hints file; restore the real one afterwards."""
    path = tmp_path / "hints.csv"

    def write(*rows: str) -> None:
        path.write_text("profile,condition,hint,rationale,source,status\n" + "".join(r + "\n" for r in rows))
        monkeypatch.setattr(profiles, "HINTS_PATH", path)
        profiles._hints.cache_clear()

    yield write
    monkeypatch.undo()
    profiles._hints.cache_clear()


S1_SOURCE = f'"{TRIVELLIN}, Table S1 (inline-supplementary-material-1.xls) row 11 (HMF): (Palmqvist et al., 1998)"'


def test_unsourced_label_shows_the_table_s1_reference():
    h = Hint(hint="relevant", rationale="r", source=S1_SOURCE.strip('"'), status=HintStatus.unsourced)
    assert h.unsourced_label == "unsourced; Trivellin cites Palmqvist et al., 1998, not verified by us"


def test_unsourced_label_keeps_todays_text_without_a_table_s1_reference():
    h = Hint(hint="relevant", rationale="r", source="", status=HintStatus.unsourced)
    assert h.unsourced_label == "unsourced"


def test_only_unsourced_hints_have_an_unsourced_label():
    for status in (HintStatus.sourced, HintStatus.interpretation):
        h = Hint(hint="relevant", rationale="r", source=S1_SOURCE.strip('"'), status=status)
        assert h.unsourced_label is None


def test_unsourced_hint_with_a_reference_renders_it(client: TestClient, hints_file):
    hints_file(f"lignocellulosic,HMF_6,relevant,why,{S1_SOURCE},unsourced")
    html = client.get("/", params={"profile": "lignocellulosic"}).text
    label = html.split('value="HMF_6"')[1].split("</label>")[0]
    assert "relevant" in label
    assert "(unsourced; Trivellin cites Palmqvist et al., 1998, not verified by us)" in label


def test_unsourced_hint_with_empty_source_renders_plain_unsourced(client: TestClient, hints_file):
    hints_file("lignocellulosic,HMF_6,relevant,why,,unsourced")
    html = client.get("/", params={"profile": "lignocellulosic"}).text
    label = html.split('value="HMF_6"')[1].split("</label>")[0]
    assert "(unsourced)" in label
    assert "Trivellin cites" not in label


def test_unsourced_label_is_in_the_json(client: TestClient, hints_file):
    hints_file(f"lignocellulosic,HMF_6,relevant,why,{S1_SOURCE},unsourced")
    body = post(client, "lignocellulosic", ["HMF_6"]).json()
    assert body["hints"]["HMF_6"]["unsourced_label"].startswith("unsourced; Trivellin cites Palmqvist")


def test_sourced_hint_does_not_render_as_unsourced(client: TestClient):
    html = client.get("/", params={"profile": "lignocellulosic"}).text
    label = html.split('value="HMF_6"')[1].split("</label>")[0]
    assert "relevant" in label
    assert "unsourced" not in label


def test_sugar_profile_hint_renders_beside_its_condition(client: TestClient):
    html = client.get("/", params={"profile": "sucrose"}).text
    label = html.split('value="Glu_20"')[1].split("</label>")[0]
    assert "related sugar" in label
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


def test_loader_rejects_an_unknown_hint_status(tmp_path, monkeypatch):
    bad = tmp_path / "hints.csv"
    bad.write_text(
        "profile,condition,hint,rationale,source,status\n"
        "sucrose,Glu_20,related sugar,why,,made-up\n"
    )
    monkeypatch.setattr(profiles, "HINTS_PATH", bad)
    profiles._hints.cache_clear()
    try:
        with pytest.raises(ValueError):
            hints_for(Profile.sucrose)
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


SUCROSE_NOTE = (
    "Wet-lab medium YPS30: 300 g sucrose, 20 g tryptone and 10 g yeast extract in 1000 mL "
    "total, including the 10% (100 mL) inoculum, so 300 g/L sucrose at the start of "
    "fermentation."
)
DATE_FLESH_NOTE = (
    "Planned extension, untested: dates are not yet used in our wet-lab process "
    "(Tasneem, 2026-10-06), so there is no date-flesh sugar concentration to enter."
)


def test_sucrose_note_gives_the_medium_and_the_open_question():
    notes = notes_for(Profile.sucrose)
    assert [(n.note, n.source) for n in notes] == [(SUCROSE_NOTE, "wet lab, Tasneem 2026-10-08; inoculum volume confirmed by Teeba Waddah 2026-10-08")]


def test_date_flesh_note_is_sourced_to_the_wet_lab_and_the_spec():
    notes = notes_for(Profile.date_flesh)
    assert [n.note for n in notes] == [DATE_FLESH_NOTE]
    assert notes[0].source == "wet lab, Tasneem 2026-10-06; spec profile table"


def test_the_sucrose_note_cites_figures_data_md_holds():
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


@pytest.mark.parametrize("profile,note", [("sucrose", SUCROSE_NOTE), ("date_flesh", DATE_FLESH_NOTE)])
def test_sugar_profile_notes_reach_the_page_json_and_csv(client: TestClient, profile, note):
    import html as html_lib

    page = html_lib.unescape(client.get("/", params={"profile": profile}).text)
    assert note in page.split('id="profile-notes"')[1].split("</ul>")[0]
    assert [n["note"] for n in post(client, profile, ["Glu_20"]).json()["profile_notes"]] == [note]
    exported = client.get("/comparison.csv", params={"phenotype": "CDW", "condition": "Glu_20", "profile": profile}).text
    assert next(r for r in csv.reader(exported.splitlines()) if r[0] == "# profile_note")[1] == note


def test_json_and_page_carry_the_profile_notes(client: TestClient):
    body = post(client, "lignocellulosic", ["HMF_6"]).json()
    assert [n["note"] for n in body["profile_notes"]] == [n.note for n in notes_for(Profile.lignocellulosic)]
    assert post(client, "none", ["HMF_6"]).json()["profile_notes"] == []
    html = client.get("/", params={"profile": "lignocellulosic"}).text
    assert 'id="profile-notes"' in html
    assert "Literature-based, untested by us" in html
    assert re.search(r'<ul id="profile-notes" hidden></ul>', client.get("/").text)


def test_loader_rejects_notes_for_the_none_profile(tmp_path, monkeypatch):
    bad = tmp_path / "notes.csv"
    bad.write_text("profile,note,source\nnone,x,y\n")
    monkeypatch.setattr(profiles, "NOTES_PATH", bad)
    profiles._notes.cache_clear()
    try:
        with pytest.raises(ValueError):
            notes_for(Profile.none)
    finally:
        monkeypatch.undo()
        profiles._notes.cache_clear()


def test_selector_states_hint_count_and_when_they_appear(client: TestClient):
    def summary(profile: str) -> str:
        html = client.get(f"/?profile={profile}").text
        found = re.search(r'<p id="profile-hints">(.*?)</p>', html, re.S)
        assert found is not None
        return found.group(1)

    for profile in Profile:
        assert summary(profile.value)  # always present, never silent

    assert "no hints" in summary("none")
    assert "only after you press Compare strains" in summary("sucrose")
    assert "23 hints" in summary("sucrose")
    assert "23 hints" in summary("date_flesh")
    assert "16 hints (16 sourced)" in summary("lignocellulosic")
    # Profiles with only interpretation hints say, in words, that none are sourced.
    assert "No sourced hints for this profile yet" in summary("sucrose")
    assert "No sourced hints" not in summary("lignocellulosic")


def test_zero_sourced_hint_profile_says_so(monkeypatch):
    monkeypatch.setattr(profiles, "_hints", lambda: {p: {} for p in Profile})
    assert profiles.hint_summary(Profile.sucrose).startswith("No sourced hints for this profile yet. ")


def test_without_script_hints_are_in_the_html_with_their_evidence_label(client: TestClient):
    """Progressive enhancement: the server renders the profile's hints, each
    labelled with what kind of claim it is, with no JavaScript involved."""
    sucrose = dict(visible_hint_slots(client.get("/", params={"profile": "sucrose"}).text))
    assert len(sucrose) == len(hints_for(Profile.sucrose)) == 23
    assert all(text.endswith("(our interpretation)") for text in sucrose.values())

    ligno = dict(visible_hint_slots(client.get("/", params={"profile": "lignocellulosic"}).text))
    assert len(ligno) == 16
    assert all(text.endswith("(sourced)") for text in ligno.values())
    assert "only after you press Compare strains" in client.get("/", params={"profile": "sucrose"}).text


def test_unsourced_hint_label_survives(monkeypatch):
    h = Hint(hint="x", rationale="r", source="Table S1 (Smith et al. 2010)", status=HintStatus.unsourced)
    assert profiles.hint_label(h) == "unsourced; Trivellin cites Smith et al. 2010, not verified by us"
