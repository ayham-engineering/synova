"""CSV export and shareable URL (#42)."""

import builtins
import csv
import html
import io
import json
import pathlib
import re
from urllib.parse import parse_qsl

import pytest
from fastapi.testclient import TestClient

from strain_comparison.data import PROVENANCE_PATH, all_conditions
from strain_comparison.profiles import Profile, hints_for, notes_for
from strain_comparison.schemas import (
    CITATION,
    DATASET_LIMITS,
    LAG_GREW_ONLY_NOTE,
    ROBUSTNESS_DEFINITION,
    WEAK_SD_NOTE,
    YP_ETHANOL_NO_DATA,
    Phenotype,
    ProcessInput,
    SugarType,
    format_number,
)
from strain_comparison.share import query_problem, view_query


def _found(match: re.Match[str] | None) -> re.Match[str]:
    assert match is not None
    return match


def _problem(params: list[tuple[str, str]]) -> str:
    problem = query_problem(params)
    assert problem is not None
    return problem

RICH = [
    ("phenotype", "Yp"),
    ("condition", "EtOH_45"),
    ("condition", "HMF_6"),
    ("condition", "Gal_2"),
    ("profile", "lignocellulosic"),
    ("sugar_type", "sucrose"),
    ("sugar_g_per_l", "300"),
    ("process_temperature_c", "35"),
]
ALL_IDS = [c.id for c in all_conditions()]


def get_csv(client: TestClient, params):
    response = client.get("/comparison.csv", params=params)
    assert response.status_code == 200, response.text
    return response


def parse(text: str) -> tuple[dict[str, list[list[str]]], list[str], list[list[str]]]:
    """Header rows by key, then the table's column names and rows."""
    rows = list(csv.reader(io.StringIO(text, newline="")))
    start = next(i for i, r in enumerate(rows) if r[0] == "strain")
    header: dict[str, list[list[str]]] = {}
    for r in rows[:start]:
        assert r[0].startswith("# "), r
        header.setdefault(r[0][2:], []).append(r[1:])
    return header, rows[start], rows[start + 1 :]


def body_for(client: TestClient, phenotype, ids, **extra):
    response = client.post("/comparison", json={"phenotype": phenotype, "condition_ids": ids, **extra})
    assert response.status_code == 200, response.text
    return response.json()


# --- header rows ------------------------------------------------------


def test_header_rows_are_complete(client: TestClient):
    response = get_csv(client, RICH)
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    header, _, _ = parse(response.text)
    commit = json.loads(PROVENANCE_PATH.read_text())["upstream_commit"]
    assert header["citation"] == [[CITATION]]
    assert CITATION == "Trivellin et al. 2023 (online 2023-10-30), Life Sci Alliance 7(1):e202302215"
    assert header["doi"] == [["10.26508/lsa.202302215", "https://doi.org/10.26508/lsa.202302215"]]
    assert header["upstream_commit"] == [[commit]] and commit == "923a2e872c216c058886bb0678197bf68632dd64"
    assert header["phenotype"] == [["Yp", "Yp", "higher_better"]]
    assert [c[:1] for c in header["condition"]] == [["EtOH_45"], ["HMF_6"], ["Gal_2"]]
    assert header["condition"][1] == ["HMF_6", "HMF 6 g/L (high)"]
    assert header["profile"][0][0] == "lignocellulosic"
    assert header["profile_status"] == [["literature-based, untested by us"]]
    assert header["profile_note"] == [[n.note, n.source] for n in notes_for(Profile.lignocellulosic)]
    assert header["sugar_type"] == [["sucrose"]]
    assert header["sugar_g_per_l"] == [["300"]]
    assert header["process_temperature_c"] == [["35"]]
    assert header["robustness_definition"] == [[ROBUSTNESS_DEFINITION]]
    assert header["robustness_sign"] == [["closer to zero = more robust"]]
    assert "never used for ranking" in header["robustness_ranking"][0][0]
    assert header["robustness_mode"][0][0].startswith("tool:")
    assert header["robustness_yp_ethanol_note"], "Yp with an ethanol condition carries its note"
    assert [r[0] for r in header["dataset_limit"]] == DATASET_LIMITS


