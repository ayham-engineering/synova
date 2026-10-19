"""The defect fixtures catch the faults they exist for.

A defect fixture is real data with one named change, built for a case that the real files do not
contain. It earns its place only if a broken engine behaves visibly differently on it. These tests
break the engine on purpose, in the way each fixture was designed to expose, and check that the
fault shows. The correct behaviour on the same fixtures is checked in test_layers_stub.py, so
together the two files show that each fixture separates a working engine from a broken one.

Data: real rows from Schurch et al. (2016), doi:10.1261/rna.053959.115 (counts: MIT repository,
article CC BY 4.0), with the defects recorded in fixtures/PROVENANCE.json.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from engine2 import annotation, layers
from tests.engine2.real_fixtures import (
    DDR2,
    DEFECT_CATALOGUE_SECONDARY_STATUS,
    DEFECT_GAF_ALIAS_COLLISION,
    DEFECT_GAF_NOT_QUALIFIER,
    HSP12,
    UNNAMED,
    de_row,
    layers_payload,
)


@pytest.fixture(autouse=True)
def _no_cached_reference_data() -> Iterator[None]:
    """The reference loaders cache by path, so a fault must neither read a result cached by a correct
    run nor leave its own result behind."""
    for loader in (annotation.load_gaf, annotation.load_catalog, annotation.load_r64):
        loader.cache_clear()
    yield
    for loader in (annotation.load_gaf, annotation.load_catalog, annotation.load_r64):
        loader.cache_clear()


def _only_row(client: Any, gene: str) -> dict[str, Any]:
    response = client.post("/layers", json=layers_payload([de_row(gene)]))
    assert response.status_code == 200
    return response.json()["rows"][0]


def test_an_indexer_that_trusts_the_first_name_in_an_ambiguous_row_is_caught(client, monkeypatch):
    def trusts_the_first_name(synonyms: list[str]) -> str | None:
        return next((s for s in synonyms if annotation._SYSTEMATIC_NAME_RE.match(s)), None)

    monkeypatch.setenv("ENGINE2_GAF_PATH", str(DEFECT_GAF_ALIAS_COLLISION))
    monkeypatch.setattr(annotation, "_systematic_name_from_synonyms", trusts_the_first_name)

    row = _only_row(client, DDR2)

    # The fault credits DDR2 with a checked term from a row it must not be joined on.
    assert [m["go_id"] for m in row["go_matches"]] == ["GO:0006970"]


def test_a_matcher_that_ignores_the_not_qualifier_is_caught(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_GAF_PATH", str(DEFECT_GAF_NOT_QUALIFIER))
    monkeypatch.setattr(layers, "is_negating_qualifier", lambda qualifier: False)

    row = _only_row(client, HSP12)

    # The fault counts a negated annotation as a match.
    assert [m["go_id"] for m in row["go_matches"]] == ["GO:0006970"]


def test_a_catalogue_reader_that_calls_every_entry_primary_is_caught(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_CATALOG_PATH", str(DEFECT_CATALOGUE_SECONDARY_STATUS))
    monkeypatch.setattr(annotation, "_parse_status", lambda source_type: annotation.CatalogStatus.PRIMARY)

    row = _only_row(client, UNNAMED)

    # The fault hides that the entry is secondary and not independently verified.
    assert row["catalog_hit"]["status"] == "primary"
