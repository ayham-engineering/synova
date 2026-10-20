"""Sequence tools: FASTA, alignment, variants, protein consequence, primers, gene finding and the isolate check, on real Ensembl records.

Ported from the regression tests of synova-v7, the team's browser prototype (packages/core/test/sequence.test.ts, Apache-2.0, iGEM Team
Al-Nahrain-IRAQ 2026), and extended with tests for each case the prototype's own changelog describes as a bug fixed before handover.

Data. Every gene is a real record of Ensembl Genomes Fungi release 63 (R64-1-1), copied unmodified into
tests/labdata/fixtures/ensembl_r64_cds_subset.fa (Ensembl "imposes no restrictions on access to, or use of, the data provided"; see that
folder's PROVENANCE.json); the primers are the team's own list (tests/labdata/fixtures/team_qpcr_primers.csv). The prototype's toy gene and
its invented flanking sequence are replaced: a "mutant" here is a real gene with ONE named defect planted in it by the test (a single base,
codon or block changed, as each test says), and a flank is the real coding sequence of an unrelated gene (MKT1 and TFC1), so nothing in these
tests is invented gene sequence; the only invented strings are the planted change itself and a few labelled negative controls and parser inputs (a primer of one repeated base, short FASTA texts, a protein sentence).
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from labdata.sequence.align import align
from labdata.sequence.check import ReferenceGene, ReferencePrimer, check_isolate
from labdata.sequence.fasta import detect_alphabet, iupac_matches, parse_fasta, reverse_complement
from labdata.sequence.genome import ReferenceGeneInput, find_genes_in_assembly, trim_to_orf
from labdata.sequence.primers import check_primer
from labdata.sequence.reference import load_reference
from labdata.sequence.variants import GENETIC_CODE, call_variants, molecular_weight, protein_consequence, translate

FIXTURES = Path(__file__).parent / "fixtures"
RECORDS = load_reference(FIXTURES / "ensembl_r64_cds_subset.fa")
BY_SYMBOL = {r.symbol: r for r in RECORDS}
GENES = [ReferenceGene(r.symbol, r.systematic, r.cds, r.intronless) for r in RECORDS]
PRIMER_ROWS = list(csv.DictReader((FIXTURES / "team_qpcr_primers.csv").open(encoding="utf-8")))
PRIMERS = [ReferencePrimer(p["gene"], p["forward"], p["reverse"]) for p in PRIMER_ROWS]


def cds(symbol: str) -> str:
    return BY_SYMBOL[symbol].cds


def replace(seq: str, start: int, old: str, new: str) -> str:
    assert seq[start : start + len(old)] == old, (seq[start : start + len(old)], old)
    return seq[:start] + new + seq[start + len(old) :]


def other_base(base: str) -> str:
    return "C" if base == "A" else "A"


# FLANK: real coding sequence of two unrelated genes, standing in for untranslated or intergenic DNA around a gene.
FLANK = cds("MKT1") + cds("TFC1")


# ---------------------------------------------------------------- the committed reference data


def test_the_subset_holds_the_panel_and_the_paralogue_families_each_gene_once() -> None:
    names = [r.symbol for r in RECORDS]
    assert len(names) == len(set(names)) == 37
    for panel in ("GPD1", "GPD2", "SSK1", "ADH1", "PDC1", "HXT1", "HXT7", "ALD6", "ALG9", "TAF10", "UBC6"):
        assert panel in BY_SYMBOL
    for family in (("PDC5", "PDC6"), ("ADH2", "ADH3", "ADH4", "ADH5"), ("ALD2", "ALD3", "ALD4", "ALD5"), ("HXT6", "HXT2", "HXT3", "HXT4", "HXT5", "HXT8", "HXT9", "HXT10", "HXT11", "HXT13", "HXT14", "HXT15", "HXT16", "HXT17")):
        for gene in family:
            assert gene in BY_SYMBOL, gene


def test_every_record_is_a_whole_coding_sequence_that_reads_as_a_protein() -> None:
    for r in RECORDS:
        t = translate(r.cds)
        assert len(r.cds) % 3 == 0 and set(r.cds) <= set("ACGT"), r.symbol
        assert r.systematic.startswith("Y") and r.strand in (1, -1), r.symbol
        assert t.starts_with_met and t.ends_with_stop and t.unknown_codons == 0, r.symbol
        assert r.intronless, f"{r.symbol} must be contiguous for the assembly search"


def test_the_subset_is_the_pinned_ensembl_records_unmodified() -> None:
    import hashlib
    import json

    record = json.loads((FIXTURES / "PROVENANCE.json").read_text(encoding="utf-8"))
    entry = record["files"]["ensembl_r64_cds_subset.fa"]
    assert entry["sha256"] == hashlib.sha256((FIXTURES / "ensembl_r64_cds_subset.fa").read_bytes()).hexdigest()
    assert entry["full_file_sha256"] == "159651a0141d5302c0541c33651fce5c067a47731eabc0955911a6fedd5d296d"


def test_both_primers_of_every_team_pair_bind_one_place_in_their_own_gene_and_give_a_usable_amplicon() -> None:
    assert len(PRIMER_ROWS) == 12
    for p in PRIMER_ROWS:
        g = cds(p["gene"])
        a = align(g, g)
        f = check_primer(p["gene"], "forward", p["forward"], g, g, a)
        r = check_primer(p["gene"], "reverse", p["reverse"], g, g, a)
        assert f.verdict == "ok" and r.verdict == "ok", p["gene"]
        assert f.site_start is not None and r.site_start is not None
        assert 60 < r.site_start + len(p["reverse"]) - f.site_start < 300, p["gene"]
    gpd1 = cds("GPD1")
    row = next(p for p in PRIMER_ROWS if p["gene"] == "GPD1")
    fwd_site = check_primer("GPD1", "forward", row["forward"], gpd1, gpd1, align(gpd1, gpd1)).site_start
    rev_site = check_primer("GPD1", "reverse", row["reverse"], gpd1, gpd1, align(gpd1, gpd1)).site_start
    assert fwd_site is not None and rev_site is not None and rev_site + len(row["reverse"]) - fwd_site == 91, "the GPD1 source states an amplicon of 91 bp"


def test_a_pair_with_no_published_source_is_marked_designed_here() -> None:
    for p in PRIMER_ROWS:
        if not p["source"]:
            assert p["status"] == "designed_here", p["gene"]
        else:
            assert p["doi"], p["gene"]


# ---------------------------------------------------------------- FASTA and the genetic code


def test_fasta_reads_several_records_and_strips_whitespace_digits_and_line_numbers() -> None:
    r = parse_fasta(">GPD1 some text\nACGT acgt\n  1 TTTT\n>second\nGGGG\n")
    assert [x.id for x in r] == ["GPD1", "second"] and r[0].seq == "ACGTACGTTTTT" and r[1].seq == "GGGG"
    assert parse_fasta("acgtACGT")[0].seq == "ACGTACGT"


def test_alphabet_detection_and_reverse_complement_including_degenerate_codes() -> None:
    assert detect_alphabet("ACGTACGTAC") == "dna" and detect_alphabet("MKWVTFISLL") == "protein" and detect_alphabet("") == "unknown"
    assert reverse_complement("ATGC") == "GCAT" and reverse_complement("W") == "W" and reverse_complement("R") == "Y"
    assert iupac_matches("W", "A") and iupac_matches("W", "T") and not iupac_matches("W", "C")


def test_the_genetic_code_has_64_codons_with_the_standard_assignments() -> None:
    assert len(GENETIC_CODE) == 64
    for codon, aa in (("ATG", "M"), ("TGG", "W"), ("TAA", "*"), ("TAG", "*"), ("TGA", "*"), ("TTT", "F"), ("GGG", "G")):
        assert GENETIC_CODE[codon] == aa


def test_translation_of_the_start_of_a_real_gene_matches_the_genetic_code_by_hand() -> None:
    """ADH1's first eight codons are ATG TCT ATC CCA GAA ACT CAA AAA: M S I P E T Q K."""
    adh1 = cds("ADH1")
    assert adh1[:24] == "ATGTCTATCCCAGAAACTCAAAAA"
    t = translate(adh1)
    assert t.protein[:8] == "MSIPETQK" and t.starts_with_met and t.ends_with_stop
    assert t.first_stop_codon == len(adh1) // 3 and len(t.protein) == len(adh1) // 3 - 1


