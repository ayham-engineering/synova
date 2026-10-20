"""The primer and sequence check through the shell's HTTP surface.

Data: the real Ensembl records and the team's real primers in tests/labdata/fixtures (see PROVENANCE.json there). The page is pointed at the
committed subset through LABDATA_REFERENCE_PATH, so these tests need no download; the isolate files are real genes with one named planted
defect (a stop codon at the tenth codon of ADH1, or a base changed at a primer's 3' end).
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).parent / "fixtures"
SUBSET = FIXTURES / "ensembl_r64_cds_subset.fa"
PRIMER_ROWS = list(csv.DictReader((FIXTURES / "team_qpcr_primers.csv").open(encoding="utf-8")))


def _cds(symbol: str) -> str:
    text = SUBSET.read_text(encoding="ascii")
    block = next(b for b in text.split(">") if f"gene_symbol:{symbol} " in b)
    return "".join(block.splitlines()[1:])


def _primers(*genes: str) -> str:
    return "gene,forward,reverse\n" + "\n".join(f"{p['gene']},{p['forward']},{p['reverse']}" for p in PRIMER_ROWS if p["gene"] in genes) + "\n"


def _text(html: str) -> str:
    plain = re.sub(r"<[^>]+>", " ", html)
    for entity, char in (("&nbsp;", " "), ("&rsquo;", "’"), ("&amp;", "&"), ("&#39;", "'"), ("&#34;", '"'), ("&prime;", "′")):
        plain = plain.replace(entity, char)
    return re.sub(r"\s+", " ", plain)


@pytest.fixture(autouse=True)
def _subset_reference(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LABDATA_REFERENCE_PATH", str(SUBSET))


def _post(client: TestClient, primers: str = "", genes: str = "", limit: str = "3", fasta: str | None = None, path: str = "/lab-data/sequences"):
    files = {"file": ("isolate.fa", fasta.encode(), "text/plain")} if fasta is not None else None
    return client.post(path, data={"genes": genes, "primers": primers, "max_mismatches": limit}, files=files)


def test_the_page_states_the_reference_and_what_it_does_not_search(client: TestClient) -> None:
    text = _text(client.get("/lab-data/").text)
    assert "Reference installed" in text and "37 genes" in text and "Ensembl Genomes Fungi release 63" in text
    assert "Only coding sequence" in text and "is searched" in text and "never change a prediction" in text


def test_without_the_reference_the_page_says_it_is_not_installed_and_how_to_install_it(client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LABDATA_REFERENCE_PATH", str(tmp_path / "absent.fa.gz"))
    page = client.get("/lab-data/")
    assert "Reference not installed" in _text(page.text) and "make reference" in _text(page.text)
    response = _post(client, _primers("ADH1"))
    assert response.status_code == 200 and "not installed" in _text(response.text) and "make reference" in _text(response.text)
    assert 'id="sequence-result"' not in response.text


def test_primers_are_checked_against_their_gene_and_every_coding_sequence(client: TestClient) -> None:
    response = _post(client, _primers("HXT7", "ADH1"))
    text = _text(response.text)
    assert response.status_code == 200 and 'id="sequence-primers"' in response.text
    assert "4 primers were compared with 37 coding sequences, allowing up to 3 mismatches" in text
    assert "HXT7 (YDR342C)" in text and "binds with no mismatch" in text
    assert "Other sites for the" in text and "HXT6" in text, "HXT7's primers also bind its relative HXT6"
    assert "Distance of each mismatch from the 3′ end" in text and "within five bases of the 3′ end" in text
    assert "no number of mismatches separates a real problem from a harmless one" in text


def test_the_mismatch_limit_has_no_default_and_a_bad_input_is_refused_in_a_sentence(client: TestClient) -> None:
    empty = _post(client, _primers("ADH1"), limit="")
    assert empty.status_code == 400 and "there is no built-in value" in _text(empty.text)
    assert _post(client, _primers("ADH1"), limit="9").status_code == 400
    bad = _post(client, "ADH1,ACGT,ACGTACGTACGTACGT")  # a synthetic negative control: too short to be a primer
    assert bad.status_code == 400 and "must be 10 to 60 letters" in _text(bad.text)
    two = _post(client, "ADH1," + PRIMER_ROWS[3]["forward"])
    assert two.status_code == 400 and "needs three" in _text(two.text)
    unknown = _post(client, f"NOPE1,{PRIMER_ROWS[3]['forward']},{PRIMER_ROWS[3]['reverse']}")  # a gene name that does not exist, on purpose
    assert unknown.status_code == 400 and 'NOPE1' in _text(unknown.text) and 'is not in the Ensembl reference' in _text(unknown.text)
    assert _post(client, "").status_code == 400


def test_any_gene_and_any_primer_list_can_be_used_not_only_the_teams(client: TestClient) -> None:
    """The team's own PDC1 pair, deliberately entered against its paralogue PDC5 (one named defect: the pair was not designed for PDC5), asks
    whether it would also work there; the gene list names PDC5 once by its common name and once by its systematic name."""
    row = next(p for p in PRIMER_ROWS if p["gene"] == "PDC1")
    response = _post(client, f"PDC5,{row['forward']},{row['reverse']}\n", genes="PDC5, YLR134W")
    assert response.status_code == 200 and "PDC5 (YLR134W)" in _text(response.text)


def test_an_isolate_with_a_planted_stop_codon_is_reported_as_loss_of_function_with_the_primer_verdicts(client: TestClient) -> None:
    adh1 = _cds("ADH1")
    broken = adh1[:27] + "TAA" + adh1[30:]
    response = _post(client, _primers("ADH1"), fasta=f">ADH1 isolate\n{broken}\n")
    text = _text(response.text)
    assert response.status_code == 200 and 'id="isolate-ADH1"' in response.text
    assert "premature stop" in text and "likely not functional" in text
    assert "ADH1 (YOL086C)" in text and "Found by its name in the FASTA header" in text
    assert "substitution" in text and "forward primer for ADH1 binds with no mismatch" in text


def test_a_primer_site_changed_at_its_3_prime_end_in_the_isolate_raises_the_primer_warning(client: TestClient) -> None:
    ald6 = _cds("ALD6")
    forward = next(p["forward"] for p in PRIMER_ROWS if p["gene"] == "ALD6")
    site = ald6.index(forward) + len(forward) - 1
    mutated = ald6[:site] + ("C" if ald6[site] == "A" else "A") + ald6[site + 1 :]
    text = _text(_post(client, _primers("ALD6"), fasta=f">ALD6\n{mutated}\n").text)
    assert "mismatch near its 3′ end that may stop extension" in text and "within five bases of its 3′ end" in text.replace("5′", "3′") or "within five bases" in text


def test_a_paralogue_seen_through_its_relative_is_not_reported_as_a_second_gene(client: TestClient) -> None:
    flank = _cds("MKT1")[:600]
    contig = f">chr isolate assembly\n{flank}{_cds('ADH1')}{flank}\n"
    adh1 = next(p for p in PRIMER_ROWS if p["gene"] == "ADH1")  # ADH1's real pair, entered again against ADH2 (one named defect)
    response = _post(client, _primers("ADH1") + f"ADH2,{adh1['forward']},{adh1['reverse']}\n", genes="ADH1, ADH2", fasta=contig)
    text = _text(response.text)
    assert response.status_code == 200 and 'id="isolate-ADH1"' in response.text
    assert 'id="isolate-ADH2"' not in response.text and "was not reported as a second gene" in text


def test_a_protein_file_and_an_unreadable_file_are_set_aside_in_words(client: TestClient) -> None:
    protein = _text(_post(client, _primers("ADH1"), fasta=">p\nMKWVTFISLLFLFSSAYSRGVFRRDTHKSEIAHRFKDLGEEHFKGLVLIAFSQ\n").text)
    assert "not a nucleotide sequence" in protein and "No gene of your list was found" in protein
    bad = client.post("/lab-data/sequences", data={"primers": _primers("ADH1"), "max_mismatches": "2"}, files={"file": ("x.fa", b"\xff\xfe", "text/plain")})
    assert bad.status_code == 400 and "not plain text in UTF-8" in _text(bad.text)


def test_sequence_results_change_nothing_in_engine_1(client: TestClient) -> None:
    def stable(html: str) -> str:
        return re.sub(r"explain-\d+", "explain-N", html)

    before = stable(client.get("/engine1/").text)
    _post(client, _primers("ADH1"), fasta=f">ADH1\n{_cds('ADH1')}\n")
    assert stable(client.get("/engine1/").text) == before
