"""Process profiles: relevance hints are flags from a separate mapping file."""

from fastapi.testclient import TestClient

from strain_comparison.data import all_conditions
import csv

import pytest

from strain_comparison import profiles
from strain_comparison.profiles import HINTS_PATH, HintStatus, Profile, hints_for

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


def test_lignocellulosic_hints_are_relevant_and_unsourced():
    hints = hints_for(Profile.lignocellulosic)
    expected = {
        "HMF_0.5", "HMF_6", "Furf_1", "Furf_3", "AcAcid_4.5", "AcAcid_6", "FrAcid_1",
        "FrAcid_3.5", "LacAcid_2", "LacAcid_7", "LevAcid_2.5", "LevAcid_5",
        "Ara_2", "Ara_4", "Xyl_16", "Xyl_36",
    }
    assert set(hints) == expected
    assert all(h.hint == "relevant" and h.unsourced for h in hints.values())


def test_none_profile_has_no_hints():
    assert hints_for(Profile.none) == {}


def test_json_carries_profile_status_and_hints(client: TestClient):
    for profile, status in STATUSES.items():
        body = post(client, profile, ["Glu_20", "HMF_6"]).json()
        assert body["profile"] == profile
        assert body["profile_status"] == status
    body = post(client, "lignocellulosic", ["HMF_6", "NaCl_80"]).json()
    assert body["hints"]["HMF_6"]["hint"] == "relevant"
    assert body["hints"]["HMF_6"]["unsourced"] is True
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


def test_unsourced_hint_renders_as_unsourced(client: TestClient):
    html = client.get("/", params={"profile": "lignocellulosic"}).text
    label = html.split('value="HMF_6"')[1].split("</label>")[0]
    assert "relevant" in label
    assert "unsourced" in label


def test_sugar_profile_hint_renders_beside_its_condition(client: TestClient):
    html = client.get("/", params={"profile": "sucrose"}).text
    label = html.split('value="Glu_20"')[1].split("</label>")[0]
    assert "related sugar" in label
    assert "unsourced" not in label


def test_none_profile_renders_no_hints(client: TestClient):
    html = client.get("/").text
    assert 'class="condition-hint"' not in html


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
