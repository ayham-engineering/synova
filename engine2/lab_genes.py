"""A lab's own RT-qPCR fold changes, shown beside Engine 2's evidence for the same genes.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under Apache-2.0). The fold changes arrive in the address (an
explicit, labelled transfer from the Lab data app, ADR-0011; this module imports no other app) as `gene=<systematic name>:<fold>`. Each
gene is joined to Engine 2's own reference data on its systematic name, mapped through R64, and shown in separate columns: what SGD says
about the gene and what the literature catalogue holds, which are Engine 2's, and the lab's fold change, which is measured by the lab.
Nothing is combined into one number, nothing here changes a ranking or a prediction, and a gene with no entry is stated, not guessed.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from engine2.annotation import catalog_path, load_catalog, load_r64, r64_path, resolve_gene

SYSTEMATIC = re.compile(r"Y[A-P][LR]\d{3}[WC](-[A-Z])?|Q\d{4}|R\d{4}[WC]")
MAX_GENES = 60
METHODS = {"normalised": "normalised to the geometric mean of the reference genes", "ddct": "2^-ΔΔCt against the first reference gene", "pfaffl": "efficiency-corrected ratio"}


class LabGenesError(ValueError):
    """An address that carries no usable fold changes. The message says what to do."""


@dataclass(frozen=True)
class LabGene:
    systematic: str
    fold: float


@dataclass(frozen=True)
class LabGenesRequest:
    genes: tuple[LabGene, ...]
    method: str
    sample: str
    calibrator: str


def parse(items: list[tuple[str, str]]) -> LabGenesRequest:
    known = {"gene", "method", "sample", "calibrator"}
    unknown = sorted({k for k, _ in items} - known)
    if unknown:
        raise LabGenesError(f"The address carries a part this page does not use ({', '.join(unknown)}). Go back to Lab data and use its link again.")
    single = {k: [v for kk, v in items if kk == k] for k in ("method", "sample", "calibrator")}
    for key, values in single.items():
        if len(values) != 1 or not values[0].strip():
            raise LabGenesError(f"The address needs exactly one {key}. Go back to Lab data and use its link again.")
    if single["method"][0] not in METHODS:
        raise LabGenesError("The address names a calculation this page does not know. Go back to Lab data and use its link again.")
    genes = []
    for raw in (v for k, v in items if k == "gene"):
        name, _, fold_text = raw.partition(":")
        try:
            fold = float(fold_text)
        except ValueError:
            fold = math.nan
        if not SYSTEMATIC.fullmatch(name) or not math.isfinite(fold) or fold <= 0:
            raise LabGenesError(f"The address carries \"{raw}\", which is not a systematic gene name and a fold change above zero. Go back to Lab data and use its link again.")
        genes.append(LabGene(name, fold))
    if not genes:
        raise LabGenesError("The address carries no genes. In Lab data, give each gene a systematic name (a line # systematic_id_GENE: YLR044C) and use its link again.")
    if len(genes) > MAX_GENES or len({g.systematic for g in genes}) != len(genes):
        raise LabGenesError(f"The address carries more than {MAX_GENES} genes or repeats a gene. Go back to Lab data and use its link again.")
    return LabGenesRequest(tuple(genes), single["method"][0], single["sample"][0].strip()[:60], single["calibrator"][0].strip()[:60])


def rows(request: LabGenesRequest) -> tuple[list[dict[str, str]], int]:
    """One row per gene: Engine 2's reference data on the left, the lab's fold change on the right."""
    table = load_r64(r64_path())
    catalogue = load_catalog(catalog_path())
    out = []
    for gene in request.genes:
        annotation, _ = resolve_gene(gene.systematic, table)
        entry = catalogue.by_systematic_name.get(gene.systematic)
        out.append({
            "systematic": gene.systematic,
            "name": (annotation.common_name or "no common name") if annotation else "did not resolve to a gene in the R64 annotation",
            "description": (annotation.description or "no description") if annotation else "not checked: the name did not resolve",
            "catalogue": (
                f"{entry.intervention}: {entry.quantified_effect} ({entry.source}, doi:{entry.doi}; {entry.status.value})"
                if entry else f"absent from the literature catalogue ({len(catalogue.by_systematic_name)}-entry list); that does not mean the gene is unstudied"
            ),
            "fold": f"{gene.fold:.3g}",
        })
    return out, len(catalogue.by_systematic_name)
