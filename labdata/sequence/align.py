"""Banded pairwise alignment of two nucleotide sequences (Gotoh, affine gaps). Ported from synova-v7, the team's browser prototype, by iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0 (see labdata/sequence/__init__.py).

An isolate allele and the reference allele of the same gene are nearly identical, so the best path stays near the main diagonal and a band
around it is enough. When the best path touches the band's edge the result is band-limited and the band is widened rather than trusted.
Affine gaps matter: a three-base deletion must come out as one event, or the protein consequence is wrong.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Alignment:
    ref: str  # reference row; '-' where the query has an insertion
    qry: str  # query row; '-' where the query has a deletion
    score: int
    band_limited: bool
    identity: float  # identical columns divided by alignment length


@dataclass(frozen=True)
class ScoreScheme:
    match: int
    mismatch: int
    gap_open: int
    gap_extend: int


# Nucleotide-BLAST-style defaults, which suit sequences of high identity (the prototype's choice, not from a paper).
DNA_SCORES = ScoreScheme(match=2, mismatch=-3, gap_open=5, gap_extend=2)
_NEG = -10**9
_FROM_M, _FROM_IX, _FROM_IY = 0, 1, 2


def _align_once(ref: str, qry: str, band: int, s: ScoreScheme) -> Alignment:
    n, m = len(ref), len(qry)
    lo = min(0, m - n) - band
    hi = max(0, m - n) + band
    width = hi - lo + 1
    size = (n + 1) * width
    ptr_m, ptr_x, ptr_y = bytearray(size), bytearray(size), bytearray(size)
    prev_m = [_NEG] * width
    prev_x = [_NEG] * width
    prev_y = [_NEG] * width

    for d in range(lo, hi + 1):
        j = d
        if j < 0 or j > m:
            continue
        k = d - lo
        prev_m[k] = 0 if j == 0 else _NEG
        prev_y[k] = _NEG if j == 0 else -s.gap_open - (j - 1) * s.gap_extend
        ptr_y[k] = _FROM_IY

    for i in range(1, n + 1):
        cur_m = [_NEG] * width
        cur_x = [_NEG] * width
        cur_y = [_NEG] * width
        row_base = i * width
        ri = ref[i - 1]
        for d in range(lo, hi + 1):
            j = i + d
            if j < 0 or j > m:
                continue
            k = d - lo
            if j == 0:
                cur_x[k] = -s.gap_open - (i - 1) * s.gap_extend
                ptr_x[row_base + k] = _FROM_IX
                continue
            pm, px, py = prev_m[k], prev_x[k], prev_y[k]
            best, frm = pm, _FROM_M
            if px > best:
                best, frm = px, _FROM_IX
            if py > best:
                best, frm = py, _FROM_IY
            if best > _NEG:
                cur_m[k] = best + (s.match if ri == qry[j - 1] else s.mismatch)
                ptr_m[row_base + k] = frm
            if d + 1 <= hi:
                u = d + 1 - lo
                open_ = prev_m[u] - s.gap_open
                extend = prev_x[u] - s.gap_extend
                if open_ >= extend and open_ > _NEG:
                    cur_x[k] = open_
                    ptr_x[row_base + k] = _FROM_M
                elif extend > _NEG:
                    cur_x[k] = extend
                    ptr_x[row_base + k] = _FROM_IX
            if d - 1 >= lo:
                u = d - 1 - lo
                open_ = cur_m[u] - s.gap_open
                extend = cur_y[u] - s.gap_extend
                if open_ >= extend and open_ > _NEG:
                    cur_y[k] = open_
                    ptr_y[row_base + k] = _FROM_M
                elif extend > _NEG:
                    cur_y[k] = extend
                    ptr_y[row_base + k] = _FROM_IY
        prev_m, prev_x, prev_y = cur_m, cur_x, cur_y

    end_k = (m - n) - lo
    state, score = _FROM_M, prev_m[end_k]
    if prev_x[end_k] > score:
        state, score = _FROM_IX, prev_x[end_k]
    if prev_y[end_k] > score:
        state, score = _FROM_IY, prev_y[end_k]

    a: list[str] = []
    b: list[str] = []
    i, j = n, m
    band_limited = False
    while i > 0 or j > 0:
        d = j - i
        if d <= lo or d >= hi:
            band_limited = True
        idx = i * width + (d - lo)
        if state == _FROM_M:
            a.append(ref[i - 1])
            b.append(qry[j - 1])
            state = ptr_m[idx]
            i -= 1
            j -= 1
        elif state == _FROM_IX:
            a.append(ref[i - 1])
            b.append("-")
            state = ptr_x[idx]
            i -= 1
        else:
            a.append("-")
            b.append(qry[j - 1])
            state = ptr_y[idx]
            j -= 1
    a.reverse()
    b.reverse()
    aln_ref, aln_qry = "".join(a), "".join(b)
    same = sum(1 for x, y in zip(aln_ref, aln_qry) if x == y)
    return Alignment(aln_ref, aln_qry, score, band_limited, 0.0 if not aln_ref else same / len(aln_ref))


def align(ref: str, qry: str, scores: ScoreScheme = DNA_SCORES) -> Alignment:
    """Align two nucleotide sequences, widening the band until the path no longer touches its edge."""
    longest = max(len(ref), len(qry))
    first = min(32, longest)
    result = _align_once(ref, qry, first, scores)
    for band in (128, 512, longest):
        if not result.band_limited:
            break
        if band <= first:
            continue
        result = _align_once(ref, qry, min(band, longest), scores)
    return result
