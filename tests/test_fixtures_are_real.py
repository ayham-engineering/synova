"""No test fixture is invented.

The project's rule is that no data is synthetic, and that the rule covers test data. It was once
broken here, quietly, by Engine 2's fixtures (genes called "Test gene one", a catalogue citing "Test
et al. 2025 Test Journal"), and nothing noticed. This test is what would have noticed.

Every fixture file in the repository must be registered with its class, its source and its licence:

* tests/engine2/fixtures/PROVENANCE.json, written by tests/engine2/build_fixtures.py, registers each
  file there by path;
* tests/strains/fixtures/trivellin_robustness_upstream.provenance.json registers the Strain fixtures;
* the two example files offered to visitors in shell/static/examples must be byte-for-byte copies of
  registered Engine 2 fixtures.

A fixture is real, or real with exactly one named defect that its entry describes and whose base file
exists. Nothing else is allowed, and a fixture that is not registered fails the suite.
"""

from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

from tests.engine2.real_fixtures import FIXTURE_CLASSES, REAL_WITH_DEFECT

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENGINE2_PROVENANCE = ROOT / "tests/engine2/fixtures/PROVENANCE.json"
STRAINS_PROVENANCE = ROOT / "tests/strains/fixtures/trivellin_robustness_upstream.provenance.json"
ENGINE1_PROVENANCE = ROOT / "tests/engine1/fixtures/PROVENANCE.json"
LABDATA_PROVENANCE = ROOT / "tests/labdata/fixtures/PROVENANCE.json"
EXAMPLES = ROOT / "shell/static/examples"

ALLOWED_CLASSES = set(FIXTURE_CLASSES)

# Strings that only the old invented fixtures contained. None may reappear in a fixture or a test.
INVENTED_MARKERS = (
    "YFIX",
    "Test et al.",
    "NOT_A_REAL_ID",
    "10.1000/test",
    "Synthetic fixture",
    "Test gene one",
    "a synthetic test file",
)


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _engine2_entries() -> dict[str, dict]:
    return json.loads(ENGINE2_PROVENANCE.read_text(encoding="utf-8"))["files"]


def _fixture_files() -> list[pathlib.Path]:
    """Every data fixture; the upstream licence notices kept beside them are not data."""
    found = []
    for fixtures in sorted(ROOT.glob("tests/*/fixtures")):
        found += [p for p in sorted(fixtures.rglob("*")) if p.is_file() and "__pycache__" not in p.parts and not p.name.startswith("LICENSE-")]
    return found


def test_every_fixture_file_is_registered_and_nothing_registered_is_missing() -> None:
    registered = {str(ROOT / relative) for relative in _engine2_entries()}
    strains = json.loads(STRAINS_PROVENANCE.read_text(encoding="utf-8"))
    registered |= {str(STRAINS_PROVENANCE.parent / name) for name in strains["files"]}
    engine1 = json.loads(ENGINE1_PROVENANCE.read_text(encoding="utf-8"))
    registered |= {str(ENGINE1_PROVENANCE.parent / name) for name in engine1["files"]}
    labdata = json.loads(LABDATA_PROVENANCE.read_text(encoding="utf-8"))
    registered |= {str(LABDATA_PROVENANCE.parent / name) for name in labdata["files"]}
    registered |= {str(ENGINE2_PROVENANCE), str(STRAINS_PROVENANCE), str(ENGINE1_PROVENANCE), str(LABDATA_PROVENANCE)}

    present = {str(p) for p in _fixture_files()}

    assert present == registered, {
        "not registered": sorted(present - registered),
        "registered but missing": sorted(registered - present),
    }


