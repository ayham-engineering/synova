"""FASTA reading and the sequence alphabets accepted. Ported from synova-v7, the team's browser prototype, by iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0 (see labdata/sequence/__init__.py)."""

from __future__ import annotations

import re
from dataclasses import dataclass

IUPAC: dict[str, str] = {
    "A": "A", "C": "C", "G": "G", "T": "T", "U": "T",
    "R": "AG", "Y": "CT", "S": "CG", "W": "AT", "K": "GT", "M": "AC",
    "B": "CGT", "D": "AGT", "H": "ACT", "V": "ACG", "N": "ACGT",
}
_DNA_CHARS = set(IUPAC)
_PROTEIN_CHARS = set("ACDEFGHIKLMNPQRSTVWY*X")
_COMPLEMENT = {
    "A": "T", "C": "G", "G": "C", "T": "A", "U": "A", "R": "Y", "Y": "R", "S": "S", "W": "W",
    "K": "M", "M": "K", "B": "V", "V": "B", "D": "H", "H": "D", "N": "N",
}


@dataclass(frozen=True)
class FastaRecord:
    header: str
    id: str
    seq: str


def parse_fasta(text: str) -> list[FastaRecord]:
    """Read FASTA text. Blank lines, digits, whitespace and alignment gap characters inside sequences are dropped, so text pasted from
    a viewer with line numbers still reads; letters are upper-cased; text before the first '>' is one unnamed record."""
    out: list[FastaRecord] = []
    header: str | None = None
    chunks: list[str] = []

    def flush() -> None:
        seq = re.sub(r"[\s\d-]", "", "".join(chunks)).upper()
        if not seq and header is None:
            return
        h = header or ""
        words = h.split()
        out.append(FastaRecord(h, words[0] if words else "", seq))

    for line in re.split(r"\r?\n", text):
        if line.startswith(">"):
            if header is not None or chunks:
                flush()
            header = line[1:].strip()
            chunks = []
        else:
            chunks.append(line)
    if header is not None or chunks:
        flush()
    return [r for r in out if r.seq]


def detect_alphabet(seq: str) -> str:
    """'dna' when nearly all letters are nucleotide codes, 'protein' likewise for amino acids, else 'unknown'."""
    if not seq:
        return "unknown"
    dna = sum(1 for c in seq if c in _DNA_CHARS)
    protein = sum(1 for c in seq if c in _PROTEIN_CHARS)
    if dna / len(seq) >= 0.95:
        return "dna"
    if protein / len(seq) >= 0.95:
        return "protein"
    return "unknown"


def reverse_complement(seq: str) -> str:
    return "".join(_COMPLEMENT.get(c, "N") for c in reversed(seq))


def iupac_matches(code: str, base: str) -> bool:
    """Whether an IUPAC code in a primer can pair with a plain base in a template."""
    return base in IUPAC.get(code, "")
