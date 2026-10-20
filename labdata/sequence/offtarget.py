"""Where else in the genome a primer might bind: a scan of every coding sequence in the reference. New for this repository.

For each primer the scan looks, in every coding sequence, for a stretch that the primer could pair with in either orientation, allowing up to
a number of mismatches that the user chooses (no number is built in: the page asks for one). Each hit reports its mismatches and how far each
sits from the primer's 3' end; a hit with a mismatch among the last five bases from the 3' end is reported apart from one with none, because a
mismatch there is the likeliest to stop extension (the prototype's five-base rule, a modelling choice of the team and not from a paper). Only
coding sequence is searched, so binding in a promoter, an untranslated region or between genes is not seen, and the page says so.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from labdata.sequence.fasta import IUPAC, reverse_complement
from labdata.sequence.primers import CRITICAL_3PRIME_BASES
from labdata.sequence.reference import CdsRecord

MAX_HITS = 200


@dataclass(frozen=True)
class OffTargetHit:
    systematic: str
    symbol: str
    orientation: str  # "same" when the primer reads like the gene's sense strand, "opposite" when its reverse complement does
    site_start: int  # 1-based in the coding sequence
    mismatches: int
    from_three_prime: tuple[int, ...]  # distance of each mismatch from the primer's 3' end (1 is the terminal base)
    critical_3prime: bool


@dataclass(frozen=True)
class OffTargetScan:
    primer: str
    max_mismatches: int
    hits: tuple[OffTargetHit, ...]
    truncated: bool


def _lut(code: str) -> np.ndarray:
    table = np.zeros(256, dtype=bool)
    for base in IUPAC.get(code, ""):
        table[ord(base)] = True
    return table


class Corpus:
    """Every coding sequence joined into one array, so a primer is compared with all of them at once."""

    def __init__(self, records: list[CdsRecord]) -> None:
        self.records = records
        self.starts = np.cumsum([0] + [len(r.cds) + 1 for r in records])[:-1]
        self.array = np.frombuffer("|".join(r.cds for r in records).encode("ascii"), dtype=np.uint8)

    def scan(self, primer: str, max_mismatches: int) -> OffTargetScan:
        length = len(primer)
        hits: list[OffTargetHit] = []
        truncated = False
        n = len(self.array)
        if length == 0 or n < length:
            return OffTargetScan(primer, max_mismatches, (), False)
        for orientation, pattern in (("same", primer), ("opposite", reverse_complement(primer))):
            matches = np.zeros(n - length + 1, dtype=np.int16)
            lut_cache: dict[str, np.ndarray] = {}
            for k, code in enumerate(pattern):
                lut = lut_cache.setdefault(code, _lut(code))
                matches += lut[self.array[k : n - length + 1 + k]]
            mismatch_counts = length - matches
            candidates = np.flatnonzero(mismatch_counts <= max_mismatches)
            for pos in candidates:
                idx = int(np.searchsorted(self.starts, pos, side="right")) - 1
                rec = self.records[idx]
                local = int(pos - self.starts[idx])
                if local + length > len(rec.cds):
                    continue  # the window runs across the end of one sequence into the next
                window = rec.cds[local : local + length]
                bad = [k for k, (code, base) in enumerate(zip(pattern, window)) if base not in IUPAC.get(code, "")]
                from_three = tuple(sorted((length - k) if orientation == "same" else (k + 1) for k in bad))
                if len(hits) >= MAX_HITS:
                    truncated = True
                    break
                hits.append(OffTargetHit(
                    rec.systematic, rec.symbol, orientation, local + 1, len(bad), from_three,
                    any(d <= CRITICAL_3PRIME_BASES for d in from_three),
                ))
        hits.sort(key=lambda h: (h.mismatches, h.systematic, h.site_start))
        return OffTargetScan(primer, max_mismatches, tuple(hits), truncated)