def test_molecular_weight_uses_the_residue_table() -> None:
    assert molecular_weight("G") == pytest.approx(57.0519 + 18.01528, abs=1e-4)
    assert molecular_weight("") == pytest.approx(18.01528, abs=1e-5)


# ---------------------------------------------------------------- alignment and variant calling


def test_a_real_gene_aligned_to_itself_has_no_differences() -> None:
    mkt1 = cds("MKT1")
    a = align(mkt1, mkt1)
    assert a.identity == 1 and not a.band_limited and call_variants(a) == []


def test_a_single_planted_substitution_is_found_at_the_right_position() -> None:
    g = cds("ADH1")
    mutated = g[:50] + other_base(g[50]) + g[51:]
    v = call_variants(align(g, mutated))
    assert len(v) == 1 and (v[0].kind, v[0].ref_pos, v[0].ref, v[0].alt) == ("substitution", 51, g[50], other_base(g[50]))


def test_a_three_base_deletion_is_one_event_and_an_insertion_is_one_event_with_its_bases() -> None:
    g = cds("ADH1")
    v = call_variants(align(g, g[:60] + g[63:]))
    assert len(v) == 1 and v[0].kind == "deletion" and v[0].length == 3 and v[0].ref_pos == 61
    w = call_variants(align(g, g[:60] + "CCC" + g[60:]))
    assert len(w) == 1 and w[0].kind == "insertion" and w[0].alt == "CCC" and w[0].length == 3


