"""Off-target scan of a primer against every coding sequence, and the pinned reference's installation and checksum.

Data: the real Ensembl records and the team's real primers committed in tests/labdata/fixtures (see PROVENANCE.json there; Ensembl Genomes Fungi
release 63, R64-1-1, "imposes no restrictions on access to, or use of, the data provided"). The scan is checked against a slow, plain
implementation written in this file, so the two agree on real data without sharing code. The one test marked `network` downloads the full
Ensembl file (about 4 MB) and checks its SHA-256 against the pinned value; run it with `pytest -m network` (or `make reference-check`).
"""

from __future__ import annotations

import csv
import hashlib
import urllib.request
from pathlib import Path

import pytest

from labdata.sequence import reference as ref
from labdata.sequence.fasta import IUPAC, reverse_complement
from labdata.sequence.offtarget import MAX_HITS, Corpus

FIXTURES = Path(__file__).parent / "fixtures"
RECORDS = ref.load_reference(FIXTURES / "ensembl_r64_cds_subset.fa")
CORPUS = Corpus(RECORDS)
PRIMERS = list(csv.DictReader((FIXTURES / "team_qpcr_primers.csv").open(encoding="utf-8")))


def brute_force(primer: str, max_mismatches: int) -> set[tuple[str, str, int, int]]:
    """Every (gene, orientation, 1-based start, mismatches) with at most `max_mismatches`, by comparing base by base."""
    found = set()
    for orientation, pattern in (("same", primer), ("opposite", reverse_complement(primer))):
        for r in RECORDS:
            for start in range(len(r.cds) - len(pattern) + 1):
                bad = sum(1 for code, base in zip(pattern, r.cds[start : start + len(pattern)]) if base not in IUPAC[code])
                if bad <= max_mismatches:
                    found.add((r.systematic, orientation, start + 1, bad))
    return found


@pytest.mark.parametrize("row", PRIMERS, ids=[p["gene"] + "-" + d for p in PRIMERS for d in ("f",)])
def test_the_scan_finds_exactly_the_sites_a_base_by_base_comparison_finds(row: dict[str, str]) -> None:
    for primer in (row["forward"], row["reverse"]):
        scan = CORPUS.scan(primer, 3)
        got = {(h.systematic, h.orientation, h.site_start, h.mismatches) for h in scan.hits}
        assert got == brute_force(primer, 3), (row["gene"], primer)


def test_every_primer_has_a_perfect_site_in_its_own_gene_and_the_hit_list_is_sorted_best_first() -> None:
    for row in PRIMERS:
        target = next(r for r in RECORDS if r.symbol == row["gene"])
        for primer, orientation in ((row["forward"], "same"), (row["reverse"], "opposite")):
            scan = CORPUS.scan(primer, 2)
            perfect = [h for h in scan.hits if h.mismatches == 0 and h.systematic == target.systematic]
            assert perfect and perfect[0].orientation == orientation, row["gene"]
            assert [h.mismatches for h in scan.hits] == sorted(h.mismatches for h in scan.hits)


def test_the_hxt7_primers_also_bind_its_near_identical_relative_hxt6_which_the_teams_own_note_warns_of() -> None:
    row = next(p for p in PRIMERS if p["gene"] == "HXT7")
    assert "HXT6 and HXT7 are nearly identical" in row["note"]
    hxt6 = next(r for r in RECORDS if r.symbol == "HXT6")
    hits = [h for p in (row["forward"], row["reverse"]) for h in CORPUS.scan(p, 3).hits if h.systematic == hxt6.systematic]
    assert hits, "at least one HXT7 primer has a site in HXT6 within three mismatches"
    assert min(h.mismatches for h in hits) <= 3


def test_a_mismatch_among_the_last_five_bases_from_the_3_prime_end_is_reported_apart() -> None:
    row = next(p for p in PRIMERS if p["gene"] == "HXT7")
    hits = [h for p in (row["forward"], row["reverse"]) for h in CORPUS.scan(p, 4).hits if h.mismatches]
    assert hits
    for h in hits:
        assert h.critical_3prime == any(d <= 5 for d in h.from_three_prime)
        assert len(h.from_three_prime) == h.mismatches and all(1 <= d <= 30 for d in h.from_three_prime)


def test_a_stretch_that_runs_across_the_end_of_one_sequence_into_the_next_is_not_a_site() -> None:
    a, b = RECORDS[0], RECORDS[1]
    primer = a.cds[-10:] + b.cds[:10]
    assert not any(h.mismatches == 0 for h in CORPUS.scan(primer, 0).hits)


def test_the_hit_list_is_capped_and_says_so() -> None:
    scan = CORPUS.scan("N" * 20, 0)
    assert len(scan.hits) == MAX_HITS and scan.truncated


# ------------------------------------------------------------------ the pinned reference


def test_without_the_reference_the_message_says_how_to_install_it(tmp_path: Path) -> None:
    with pytest.raises(ref.ReferenceMissing, match="make reference"):
        ref.load_reference(tmp_path / "absent.fa.gz")


def test_a_file_that_is_not_the_pinned_release_is_refused_with_what_to_do(tmp_path: Path) -> None:
    bad = tmp_path / ref.FILE_NAME
    import gzip

    with gzip.open(bad, "wt") as handle:
        handle.write(">YAL001C_mRNA cds chromosome:R64-1-1:I:1:6:1 gene:YAL001C\nATGTAA\n")
    with pytest.raises(ref.ReferenceCorrupt, match="Delete it and run `make reference` again"):
        ref.load_reference(bad)
    assert ref.sha256_of(bad) != ref.SHA256


def test_ensembl_headers_are_read_into_gene_symbol_position_and_whether_the_gene_has_an_intron() -> None:
    adh1 = next(r for r in RECORDS if r.symbol == "ADH1")
    assert (adh1.systematic, adh1.chromosome, adh1.start, adh1.end, adh1.strand) == ("YOL086C", "XV", 159548, 160594, -1)
    assert adh1.intronless and adh1.end - adh1.start + 1 == len(adh1.cds)
    spliced = ref.parse_cds_fasta(">YAL001C_mRNA cds chromosome:R64-1-1:I:1:100:1 gene:YAL001C gene_symbol:X\nATGAAATAA\n")[0]
    assert not spliced.intronless
    with pytest.raises(ref.ReferenceCorrupt, match="not in Ensembl's format"):
        ref.parse_cds_fasta(">not an ensembl header\nATG\n")


def test_the_pinned_values_are_the_ones_the_prototype_recorded() -> None:
    assert ref.SHA256 == "159651a0141d5302c0541c33651fce5c067a47731eabc0955911a6fedd5d296d"
    assert ref.URL.startswith("https://") and "release-63" in ref.URL and ref.URL.endswith(ref.FILE_NAME)


@pytest.mark.network
def test_the_full_ensembl_file_matches_the_pinned_checksum() -> None:
    with urllib.request.urlopen(ref.URL, timeout=120) as response:  # noqa: S310
        data = response.read()
    assert hashlib.sha256(data).hexdigest() == ref.SHA256
