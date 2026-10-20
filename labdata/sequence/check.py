"""The isolate check: compare an isolate's sequences with the reference genes, and say what the differences mean for the protein and for
the primers. Ported from synova-v7, the team's browser prototype, by iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0 (see labdata/sequence/__init__.py).

The rule this module is written to: a sequence difference never changes a predicted number. It produces evidence and warnings only.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from labdata.sequence.align import Alignment, align
from labdata.sequence.fasta import FastaRecord, detect_alphabet, parse_fasta
from labdata.sequence.genome import GeneLocation, ReferenceGeneInput, find_genes_in_assembly, trim_to_orf
from labdata.sequence.primers import PrimerCheck, check_primer
from labdata.sequence.variants import ProteinConsequence, Variant, call_variants, protein_consequence

# A record more than this much longer than the gene it names carries flanking DNA (a UTR or a whole contig), so the gene is located inside it
# and cut out before aligning; aligning the flanks directly would report them as one enormous insertion.
FLANK_TOLERANCE = 1.15
# Below this coverage the upload is treated as covering only part of the gene.
FULL_COVERAGE = 0.95


@dataclass(frozen=True)
class ReferenceGene:
    symbol: str
    systematic: str
    cds: str
    intronless: bool
    role: str = ""


@dataclass(frozen=True)
class ReferencePrimer:
    gene: str
    forward: str
    reverse: str


@dataclass
class GeneReport:
    gene: str
    systematic: str
    matched_by: str  # header, sequence_similarity or assembly_search
    source_record: str
    isolate_cds: str | None
    identity: float
    coverage: float
    alignment: Alignment
    variants: list[Variant]
    consequence: ProteinConsequence | None
    primers: list[PrimerCheck]
    warnings: list[str] = field(default_factory=list)
    location: GeneLocation | None = None


@dataclass
class IsolateCheckResult:
    reports: list[GeneReport]
    unmatched: list[tuple[str, int, str]]  # id, length, reason
    missing: list[str]
    skipped_spliced: list[str]
    used_assembly_search: bool
    # Genes whose window in an assembly was the same stretch of DNA as a better-matching gene's: a paralogue seen through its relative.
    paralogue_ghosts: list[tuple[str, str]] = field(default_factory=list)


def _header_gene(record: FastaRecord, genes: list[ReferenceGene]) -> ReferenceGene | None:
    import re

    tokens = {t for t in re.split(r"[^A-Z0-9]+", record.header.upper()) if t}
    # A systematic name is unambiguous, so it is preferred over the common name.
    for g in genes:
        if g.systematic.upper() in tokens:
            return g
    for g in genes:
        if g.symbol.upper() in tokens:
            return g
    return None


def _similar_gene(seq: str, genes: list[ReferenceGene]) -> tuple[ReferenceGene, Alignment] | None:
    best: tuple[ReferenceGene, Alignment] | None = None
    for g in genes:
        if abs(len(seq) - len(g.cds)) > len(g.cds) * 0.5:
            continue
        a = align(g.cds, seq)
        if a.identity >= 0.8 and (best is None or a.identity > best[1].identity):
            best = (g, a)
    return best


def _coverage(a: Alignment) -> tuple[float, float]:
    """How much of the reference the upload covers, and how well it matches over that part. A read that covers half a gene is not a gene
    with half of it deleted: missing sequence at the ends is an upload that stops there; missing sequence in the middle is a deletion."""
    covered = [i for i, c in enumerate(a.qry) if c != "-"]
    if not covered:
        return 0.0, 0.0
    first, last = covered[0], covered[-1]
    ref_total = sum(1 for c in a.ref if c != "-")
    ref_covered = same = columns = 0
    for i, (r, q) in enumerate(zip(a.ref, a.qry)):
        if i < first or i > last:
            continue
        columns += 1
        if r != "-":
            ref_covered += 1
        if r == q:
            same += 1
    return (0.0 if ref_total == 0 else ref_covered / ref_total), (0.0 if columns == 0 else same / columns)


def _variants_over_covered_region(a: Alignment) -> list[Variant]:
    """Differences within the part the upload covers, numbered against the full reference. The columns before and after the upload are where the
    read simply stopped; reading them as variants would report the untouched rest of the gene as one enormous deletion."""
    covered = [i for i, c in enumerate(a.qry) if c != "-"]
    if not covered:
        return []
    first, last = covered[0], covered[-1]
    ref_before = sum(1 for i in range(first) if a.ref[i] != "-")
    inner = Alignment(a.ref[first : last + 1], a.qry[first : last + 1], a.score, a.band_limited, a.identity)
    return [Variant(v.kind, v.ref_pos + ref_before, v.ref, v.alt, v.length) for v in call_variants(inner)]


def _build_report(
    gene: ReferenceGene, isolate_cds: str, alignment: Alignment, primers: list[ReferencePrimer], matched_by: str, source: str,
    spans_whole_gene: bool = False,
) -> GeneReport:
    coverage, identity = _coverage(alignment)
    partial = not spans_whole_gene and coverage < FULL_COVERAGE
    variants = _variants_over_covered_region(alignment) if partial else call_variants(alignment)
    # A protein cannot be judged from part of a gene: the frame beyond the supplied sequence is unknown, so a truncation or frameshift reported
    # here would be an artefact of the upload.
    consequence = None if partial else protein_consequence(gene.cds, isolate_cds, variants)
    pair = next((p for p in primers if p.gene == gene.symbol), None)
    checks = (
        [check_primer(gene.symbol, "forward", pair.forward, gene.cds, isolate_cds, alignment),
         check_primer(gene.symbol, "reverse", pair.reverse, gene.cds, isolate_cds, alignment)]
        if pair else []
    )
    warnings: list[str] = []
    if partial:
        warnings.append("partial_sequence")
    if consequence is not None and consequence.likely_loss_of_function:
        warnings.append("likely_loss_of_function")
    elif consequence is not None and consequence.kind != "unchanged":
        warnings.append("protein_changed")
    if any(c.verdict in ("mismatch_3prime", "site_disrupted") for c in checks):
        warnings.append("primer_3prime_mismatch")
    elif any(c.verdict == "mismatch" for c in checks):
        warnings.append("primer_mismatch")
    if any(c.verdict in ("site_not_in_region", "site_ambiguous") for c in checks):
        warnings.append("primer_site_missing")
    if identity < 0.9:
        warnings.append("low_identity")
    if alignment.band_limited:
        warnings.append("band_limited")
    if not partial and len(isolate_cds) != len(gene.cds):
        warnings.append("length_differs")
    return GeneReport(gene.symbol, gene.systematic, matched_by, source, isolate_cds, identity, coverage, alignment, variants, consequence, checks, warnings)


def _drop_paralogue_ghosts(reports: list[GeneReport]) -> tuple[list[GeneReport], list[tuple[str, str]]]:
    """Two genes of one family can both vote for the same stretch of an assembly, because their conserved parts share words. The stretch is one
    gene's, so the better match keeps it and the other is recorded as a ghost and not reported as a second gene. (The prototype's panel held no
    paralogues; a lab's own gene list may, so this is new here.)"""
    kept: list[GeneReport] = []
    ghosts: list[tuple[str, str]] = []
    located = [r for r in reports if r.location is not None and r.isolate_cds is not None]
    others = [r for r in reports if not (r.location is not None and r.isolate_cds is not None)]
    for r in sorted(located, key=lambda x: (-x.identity, x.gene)):
        loc = r.location
        assert loc is not None
        clash = next((k for k in kept if k.location is not None and k.location.contig_id == loc.contig_id
                      and k.location.start <= loc.end and loc.start <= k.location.end), None)
        if clash is None:
            kept.append(r)
        else:
            ghosts.append((r.gene, clash.gene))
    return kept + others, ghosts