@pytest.mark.parametrize("relative", sorted(_engine2_entries()))
def test_each_engine2_fixture_states_its_class_source_and_licence_and_matches_its_checksum(
    relative: str,
) -> None:
    entry = _engine2_entries()[relative]
    path = ROOT / relative

    assert entry["class"] in ALLOWED_CLASSES, entry["class"]
    assert entry["source"].strip() and entry["licence"].strip()
    assert entry["sha256"] == _sha256(path), f"{relative} no longer matches the build script's output"
    if entry["class"] == REAL_WITH_DEFECT:
        assert entry["defect"].strip()
        assert (ROOT / entry["based_on"]).is_file(), entry["based_on"]
        assert entry["based_on"] in _engine2_entries(), "a defect fixture is built on a registered real fixture"
        assert _engine2_entries()[entry["based_on"]]["class"] != REAL_WITH_DEFECT, (
            "a fixture has one defect, not two"
        )


def test_the_strain_fixtures_state_their_class_source_and_licence_and_match_their_checksums() -> None:
    record = json.loads(STRAINS_PROVENANCE.read_text(encoding="utf-8"))

    assert record["class"].startswith("real")
    assert record["source"].strip() and record["licence"].strip()
    for name, entry in record["files"].items():
        assert entry["sha256"] == _sha256(STRAINS_PROVENANCE.parent / name), name


def test_the_engine1_fixture_states_its_class_source_and_licence_and_matches_its_checksum() -> None:
    record = json.loads(ENGINE1_PROVENANCE.read_text(encoding="utf-8"))

    assert record["class"].startswith("real")
    assert record["source"].strip() and record["licence"].strip()
    for name, entry in record["files"].items():
        assert entry["sha256"] == _sha256(ENGINE1_PROVENANCE.parent / name), name
        if "class" in entry:  # a file from another source states its own class, source and licence
            assert entry["class"].startswith("real") and entry["source"].strip() and entry["licence"].strip(), name


def test_the_labdata_fixtures_state_their_class_source_and_licence_and_match_their_checksums() -> None:
    record = json.loads(LABDATA_PROVENANCE.read_text(encoding="utf-8"))

    assert record["class"].startswith("real")
    assert record["source"].strip() and record["licence"].strip()
    assert (LABDATA_PROVENANCE.parent / "LICENSE-Trivellin").is_file()
    for name, entry in record["files"].items():
        assert entry["sha256"] == _sha256(LABDATA_PROVENANCE.parent / name), name


def test_the_examples_offered_to_visitors_are_registered_real_fixtures() -> None:
    entries = _engine2_entries()
    by_hash = {entry["sha256"]: relative for relative, entry in entries.items()}

    offered = [p for p in sorted(EXAMPLES.iterdir()) if p.is_file()]
    assert len(offered) == 2
    for example in offered:
        relative = by_hash[_sha256(example)]  # KeyError here means an example is not a registered fixture
        assert entries[relative]["class"] in ALLOWED_CLASSES
        assert not entries[relative]["class"].endswith("defect"), "an example must not carry a defect"


def test_no_fixture_contains_a_marker_of_the_old_invented_data() -> None:
    offenders = []
    for path in _fixture_files() + sorted(EXAMPLES.iterdir()):
        if path.suffix in {".png", ".json"} and path.name != "PROVENANCE.json":
            continue
        if path.name in {"PROVENANCE.json"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        offenders += [(path.name, marker) for marker in INVENTED_MARKERS if marker in text]
    assert offenders == []


def test_no_test_module_names_a_marker_of_the_old_invented_data() -> None:
    this_file = pathlib.Path(__file__).resolve()
    offenders = []
    for path in sorted(ROOT.glob("tests/**/*.py")):
        if path.resolve() == this_file:
            continue
        text = path.read_text(encoding="utf-8")
        offenders += [(str(path.relative_to(ROOT)), marker) for marker in INVENTED_MARKERS if marker in text]
    assert offenders == []


def test_the_product_no_longer_calls_its_examples_synthetic() -> None:
    for template in (ROOT / "engine2/templates").glob("*.html"):
        text = template.read_text(encoding="utf-8")
        assert "synthetic" not in text.lower(), template.name