def test_header_agrees_with_the_json(client: TestClient):
    ids = ["EtOH_45", "HMF_6", "Gal_2"]
    body = body_for(
        client, "Yp", ids, profile="lignocellulosic", sugar_type="sucrose",
        sugar_g_per_l=300, process_temperature_c=35,
    )
    header, _, _ = parse(get_csv(client, RICH).text)
    gaps = body["gaps"]
    values = {r[0]: r[1] for r in header["gap_value"]}
    for name, value in values.items():
        assert float(value) == gaps[name]
    assert set(values) == {
        k for k in ("hexose_equivalent_g_per_l", "ratio", "ethanol_max_g_per_l",
                    "osmolarity_osmol_per_l", "osmolarity_hydrolysed_osmol_per_l",
                    "nacl_reference_osmol_per_l") if gaps[k] is not None
    }
    statements = {r[0]: r[1] for r in header["gap_statement"]}
    assert statements == {
        k: gaps[k] for k in ("basis", "sugar_clause", "ethanol_clause", "osmolarity_clause",
                             "temperature_clause", "note") if gaps[k] is not None
    }
    assert header["robustness_label"] == [[body["robustness"]["label"]]]
    assert header["robustness_yp_ethanol_note"] == [[body["robustness"]["yp_ethanol_note"]]]
    assert header["profile_status"] == [[body["profile_status"]]]


def test_every_selected_condition_has_its_hint_with_status_and_source(client: TestClient):
    header, _, _ = parse(get_csv(client, RICH).text)
    hints = hints_for(Profile.lignocellulosic)
    assert [r[0] for r in header["hint"]] == ["EtOH_45", "HMF_6", "Gal_2"]
    assert header["hint"][0][2:] == ["none"]
    hmf = hints["HMF_6"]
    assert header["hint"][1][2:] == [
        hmf.hint, hmf.status.value, hmf.source, hmf.rationale, hmf.unsourced_label or ""
    ]
    assert header["hint_fields"][0][3:6] == ["status", "source", "rationale"]


def test_an_unsourced_hint_travels_with_its_label(client: TestClient, monkeypatch, real_hints_with_one_defect):
    from strain_comparison import profiles
    from strain_comparison.profiles import HINTS_PATH

    # The project's real hints file with one defect: the real HMF_6 row (which cites Trivellin's
    # Table S1 reference for that chemical) is marked unsourced. The real file has only sourced hints.
    real = next(r for r in csv.DictReader(HINTS_PATH.open(newline="", encoding="utf-8")) if r["condition"] == "HMF_6")
    cited = real["source"].rsplit("(", 1)[1].rstrip(")")
    path = real_hints_with_one_defect("HMF_6", status="unsourced")
    monkeypatch.setattr(profiles, "HINTS_PATH", path)
    profiles._hints.cache_clear()
    try:
        header, _, _ = parse(get_csv(client, [("phenotype", "CDW"), ("condition", "HMF_6"),
                                              ("profile", "lignocellulosic")]).text)
    finally:
        monkeypatch.undo()
        profiles._hints.cache_clear()
    row = header["hint"][0]
    assert row[3] == "unsourced"
    assert row[-1] == f"unsourced; Trivellin cites {cited}, not verified by us"
    assert "Palmqvist et al., 1998" in cited  # the real Table S1 citation for HMF


def test_no_profile_and_no_inputs_say_so(client: TestClient):
    header, _, _ = parse(get_csv(client, [("phenotype", "CDW"), ("condition", "HMF_6")]).text)
    assert header["profile"][0][0] == "none"
    assert "no profile selected" in header["profile_status"][0][0]
    assert "profile_note" not in header and "sugar_type" not in header
    assert "process_temperature_c" not in header and "gap_statement" not in header
    assert header["hint"] == [["HMF_6", "HMF 6 g/L (high)", "none"]]


def test_robustness_header_when_r_is_disabled(client: TestClient):
    header, columns, _ = parse(get_csv(client, [("phenotype", "CDW"), ("condition", "HMF_6")]).text)
    assert header["robustness_disabled"] == [["Select 2 or more conditions to see robustness scores"]]
    assert "robustness_label" not in header
    assert "robustness r" not in columns and "avg rank" not in columns
    assert header["sorted_by"] == [["HMF_6"]]