def test_a_deletion_larger_than_the_first_band_is_recovered_by_widening_it() -> None:
    g = cds("ADH1")
    v = call_variants(align(g, g[:300] + g[399:]))  # 99 bases, beyond the 32-base first band
    assert len(v) == 1 and v[0].kind == "deletion" and v[0].length == 99


# ---------------------------------------------------------------- protein consequence


def consequence(symbol: str, mutated: str):
    g = cds(symbol)
    return protein_consequence(g, mutated, call_variants(align(g, mutated)))


def test_a_silent_change_is_called_unchanged_and_a_missense_names_the_residue() -> None:
    g = cds("ADH1")
    assert g[6:9] == "ATC"  # isoleucine; ATT also encodes isoleucine
    assert consequence("ADH1", replace(g, 6, "ATC", "ATT")).kind == "unchanged"
    missense = replace(g, 12, "GAA", "GAG")  # codon 5, glutamate -> glutamate: silent; use codon 4 instead
    assert missense is not None
    c = consequence("ADH1", replace(g, 9, "CCA", "CAA"))  # codon 4: proline (CCA) -> glutamine (CAA)
    assert c.kind == "substitutions" and [(x.pos, x.from_, x.to) for x in c.changes] == [(4, "P", "Q")] and not c.likely_loss_of_function


def test_a_single_base_deletion_is_a_frameshift_and_likely_loss_of_function() -> None:
    g = cds("ADH1")
    c = consequence("ADH1", g[:30] + g[31:])
    assert c.kind == "frameshift" and c.likely_loss_of_function


def test_a_premature_stop_is_likely_loss_of_function() -> None:
    g = cds("ADH1")
    c = consequence("ADH1", replace(g, 27, g[27:30], "TAA"))  # codon 10 replaced by a stop
    assert c.kind == "premature_stop" and c.likely_loss_of_function and c.premature_stop_at == 10


def test_a_lost_start_codon_is_flagged() -> None:
    g = cds("ADH1")
    c = consequence("ADH1", "ACG" + g[3:])
    assert c.kind == "no_start_codon" and c.likely_loss_of_function


