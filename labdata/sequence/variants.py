"""Translation, variant calling and protein consequence. Ported from synova-v7, the team's browser prototype, by iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0 (see labdata/sequence/__init__.py)."""

from __future__ import annotations

from dataclasses import dataclass, field

from labdata.sequence.align import Alignment

# The standard genetic code (NCBI table 1) from its canonical amino-acid string. Yeast nuclear genes use no other table.
_CODE_AAS = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
_BASES = "TCAG"
GENETIC_CODE: dict[str, str] = {}
_k = 0
for _b1 in _BASES:
    for _b2 in _BASES:
        for _b3 in _BASES:
            GENETIC_CODE[_b1 + _b2 + _b3] = _CODE_AAS[_k]
            _k += 1

# Average residue masses (Da), the table the prototype used (its documented check against reference proteins is the prototype's, not repeated here).
_AA_MASS = {
    "A": 71.0788, "R": 156.1875, "N": 114.1038, "D": 115.0886, "C": 103.1388,
    "E": 129.1155, "Q": 128.1307, "G": 57.0519, "H": 137.1411, "I": 113.1594,
    "L": 113.1594, "K": 128.1741, "M": 131.1926, "F": 147.1766, "P": 97.1167,
    "S": 87.0782, "T": 101.1051, "W": 186.2132, "Y": 163.1760, "V": 99.1326,
}
_WATER = 18.01528


@dataclass(frozen=True)
class Translation:
    protein: str  # residues up to, but not including, the first stop codon
    first_stop_codon: int | None  # 1-based codon index of the first stop, or None
    ends_with_stop: bool
    starts_with_met: bool
    unknown_codons: int


def translate(cds: str) -> Translation:
    protein = ""
    first_stop: int | None = None
    unknown = 0
    codons = len(cds) // 3
    for c in range(codons):
        aa = GENETIC_CODE.get(cds[c * 3 : c * 3 + 3])
        if aa is None:
            unknown += 1
            if first_stop is None:
                protein += "X"
            continue
        if aa == "*":
            if first_stop is None:
                first_stop = c + 1
            continue
        if first_stop is None:
            protein += aa
    return Translation(protein, first_stop, first_stop == codons, cds[:3] == "ATG", unknown)


def molecular_weight(protein: str) -> float:
    return _WATER + sum(_AA_MASS.get(aa, 0.0) for aa in protein)


@dataclass(frozen=True)
class Variant:
    kind: str  # substitution, insertion or deletion
    ref_pos: int  # 1-based position in the reference coding sequence; for an insertion, the base it follows
    ref: str
    alt: str
    length: int


def call_variants(a: Alignment) -> list[Variant]:
    """Read an alignment as a list of differences, merging a run of gaps into one event so a three-base deletion is one event."""
    out: list[Variant] = []
    ref_pos = 0
    run: dict[str, object] | None = None

    def flush() -> None:
        nonlocal run
        if run is None:
            return
        bases = str(run["bases"])
        if run["kind"] == "deletion":
            out.append(Variant("deletion", int(run["pos"]), bases, "", len(bases)))  # type: ignore[call-overload]
        else:
            out.append(Variant("insertion", int(run["pos"]), "", bases, len(bases)))  # type: ignore[call-overload]
        run = None

    for r, q in zip(a.ref, a.qry):
        if r != "-" and q != "-":
            flush()
            ref_pos += 1
            if r != q:
                out.append(Variant("substitution", ref_pos, r, q, 1))
        elif q == "-":
            ref_pos += 1
            if run is not None and run["kind"] == "deletion":
                run["bases"] = str(run["bases"]) + r
            else:
                flush()
                run = {"kind": "deletion", "pos": ref_pos, "bases": r}
        else:
            if run is not None and run["kind"] == "insertion":
                run["bases"] = str(run["bases"]) + q
            else:
                flush()
                run = {"kind": "insertion", "pos": ref_pos, "bases": q}
    flush()
    return out


@dataclass(frozen=True)
class AminoAcidChange:
    pos: int
    from_: str
    to: str


@dataclass(frozen=True)
class ProteinConsequence:
    kind: str  # unchanged, substitutions, in_frame_length_change, frameshift, premature_stop, stop_lost, no_start_codon, unreadable
    reference_protein: str
    isolate_protein: str
    changes: list[AminoAcidChange] = field(default_factory=list)
    premature_stop_at: int | None = None
    molecular_weight_da: float = 0.0
    likely_loss_of_function: bool = False


def protein_consequence(reference_cds: str, isolate_cds: str, variants: list[Variant]) -> ProteinConsequence:
    """What the isolate's coding sequence does to the protein.

    Substitutions are listed only when both proteins have the same length; with an in-frame indel the positions shift, so the indel is
    reported and the residue list is deliberately left empty."""
    ref = translate(reference_cds)
    qry = translate(isolate_cds)
    mw = molecular_weight(qry.protein)

    def make(kind: str, loss: bool, **extra: object) -> ProteinConsequence:
        return ProteinConsequence(kind, ref.protein, qry.protein, molecular_weight_da=mw, likely_loss_of_function=loss, **extra)  # type: ignore[arg-type]

    net_indel = sum(v.length if v.kind == "insertion" else -v.length if v.kind == "deletion" else 0 for v in variants)
    frameshifting = any(v.kind != "substitution" and v.length % 3 != 0 for v in variants)
    if len(isolate_cds) % 3 != 0 or frameshifting or net_indel % 3 != 0:
        return make("frameshift", True, premature_stop_at=qry.first_stop_codon)
    if qry.unknown_codons > 0 and "X" in qry.protein:
        return make("unreadable", False)
    if qry.first_stop_codon is not None and qry.first_stop_codon < len(isolate_cds) // 3:
        return make("premature_stop", True, premature_stop_at=qry.first_stop_codon)
    if not qry.starts_with_met:
        return make("no_start_codon", True)
    # The stop codon itself mutated away: translation runs on past the gene, which routinely destroys the protein.
    if ref.first_stop_codon is not None and qry.first_stop_codon is None:
        return make("stop_lost", True)
    if qry.protein == ref.protein:
        return make("unchanged", False)
    if len(qry.protein) != len(ref.protein):
        return make("in_frame_length_change", False)
    changes = [AminoAcidChange(i + 1, a, b) for i, (a, b) in enumerate(zip(ref.protein, qry.protein)) if a != b]
    return make("substitutions", False, changes=changes)