# --- table rows ---------------------------------------------------------


def test_table_columns_and_status_text(client: TestClient):
    _, columns, rows = parse(get_csv(client, RICH).text)
    assert columns[:2] == ["strain", "strain category"]
    assert columns[2:7] == [f"EtOH_45 {p}" for p in ("mean", "sd", "n", "status", "flags")]
    assert columns[-4:] == ["avg rank", "avg rank basis", "robustness r", "robustness note"]
    assert len(rows) == 24
    statuses = {r[columns.index(f"{c} status")] for r in rows for c in ("EtOH_45", "HMF_6", "Gal_2")}
    assert statuses == {"ok", "no data", "no growth"}
    etred = next(r for r in rows if r[0] == "ETRED")
    assert etred[columns.index("Gal_2 status")] == "no data"
    assert etred[columns.index("Gal_2 mean")] == ""


def test_ethanol_yp_is_no_data_with_its_reason(client: TestClient):
    _, columns, rows = parse(get_csv(client, RICH).text)
    for r in rows:
        assert r[columns.index("EtOH_45 status")] == "no data"
        assert r[columns.index("EtOH_45 mean")] == "" and r[columns.index("EtOH_45 n")] == "0"
        assert r[columns.index("EtOH_45 flags")] == YP_ETHANOL_NO_DATA


def test_every_number_has_its_caveat_in_the_same_row(client: TestClient):
    for phenotype in Phenotype:
        _, columns, rows = parse(get_csv(client, [("phenotype", phenotype.value)]
                                         + [("condition", i) for i in ALL_IDS]).text)
        for r in rows:
            for cid in ALL_IDS:
                mean, sd, n, status, flags = (r[columns.index(f"{cid} {p}")]
                                              for p in ("mean", "sd", "n", "status", "flags"))
                assert status in {"ok", "no growth", "no data"}
                if mean or sd:
                    assert status == "ok" and n
                if status == "ok" and phenotype is Phenotype.lag:
                    assert LAG_GREW_ONLY_NOTE in flags
                if n == "2":
                    assert WEAK_SD_NOTE in flags
                if n == "1":
                    assert "n = 1" in flags
            if r[columns.index("avg rank")]:
                assert re.fullmatch(r"\(\d+ of 29\)", r[columns.index("avg rank basis")])
            else:
                assert r[columns.index("avg rank basis")] == "no result (0 of 29)"
            note = r[columns.index("robustness note")]
            if r[columns.index("robustness r")]:
                assert re.match(r"\(\d of 3 replicates\)", note)
            else:
                assert note.startswith("undefined (")


def test_partial_replicates_and_undefined_reasons_are_text(client: TestClient):
    _, columns, rows = parse(get_csv(client, [("phenotype", "Yp")] + [("condition", i) for i in ALL_IDS]).text)
    notes = {r[columns.index("robustness note")] for r in rows}
    assert any(n.startswith("(3 of 3 replicates)") for n in notes)
    assert all("Excludes EtOH_45/EtOH_90" in n for n in notes)


# --- values equal the JSON ----------------------------------------------

SELECTIONS = [
    ("CDW", ["HMF_6"]),
    ("Yx", ["HMF_6", "Gal_2", "NaCl_80"]),
    ("lag", ["AcAcid_4.5", "EtOH_90", "Van_2", "Xyl_36"]),
    ("umax", ALL_IDS),
    ("Yp", ALL_IDS),
]


