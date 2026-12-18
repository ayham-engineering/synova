"""The primer and isolate-sequence tool with the reference genome not installed.

A fresh clone has no `Data/reference/`, because `make reference` downloads it. The
tool must not error. Everything that needs the genome - whether a primer binds its
own gene, where else it could bind, and the comparison of an isolate with the
reference genes - is switched off and said to be switched off, naming
`make reference`. What does not need the genome - reading the primer list and the
mismatch limit, and reporting each primer as given - still works, so a mistake in
the list is still found.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest
import httpx
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).parent / "fixtures"
PRIMER_ROWS = list(csv.DictReader((FIXTURES / "team_qpcr_primers.csv").open(encoding="utf-8")))


def _text(html: str) -> str:
    plain = re.sub(r"<[^>]+>", " ", html)
    for entity, char in (("&nbsp;", " "), ("&rsquo;", "’"), ("&amp;", "&"), ("&#39;", "'"), ("&#34;", '"'), ("&prime;", "′")):
        plain = plain.replace(entity, char)
    return re.sub(r"\s+", " ", plain)


def _primers(*genes: str) -> str:
    return "gene,forward,reverse\n" + "\n".join(
        f"{p['gene']},{p['forward']},{p['reverse']}" for p in PRIMER_ROWS if p["gene"] in genes
    ) + "\n"


@pytest.fixture(autouse=True)
def _no_reference(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LABDATA_REFERENCE_PATH", str(tmp_path / "absent.fa.gz"))


def _post(client: TestClient, primers: str, limit: str = "3") -> httpx.Response:
    return client.post(
        "/lab-data/sequences", data={"genes": "", "primers": primers, "max_mismatches": limit}
    )


def test_a_mistake_in_the_primer_list_is_still_found(client: TestClient) -> None:
    response = _post(client, "ADH1,GCTTCTGACAAGATTATTAAG\n")

    assert response.status_code == 400
    assert "needs three" in _text(response.text)


def test_a_mismatch_limit_outside_the_range_is_still_refused(client: TestClient) -> None:
    response = _post(client, _primers("ADH1"), limit="nine")

    assert response.status_code == 400
    assert "whole number from 0 to 6" in _text(response.text)


def test_a_valid_list_is_read_back_and_the_genome_checks_are_said_to_be_off(
    client: TestClient,
) -> None:
    response = _post(client, _primers("ADH1"))
    text = _text(response.text)

    assert response.status_code == 200
    assert "make reference" in text
    # The checks that need the genome are named as not done, not silently absent.
    assert "could not be checked" in text
    # The primer list itself was read, so the user can see what the tool took in.
    assert "ADH1" in text
    assert "2 primers were read" in text