def test_a_lost_stop_codon_is_flagged_as_loss_of_function_not_a_benign_length_change() -> None:
    """Regression for a prototype bug: read-through was once reported as an ordinary protein-length change with no flag."""
    g = cds("ADH1")
    assert g[-3:] in ("TAA", "TAG", "TGA")
    c = consequence("ADH1", g[:-3] + "TCA")  # the stop codon replaced by serine
    assert c.kind == "stop_lost" and c.likely_loss_of_function


def test_an_in_frame_deletion_is_reported_without_a_made_up_list_of_substitutions() -> None:
    g = cds("ADH1")
    c = consequence("ADH1", g[:60] + g[63:])
    assert c.kind == "in_frame_length_change" and c.changes == [] and not c.likely_loss_of_function


# ---------------------------------------------------------------- primers


def test_primers_with_a_degenerate_base_still_bind() -> None:
    gpd2 = cds("GPD2")
    forward = next(p["forward"] for p in PRIMER_ROWS if p["gene"] == "GPD2")
    assert "W" in forward
    assert check_primer("GPD2", "forward", forward, gpd2, gpd2, align(gpd2, gpd2)).verdict == "ok"


def test_the_distance_from_the_3_prime_end_is_right_for_the_forward_primer_and_for_the_reverse_primer() -> None:
    """Regression for the arithmetic the prototype's reviewer confirmed in both orientations: the forward primer's 3' end is its highest
    coordinate, the reverse primer's is its lowest."""
    g = cds("ALD6")
    row = next(p for p in PRIMER_ROWS if p["gene"] == "ALD6")
    a0 = align(g, g)
    f_site = (check_primer("ALD6", "forward", row["forward"], g, g, a0).site_start or 0) - 1
    last = f_site + len(row["forward"]) - 1
    mutated = replace(g, last, g[last], other_base(g[last]))
    c = check_primer("ALD6", "forward", row["forward"], g, mutated, align(g, mutated))
    assert c.verdict == "mismatch_3prime" and c.mismatches[0].from_three_prime == 1

    r_site = (check_primer("ALD6", "reverse", row["reverse"], g, g, a0).site_start or 0) - 1
    near = replace(g, r_site, g[r_site], other_base(g[r_site]))
    c2 = check_primer("ALD6", "reverse", row["reverse"], g, near, align(g, near))
    assert c2.verdict == "mismatch_3prime" and c2.mismatches[0].from_three_prime == 1
    far_end = r_site + len(row["reverse"]) - 1
    far = replace(g, far_end, g[far_end], other_base(g[far_end]))
    c3 = check_primer("ALD6", "reverse", row["reverse"], g, far, align(g, far))
    assert c3.verdict == "mismatch" and c3.mismatches[0].from_three_prime == len(row["reverse"])


def test_a_primer_site_that_is_not_in_the_region_is_said_so_and_not_called_a_mismatch() -> None:
    g = cds("ALD6")
    assert check_primer("X", "forward", "GGGGGGGGGGGGGGGGGGGGCCCC", g, g, align(g, g)).verdict == "site_not_in_region"


def test_a_primer_whose_site_was_deleted_in_the_isolate_is_reported_as_disrupted() -> None:
    g = cds("ALD6")
    row = next(p for p in PRIMER_ROWS if p["gene"] == "ALD6")
    site = (check_primer("ALD6", "forward", row["forward"], g, g, align(g, g)).site_start or 0) - 1
    deleted = g[: site + 5] + g[site + 11 :]
    assert check_primer("ALD6", "forward", row["forward"], g, deleted, align(g, deleted)).verdict == "site_disrupted"


# ---------------------------------------------------------------- finding genes in an assembly


def test_a_gene_on_the_forward_strand_is_located_and_its_exact_coding_sequence_recovered() -> None:
    contig = parse_fasta(">contig_1\n" + FLANK + cds("ADH1") + FLANK)
    located, _ = find_genes_in_assembly(contig, [ReferenceGeneInput(r.symbol, r.cds, r.intronless) for r in RECORDS])
    hit = next(x for x in located if x.gene == "ADH1")
    assert hit.strand == 1 and trim_to_orf(hit.seq, len(cds("ADH1")), hit.offset) == cds("ADH1")