@pytest.mark.parametrize("phenotype,ids", SELECTIONS)
def test_csv_values_equal_json_exactly(client: TestClient, phenotype, ids):
    body = body_for(client, phenotype, ids)
    _, columns, rows = parse(get_csv(client, [("phenotype", phenotype)] + [("condition", i) for i in ids]).text)
    assert [r[0] for r in rows] == [s["strain"] for s in body["strains"]]

    def same(csv_value: str, json_value, as_int=False):
        if json_value is None:
            assert csv_value == ""
        else:
            assert (int(csv_value) if as_int else float(csv_value)) == json_value

    for r, s in zip(rows, body["strains"], strict=True):
        assert r[1] == s["strain_category"]
        for cid in ids:
            cell = s["cells"][cid]
            same(r[columns.index(f"{cid} mean")], cell["mean"])
            same(r[columns.index(f"{cid} sd")], cell["sd"])
            same(r[columns.index(f"{cid} n")], cell["n"], as_int=True)
        if len(ids) > 1:
            same(r[columns.index("avg rank")], s["avg_rank"])
            if s["avg_rank"] is not None:
                assert r[columns.index("avg rank basis")] == f"({s['n_ranked']} of {len(ids)})"
        if body["robustness"]["enabled"]:
            entry = s["robustness"]
            same(r[columns.index("robustness r")], entry["r"])
            if entry["r"] is not None:
                assert r[columns.index("robustness note")].startswith(
                    f"({entry['k']} of {entry['n_replicates']} replicates)"
                )
            else:
                assert r[columns.index("robustness note")].startswith(entry["undefined_text"])


def test_gap_values_equal_json_exactly(client: TestClient):
    for sugar, conc in (("glucose", 200), ("sucrose", 300.123456789), ("fructose", 65)):
        body = body_for(client, "CDW", ["HMF_6"], sugar_type=sugar, sugar_g_per_l=conc)
        header, _, _ = parse(get_csv(client, [("phenotype", "CDW"), ("condition", "HMF_6"),
                                              ("sugar_type", sugar), ("sugar_g_per_l", format_number(conc))]).text)
        assert float(header["sugar_g_per_l"][0][0]) == conc == body["gaps"]["sugar_g_per_l"]
        for name, value in header["gap_value"]:
            assert float(value) == body["gaps"][name]


# --- the shareable URL -------------------------------------------------

ROUND_TRIPS = [
    ("CDW", ["HMF_6"], Profile.none, ProcessInput()),
    ("lag", ["AcAcid_4.5", "Xyl_36", "NaCl_25"], Profile.lignocellulosic, ProcessInput()),
    ("Yp", ["Gal_2", "EtOH_45"], Profile.none,
     ProcessInput(sugar_type=SugarType.sucrose, sugar_g_per_l=300.123456789, process_temperature_c=-4.5)),
    ("umax", ["Glu_65", "Man_10"], Profile.lignocellulosic, ProcessInput(process_temperature_c=37.5)),
]


@pytest.mark.parametrize("phenotype,ids,profile,process", ROUND_TRIPS)
def test_url_round_trip_reproduces_every_input(client: TestClient, phenotype, ids, profile, process):
    query = view_query(Phenotype(phenotype), ids, profile, process)
    page = client.get("/?" + query)
    assert page.status_code == 200
    # The page's own link is the same view, rebuilt from the validated inputs.
    link = html.unescape(_found(re.search(r'id="share-link" href="([^"]*)"', page.text)).group(1))
    assert link == "?" + query
    again = client.get("/" + link).text
    assert again == page.text

    pairs = parse_qsl(query)
    assert [v for k, v in pairs if k == "condition"] == ids
    assert dict(pairs)["phenotype"] == phenotype
    assert dict(pairs).get("profile", "none") == profile.value
    selected = re.search(r'<option value="([^"]*)" selected>', page.text.split('id="phenotype"')[1])
    assert selected and selected.group(1) == phenotype
    for cid in ids:
        assert re.search(rf'value="{re.escape(cid)}" checked', page.text)
    assert len(re.findall(r" checked", page.text)) == len(ids)
    profile_select = page.text.split('id="profile"')[1].split("</select>")[0]
    assert f'value="{profile.value}" selected' in profile_select
    if process.sugar_type:
        assert f'value="{process.sugar_type.value}" selected' in page.text.split('id="sugar_type"')[1]
        assert f'value="{format_number(process.sugar_g_per_l)}"' in page.text
    if process.process_temperature_c is not None:
        assert f'id="process_temperature_c" name="process_temperature_c" type="number" step="any" value="{format_number(process.process_temperature_c)}"' in page.text
    assert not process.sugar_type or process.sugar_g_per_l == float(dict(pairs)["sugar_g_per_l"])