def check_isolate(text: str, genes: list[ReferenceGene], primers: list[ReferencePrimer]) -> IsolateCheckResult:
    """Run the whole check on an uploaded FASTA file. Each record is routed on its own: a record about the size of the gene it names is aligned
    directly; a longer one (UTRs, or a whole contig) has the gene located inside it first. One file may hold a mixture."""
    records = parse_fasta(text)
    reports: list[GeneReport] = []
    unmatched: list[tuple[str, int, str]] = []
    skipped: set[str] = set()
    ghosts: list[tuple[str, str]] = []
    used_assembly = False
    nucleotide: list[FastaRecord] = []
    for r in records:
        if detect_alphabet(r.seq) == "dna":
            nucleotide.append(r)
        else:
            unmatched.append((r.id, len(r.seq), "not_nucleotide"))
    windowed: list[FastaRecord] = []
    for r in nucleotide:
        named = _header_gene(r, genes)
        if named is not None and len(r.seq) <= len(named.cds) * FLANK_TOLERANCE:
            reports.append(_build_report(named, r.seq, align(named.cds, r.seq), primers, "header", r.id))
            continue
        if named is None:
            similar = _similar_gene(r.seq, genes)
            if similar is not None:
                reports.append(_build_report(similar[0], r.seq, similar[1], primers, "sequence_similarity", r.id))
                continue
        windowed.append(r)
    if windowed:
        used_assembly = True
        located, spliced = find_genes_in_assembly(windowed, [ReferenceGeneInput(g.symbol, g.cds, g.intronless) for g in genes])
        skipped.update(spliced)
        covered: set[str] = set()
        for loc in located:
            gene = next(g for g in genes if g.symbol == loc.gene)
            covered.add(loc.contig_id)
            orf = trim_to_orf(loc.seq, len(gene.cds), loc.offset)
            if orf is None:
                reports.append(GeneReport(
                    gene.symbol, gene.systematic, "assembly_search", loc.contig_id, None, 0.0, 0.0, Alignment("", "", 0, False, 0.0), [], None, [],
                    ["orf_not_found"], loc,
                ))
                continue
            # The window was cut to the gene's length plus padding; when it came back that long, the contig spans the whole gene, so a short
            # reading frame inside it is a truncation the isolate carries and not an upload that stopped early.
            spans = loc.end - loc.start + 1 >= len(gene.cds)
            report = _build_report(gene, orf, align(gene.cds, orf), primers, "assembly_search", loc.contig_id, spans)
            report.location = loc
            reports.append(report)
        for r in windowed:
            if r.id not in covered:
                unmatched.append((r.id, len(r.seq), "no_gene_match"))
        reports, ghosts = _drop_paralogue_ghosts(reports)
    reports.sort(key=lambda x: x.gene)
    seen = {x.gene for x in reports}
    return IsolateCheckResult(reports, unmatched, [g.symbol for g in genes if g.symbol not in seen], sorted(skipped), used_assembly, ghosts)