def test_a_gene_on_the_reverse_strand_is_located_and_returned_the_right_way_round() -> None:
    contig = parse_fasta(">contig_2\n" + reverse_complement(FLANK + cds("TAF10") + FLANK))
    located, _ = find_genes_in_assembly(contig, [ReferenceGeneInput(r.symbol, r.cds, r.intronless) for r in RECORDS])
    hit = next(x for x in located if x.gene == "TAF10")
    assert hit.strand == -1 and trim_to_orf(hit.seq, len(cds("TAF10")), hit.offset) == cds("TAF10")


@pytest.mark.parametrize("symbol", ["GPD1", "ADH1", "PDC1", "TAF10"])
def test_an_allele_with_an_early_stop_is_recovered_and_not_lost_to_a_longer_downstream_frame(symbol: str) -> None:
    """Regression for a prototype bug: choosing the reading frame whose length best matched the reference discarded exactly the alleles worth
    finding, because a stop early in the gene always lost to some later ATG (a stop at the tenth codon was never recovered across eight genes)."""
    g = cds(symbol)
    nonsense = replace(g, 27, g[27:30], "TAA")
    flank = FLANK[:60]
    assert trim_to_orf(flank + nonsense + flank, len(g), 60) == g[:27] + "TAA"


def test_a_broken_gene_found_inside_a_contig_is_reported_as_loss_of_function_and_not_as_a_partial_read() -> None:
    """Regression: a truncation inside a contig that spans the whole gene is a truncation, not an upload that stopped early."""
    g = cds("GPD1")
    nonsense = replace(g, 27, g[27:30], "TAA")
    flank = FLANK[:60]
    report = check_isolate(f">chrIV\n{flank}{nonsense}{flank}", GENES, PRIMERS).reports[0]
    assert report.consequence is not None and report.consequence.kind == "premature_stop"
    assert "likely_loss_of_function" in report.warnings and "partial_sequence" not in report.warnings


def test_unrelated_real_sequence_is_not_called_a_gene() -> None:
    noise = parse_fasta(">n\n" + cds("MKT1") * 2)
    located, _ = find_genes_in_assembly(noise, [ReferenceGeneInput(r.symbol, r.cds, r.intronless) for r in RECORDS if r.symbol not in ("MKT1",)])
    assert located == []


def test_a_gene_marked_as_spliced_is_skipped_and_recorded_and_not_reported_as_one_exon() -> None:
    contig = parse_fasta(">c\n" + FLANK + cds("ADH1") + FLANK)
    located, skipped = find_genes_in_assembly(contig, [ReferenceGeneInput("FAKE", cds("ADH1"), False)])
    assert located == [] and skipped == ["FAKE"]


# ---------------------------------------------------------------- the whole check


def test_records_named_in_the_header_by_symbol_or_systematic_name_give_a_clean_report() -> None:
    text = "\n".join(f">{r.symbol} isolate\n{r.cds}" for r in RECORDS[:3])
    result = check_isolate(text, GENES, PRIMERS)
    assert len(result.reports) == 3 and not result.used_assembly_search
    for rep in result.reports:
        assert rep.matched_by == "header" and rep.identity == 1 and rep.variants == [] and rep.warnings == []
        assert rep.consequence is not None and rep.consequence.kind == "unchanged"
    assert len(result.missing) == len(GENES) - 3
    gpd1 = BY_SYMBOL["GPD1"]
    assert check_isolate(f">{gpd1.systematic}\n{gpd1.cds}", GENES, PRIMERS).reports[0].gene == "GPD1"


def test_an_unlabelled_sequence_is_identified_by_similarity_and_a_protein_is_set_aside() -> None:
    result = check_isolate(f">unknown_contig\n{cds('UBC6')}", GENES, PRIMERS)
    assert result.reports[0].gene == "UBC6" and result.reports[0].matched_by == "sequence_similarity"
    protein = check_isolate(">a protein\nMKWVTFISLLFLFSSAYSRGVFRRDTHKSEIAHRFKDLGEEHFKGLVLIAFSQ", GENES, PRIMERS)
    assert protein.reports == [] and protein.unmatched[0][2] == "not_nucleotide"