def test_csv_link_is_the_same_view_as_the_page(client: TestClient):
    page = client.get("/", params=RICH).text
    link = html.unescape(_found(re.search(r'id="csv-link" href="([^"]*)"', page)).group(1))
    assert link.startswith("comparison.csv?")
    assert client.get("/" + link).text == get_csv(client, RICH).text


def test_view_query_leaves_out_what_was_not_given():
    assert view_query(Phenotype.CDW, ["HMF_6"], Profile.none, ProcessInput()) == "phenotype=CDW&condition=HMF_6"


# --- unknown values are rejected, never dropped --------------------------

BAD_QUERIES = [
    ("phenotype=umax2&condition=HMF_6", "umax2"),
    ("phenotype=CDW&condition=HMF_6&condition=Nope_1", "Nope_1"),
    ("phenotype=CDW&condition=HMF_6&sugar_type=maltose&sugar_g_per_l=10", "Sugar type"),
    ("phenotype=CDW&condition=HMF_6&sugar_type=glucose&sugar_g_per_l=lots", "Sugar concentration"),
    ("phenotype=CDW&condition=HMF_6&sugar_g_per_l=10", "both a sugar type"),
    ("phenotype=CDW&condition=HMF_6&process_temperature_c=warm", "Process temperature"),
    ("phenotype=CDW&condtion=HMF_6&condition=HMF_6", "condtion"),
    ("phenotype=CDW&condition=HMF_6&colour=red", "colour"),
    ("phenotype=CDW&phenotype=Yx&condition=HMF_6", "phenotype"),
    ("phenotype=CDW&condition=HMF_6&profile=none&profile=lignocellulosic", "profile"),
    ("phenotype=CDW&condition=HMF_6&condition=HMF_6", "HMF_6"),
    ("phenotype=CDW&condition=HMF_6&sugar_type=glucose&sugar_type=sucrose&sugar_g_per_l=5", "sugar_type"),
    ("sugar_g_per_l=abc", "Choose a phenotype"),
    ("colour=red", "colour"),
]


@pytest.mark.parametrize("query,culprit", BAD_QUERIES)
def test_a_bad_url_is_rejected_by_the_page_and_the_csv(client: TestClient, query, culprit):
    page = client.get("/?" + query)
    assert page.status_code == 400
    assert culprit in html.unescape(page.text.split('id="comparison-error"')[1].split("</p>")[0])
    export = client.get("/comparison.csv?" + query)
    assert export.status_code == 400
    assert culprit in export.json()["detail"]


def test_a_csv_with_nothing_chosen_is_rejected(client: TestClient):
    response = client.get("/comparison.csv")
    assert response.status_code == 400
    assert "Choose a phenotype" in response.json()["detail"]
    assert client.get("/comparison.csv?phenotype=CDW").status_code == 400


def test_the_blank_form_and_an_empty_submit_still_work(client: TestClient):
    assert client.get("/").status_code == 200
    blank = "phenotype=&sugar_type=&sugar_g_per_l=&process_temperature_c=&profile=none"
    assert client.get("/?" + blank).status_code == 200


def test_query_problem_names_each_kind():
    assert query_problem([("phenotype", "CDW"), ("condition", "A"), ("condition", "B")]) is None
    assert "x" in _problem([("x", "1")])
    assert "phenotype" in _problem([("phenotype", "a"), ("phenotype", "b")])
    assert "A" in _problem([("condition", "A"), ("condition", "A")])


# --- nothing is written to disk -----------------------------------------


def test_the_csv_is_generated_per_request_and_never_written(client: TestClient, monkeypatch):
    writes = []
    real_open = builtins.open

    def spy_open(file, mode="r", *args, **kwargs):
        if any(m in str(mode) for m in "wax+"):
            writes.append(file)
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", spy_open)
    for name in ("write_text", "write_bytes"):
        monkeypatch.setattr(pathlib.Path, name, lambda self, *a, _n=name, **k: writes.append((_n, self)))
    first = get_csv(client, RICH).text
    second = get_csv(client, RICH).text
    assert first == second
    assert writes == []


