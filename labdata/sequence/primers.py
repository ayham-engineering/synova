"""Whether a primer binds its target gene, and where a mismatch sits. Ported from synova-v7, the team's browser prototype, by iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0 (see labdata/sequence/__init__.py).

A primer anneals along its whole length, but a mismatch in the last few bases of its 3' end is the one that stops the polymerase extending,
so those are reported separately. The reverse primer anneals to the opposite strand, so its 3' end sits at the lowest reference coordinate
of its binding site; the mapping below makes that direction explicit.

CRITICAL_3PRIME_BASES is the prototype's own choice (a mismatch within the last five bases is treated as likely to prevent extension); it
comes from no paper and is a modelling choice of the team.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from labdata.sequence.align import Alignment
from labdata.sequence.fasta import iupac_matches, reverse_complement

CRITICAL_3PRIME_BASES = 5


@dataclass(frozen=True)
class PrimerMismatch:
    primer_pos: int  # 1-based, from the primer's own 5' end
    from_three_prime: int  # 1 is the terminal base
    expected: str
    found: str


@dataclass(frozen=True)
class PrimerCheck:
    gene: str
    direction: str  # forward or reverse
    primer: str
    verdict: str  # ok, mismatch_3prime, mismatch, site_disrupted, site_not_in_region, site_ambiguous
    site_start: int | None  # 1-based start of the binding site in the reference coding sequence
    mismatches: list[PrimerMismatch] = field(default_factory=list)


def find_sites(template: str, pattern: str) -> list[int]:
    """Every start in `template` where `pattern` matches, honouring IUPAC codes in the pattern; at most two are returned."""
    hits: list[int] = []
    i = 0
    while i + len(pattern) <= len(template) and len(hits) < 2:
        if all(iupac_matches(pattern[k], template[i + k]) for k in range(len(pattern))):
            hits.append(i)
        i += 1
    return hits


def reference_to_isolate_map(a: Alignment) -> list[int]:
    """Reference coordinate (0-based) to isolate coordinate, -1 where the isolate has deleted the base."""
    mapping = [-1] * sum(1 for c in a.ref if c != "-")
    r = q = 0
    for rc, qc in zip(a.ref, a.qry):
        if rc != "-" and qc != "-":
            mapping[r] = q
            r += 1
            q += 1
        elif rc != "-":
            r += 1
        else:
            q += 1
    return mapping


def check_primer(gene: str, direction: str, primer: str, reference_cds: str, isolate_cds: str, alignment: Alignment) -> PrimerCheck:
    """Check one primer against one isolate allele.

    The binding site is found in the *reference* coding sequence, then followed through the alignment into the isolate. A site that cannot be
    found in the reference is reported as outside the supplied region and not as a mismatch: primers may sit partly in an untranslated region,
    which a coding sequence does not contain."""
    if not primer:
        return PrimerCheck(gene, direction, primer, "site_not_in_region", None)
    on_sense = primer if direction == "forward" else reverse_complement(primer)
    hits = find_sites(reference_cds, on_sense)
    if not hits:
        return PrimerCheck(gene, direction, primer, "site_not_in_region", None)
    if len(hits) > 1:
        return PrimerCheck(gene, direction, primer, "site_ambiguous", hits[0] + 1)
    start = hits[0]
    mapping = reference_to_isolate_map(alignment)
    mismatches: list[PrimerMismatch] = []
    for k, code in enumerate(on_sense):
        idx = start + k
        q = mapping[idx] if idx < len(mapping) else -1
        if q == -1:
            return PrimerCheck(gene, direction, primer, "site_disrupted", start + 1, mismatches)
        found = isolate_cds[q]
        if iupac_matches(code, found):
            continue
        from_three = len(on_sense) - k if direction == "forward" else k + 1
        mismatches.append(PrimerMismatch(
            len(on_sense) - from_three + 1,
            from_three,
            code if direction == "forward" else reverse_complement(code),
            found if direction == "forward" else reverse_complement(found),
        ))
    if not mismatches:
        verdict = "ok"
    elif any(m.from_three_prime <= CRITICAL_3PRIME_BASES for m in mismatches):
        verdict = "mismatch_3prime"
    else:
        verdict = "mismatch"
    return PrimerCheck(gene, direction, primer, verdict, start + 1, mismatches)