def test_a_frameshifted_gene_is_reported_as_likely_loss_of_function() -> None:
    g = cds("GPD2")
    rep = check_isolate(f">GPD2\n{g[:120]}{g[121:]}", GENES, PRIMERS).reports[0]
    assert rep.consequence is not None and rep.consequence.likely_loss_of_function and "likely_loss_of_function" in rep.warnings


def test_a_gene_with_flanking_sequence_is_cut_out_before_aligning() -> None:
    flank = FLANK[:400]
    rep = check_isolate(f">ADH1 with UTRs\n{flank}{cds('ADH1')}{flank}", GENES, PRIMERS).reports[0]
    assert rep.gene == "ADH1" and rep.identity == 1 and rep.variants == []


def test_an_assembly_is_read_and_the_genes_planted_in_it_are_recovered_and_a_paralogue_is_not_reported_as_a_second_gene() -> None:
    """The flanks are MKT1 and TFC1, so they are left out of the gene list here. ADH1's conserved parts also vote for its paralogue ADH2 (real
    behaviour of the word search that the prototype's 13-gene panel never met); the better match, ADH1, keeps the stretch."""
    genes = [g for g in GENES if g.symbol not in ("MKT1", "TFC1")]
    contig = FLANK + cds("ADH1") + FLANK + cds("TAF10") + FLANK
    result = check_isolate(f">chrI isolate assembly\n{contig}", genes, PRIMERS)
    assert result.used_assembly_search and sorted(r.gene for r in result.reports) == ["ADH1", "TAF10"]
    assert all(loser != "ADH1" for loser, _ in result.paralogue_ghosts)
    assert ("ADH2", "ADH1") in result.paralogue_ghosts
    for rep in result.reports:
        assert rep.matched_by == "assembly_search" and rep.identity == 1 and rep.location is not None


def test_part_of_a_gene_is_a_partial_read_not_a_shortened_gene() -> None:
    """Regression: a read covering part of a gene was once reported as the gene with the rest deleted; coverage is now reported, identity is
    over the part supplied and no protein claim is made from a read whose ends are unknown."""
    g = cds("GPD1")
    rep = check_isolate(f">GPD1\n{g[:180]}", GENES, PRIMERS).reports[0]
    assert "partial_sequence" in rep.warnings and rep.consequence is None
    assert "likely_loss_of_function" not in rep.warnings and "length_differs" not in rep.warnings
    assert rep.identity == 1 and rep.coverage == pytest.approx(180 / len(g), abs=1e-3)


def test_a_difference_inside_a_partial_read_is_still_reported() -> None:
    g = cds("GPD1")
    part = g[:300]
    part = part[:100] + other_base(part[100]) + part[101:]
    rep = check_isolate(f">GPD1\n{part}", GENES, PRIMERS).reports[0]
    assert "partial_sequence" in rep.warnings and len(rep.variants) == 1 and rep.variants[0].ref_pos == 101


def test_a_real_internal_deletion_is_not_called_a_partial_read() -> None:
    g = cds("GPD2")
    rep = check_isolate(f">GPD2\n{g[:600]}{g[603:]}", GENES, PRIMERS).reports[0]
    assert "partial_sequence" not in rep.warnings and rep.consequence is not None and rep.variants[0].kind == "deletion"


def test_a_mismatch_at_the_3_prime_end_of_a_primer_in_the_isolate_raises_the_primer_warning() -> None:
    g = cds("ALD6")
    row = next(p for p in PRIMER_ROWS if p["gene"] == "ALD6")
    site = (check_primer("ALD6", "forward", row["forward"], g, g, align(g, g)).site_start or 0) - 1
    last = site + len(row["forward"]) - 1
    mutated = replace(g, last, g[last], other_base(g[last]))
    rep = check_isolate(f">ALD6\n{mutated}", GENES, PRIMERS).reports[0]
    assert "primer_3prime_mismatch" in rep.warnings