# --- review fixes -------------------------------------------------------

REPO = pathlib.Path(__file__).resolve().parents[2]


def test_header_keys_in_data_md_are_the_keys_the_code_writes():
    source = (REPO / "strain_comparison" / "export.py").read_text(encoding="utf-8")
    emitted = re.findall(r'\["# (\w+)"', source)
    doc = (REPO / "docs" / "DATA.md").read_text(encoding="utf-8")
    line = next(l for l in doc.splitlines() if l.startswith("**Header keys (complete list"))
    documented = re.findall(r"`([a-z_]+)`", line)
    assert documented == list(dict.fromkeys(emitted))


def test_rich_and_single_condition_requests_emit_only_documented_keys(client: TestClient):
    doc = (REPO / "docs" / "DATA.md").read_text(encoding="utf-8")
    line = next(l for l in doc.splitlines() if l.startswith("**Header keys (complete list"))
    documented = set(re.findall(r"`([a-z_]+)`", line))
    seen = set()
    for params in (RICH, [("phenotype", "CDW"), ("condition", "HMF_6")]):
        header, _, _ = parse(get_csv(client, params).text)
        seen |= set(header)
    assert seen <= documented
    assert documented - seen == set(), "every documented key is reachable by one of these requests"


def test_json_rejects_a_repeated_condition_with_the_url_message(client: TestClient):
    response = client.post("/comparison", json={"phenotype": "CDW", "condition_ids": ["Gal_2", "HMF_6", "Gal_2"]})
    assert response.status_code == 422
    assert "Condition(s) given more than once: Gal_2." in response.text
    url = client.get("/comparison.csv?phenotype=CDW&condition=Gal_2&condition=HMF_6&condition=Gal_2")
    assert url.json()["detail"] == "Condition(s) given more than once: Gal_2."


def _single_condition_with(client: TestClient, status: str) -> tuple[str, str]:
    for phenotype in ("umax", "CDW", "Yx"):
        for cid in ALL_IDS:
            body = body_for(client, phenotype, [cid])
            if any(s["cells"][cid]["status"] == status for s in body["strains"]):
                return phenotype, cid
    raise AssertionError(f"no single condition has a {status} strain")


@pytest.mark.parametrize("status,label", [
    ("no_growth", "ranked last (no growth)"),
    ("no_data", "not ranked (no data)"),
])
def test_single_condition_csv_reads_like_the_page(client: TestClient, status, label):
    phenotype, cid = _single_condition_with(client, status)
    params = [("phenotype", phenotype), ("condition", cid)]
    header, columns, rows = parse(get_csv(client, params).text)
    page = client.get("/", params=params).text
    page_note = html.unescape(page.split('id="sort-note">')[1].split("</p>")[0])
    assert header["sort_note"] == [[page_note]]
    statuses = [r[columns.index(f"{cid} status")] for r in rows]
    assert label in statuses
    assert set(statuses) <= {"ok", "ranked last (no growth)", "not ranked (no data)"}
    page_labels = re.findall(r'class="cell-no-(?:growth|data)">([^<]*)<', page)
    assert sorted(s for s in statuses if s != "ok") == sorted(page_labels)
    # Strain order is the page's order too.
    page_strains = re.findall(r'data-column-key="strain">\s*(\S+) \(', page)
    assert [r[0] for r in rows] == page_strains


def test_several_conditions_keep_the_plain_status_words(client: TestClient):
    _, columns, rows = parse(get_csv(client, RICH).text)
    header, _, _ = parse(get_csv(client, RICH).text)
    assert "sort_note" not in header
    assert {r[columns.index("Gal_2 status")] for r in rows} <= {"ok", "no growth", "no data"}


def test_a_missing_r_entry_stops_the_export(client: TestClient, monkeypatch):
    from strain_comparison import data

    real = data.robustness

    def missing_one(*args, **kwargs):
        entries = real(*args, **kwargs)
        entries.pop(sorted(entries)[0])
        return entries

    monkeypatch.setattr(data, "robustness", missing_one)
    with pytest.raises(RuntimeError, match="has no R entry"):
        client.get("/comparison.csv", params=RICH)
