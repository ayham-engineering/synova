"""Locating genes inside a whole-genome assembly, and trimming a window down to the gene. Ported from synova-v7, the team's browser prototype, by iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0 (see labdata/sequence/__init__.py).

Method: index every 16-base word of each reference coding sequence, in both orientations, then read each contig once and let the matching
words vote for the offset that would line the gene up with the contig. A real gene produces hundreds of words agreeing on one offset; a
chance match produces one word alone. The winning window is cut out and handed to the aligner, which decides the sequence.

This is valid only for a gene that is contiguous on the chromosome (no intron); a spliced gene would need its exons assembled first, so the
search skips one and says so.
"""

from __future__ import annotations

from dataclasses import dataclass

from labdata.sequence.fasta import FastaRecord, reverse_complement

WORD = 16
# Below this many agreeing words the window is not reported (the prototype's choice: far above chance, far below a real match).
MIN_SEED_VOTES = 12
# Extra bases taken on each side of the predicted window, so an indel near an end still aligns.
PAD = 60


@dataclass(frozen=True)
class GeneLocation:
    gene: str
    contig_id: str
    strand: int  # 1 or -1
    start: int  # 1-based, contig coordinates
    end: int
    votes: int
    seq: str  # the window, already turned to the gene's own orientation
    offset: int  # where the gene is expected to start inside seq


@dataclass(frozen=True)
class ReferenceGeneInput:
    symbol: str
    cds: str
    intronless: bool


def _words(seq: str):
    valid = 0
    for i in range(len(seq)):
        if seq[i] not in "ACGT":
            valid = 0
            continue
        valid += 1
        if valid >= WORD:
            yield seq[i - WORD + 1 : i + 1], i - WORD + 1


def find_genes_in_assembly(contigs: list[FastaRecord], refs: list[ReferenceGeneInput]) -> tuple[list[GeneLocation], list[str]]:
    """Find each reference gene in an assembly: at most one window per gene, the best supported."""
    skipped_spliced = [r.symbol for r in refs if not r.intronless]
    usable = [r for r in refs if r.intronless]
    index: dict[str, list[tuple[int, int, int]]] = {}
    for gi, r in enumerate(usable):
        for strand, seq in ((1, r.cds), (-1, reverse_complement(r.cds))):
            for word, pos in _words(seq):
                index.setdefault(word, []).append((gi, strand, pos))
    votes: dict[int, dict[tuple[str, int, int], int]] = {}
    for contig in contigs:
        for word, cpos in _words(contig.seq):
            for gi, strand, gpos in index.get(word, ()):
                key = (contig.id, strand, cpos - gpos)
                m = votes.setdefault(gi, {})
                m[key] = m.get(key, 0) + 1
    by_id = {c.id: c.seq for c in contigs}
    located: list[GeneLocation] = []
    for gi, m in votes.items():
        best_key = max(m, key=lambda k: m[k])
        best = m[best_key]
        if best < MIN_SEED_VOTES:
            continue
        contig_id, strand, diagonal = best_key
        contig_seq = by_id.get(contig_id)
        if contig_seq is None:
            continue
        ref = usable[gi]
        start = max(0, diagonal - PAD)
        end = min(len(contig_seq), diagonal + len(ref.cds) + PAD)
        if end <= start:
            continue
        window = contig_seq[start:end]
        offset = diagonal - start if strand == 1 else end - diagonal - len(ref.cds)
        located.append(GeneLocation(
            ref.symbol, contig_id, strand, start + 1, end, best,
            window if strand == 1 else reverse_complement(window), max(0, offset),
        ))
    located.sort(key=lambda g: g.gene)
    return located, skipped_spliced


def trim_to_orf(window: str, reference_length: int, expected_start: int = PAD) -> str | None:
    """Trim a window cut from an assembly down to the gene: from the start codon that lines up with the reference's own start, to the first
    in-frame stop after it.

    The start codon is chosen by POSITION, not by which reading gives a length closest to the reference. Choosing by length silently discards
    exactly the alleles worth finding: an isolate with a nonsense mutation early in the gene yields a short reading frame, and some later
    in-frame ATG always gives a longer one that resembles the reference more closely (the prototype found a stop at the tenth codon was never
    recovered under the length rule)."""
    best: tuple[str, int] | None = None
    for start in range(len(window) - 2):
        if window[start : start + 3] != "ATG":
            continue
        i = start
        while i + 3 <= len(window):
            if window[i : i + 3] in ("TAA", "TAG", "TGA"):
                orf = window[start : i + 3]
                distance = abs(start - expected_start)
                if best is None or distance < best[1] or (
                    distance == best[1] and abs(len(orf) - reference_length) < abs(len(best[0]) - reference_length)
                ):
                    best = (orf, distance)
                break
            i += 3
    return None if best is None else best[0]
