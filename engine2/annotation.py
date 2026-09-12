"""Layers 1 and 3: translating gene identifiers via the R64 genome
annotation, and loading SGD's GO annotation file (GAF) for term matching.

Reference data lives outside git under the gitignored `Data/` directory
(docs/DATA.md). Their location is configurable via `ENGINE2_R64_PATH` and
`ENGINE2_GAF_PATH` so tests can point at synthetic fixtures instead. Each
file is parsed once per path and cached for the process - the GAF is
~139k lines. See docs/specs/spec-layers-0-4.md.
"""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from functools import lru_cache

from engine2.schemas import ResolutionKind

R64_PATH_ENV = "ENGINE2_R64_PATH"
DEFAULT_R64_PATH = "Data/R64.csv"


class ReferenceDataError(RuntimeError):
    """A reference data file Layer 1 needs is missing or unreadable.

    The message names the file, its expected (configurable) location,
    and that it is local-only - never in git - so a request fails loudly
    rather than returning a silently partial result.
    """


def r64_path() -> str:
    return os.environ.get(R64_PATH_ENV, DEFAULT_R64_PATH)


def _strip_version(identifier: str) -> str:
    return identifier.split(".")[0]


@dataclass(frozen=True)
class GeneAnnotation:
    systematic_name: str
    common_name: str | None
    description: str | None


@dataclass(frozen=True)
class R64Table:
    by_accession: dict[str, GeneAnnotation]
    by_systematic_name: dict[str, GeneAnnotation]


@lru_cache(maxsize=None)
def load_r64(path: str | None = None) -> R64Table:
    """Load and cache the R64 annotation for the given (or configured) path.

    The accession side of the table is deduplicated on the version-stripped
    identifier before merging: the mitochondrial accession `NC_001224` is
    shared by several genes, and a naive join on it inflates row counts.
    The first row seen for a shared accession wins; systematic-name
    lookups are unaffected since each gene has its own systematic name.
    """
    resolved_path = path or r64_path()

    if not os.path.isfile(resolved_path):
        raise ReferenceDataError(
            f"reference file not found: '{resolved_path}' - the R64 genome "
            f"annotation is expected there. This file is local-only (never "
            f"committed to git); set {R64_PATH_ENV} to its location."
        )

    by_accession: dict[str, GeneAnnotation] = {}
    by_systematic_name: dict[str, GeneAnnotation] = {}
    seen_accessions: set[str] = set()

    try:
        with open(resolved_path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                systematic_name = row["Gene stable ID"]
                annotation = GeneAnnotation(
                    systematic_name=systematic_name,
                    common_name=row["Gene name"] or None,
                    description=row["Gene description"] or None,
                )
                by_systematic_name[systematic_name] = annotation

                accession = _strip_version(row["RefSeq DNA ID"])
                if accession not in seen_accessions:
                    seen_accessions.add(accession)
                    by_accession[accession] = annotation
    except OSError as exc:
        raise ReferenceDataError(
            f"reference file could not be read: '{resolved_path}' - the R64 "
            f"genome annotation is expected there. This file is local-only "
            f"(never committed to git); set {R64_PATH_ENV} to its location."
        ) from exc

    return R64Table(by_accession=by_accession, by_systematic_name=by_systematic_name)


def resolve_gene(
    identifier: str, table: R64Table
) -> tuple[GeneAnnotation | None, ResolutionKind]:
    """Resolve a Geneid to its R64 annotation, recording how resolution happened."""
    accession_hit = table.by_accession.get(_strip_version(identifier))
    if accession_hit is not None:
        return accession_hit, ResolutionKind.ACCESSION

    systematic_hit = table.by_systematic_name.get(identifier)
    if systematic_hit is not None:
        return systematic_hit, ResolutionKind.SYSTEMATIC_NAME

    return None, ResolutionKind.UNRESOLVED


GAF_PATH_ENV = "ENGINE2_GAF_PATH"
DEFAULT_GAF_PATH = "Data/sgd.gaf"


def gaf_path() -> str:
    return os.environ.get(GAF_PATH_ENV, DEFAULT_GAF_PATH)


@dataclass(frozen=True)
class GafAnnotation:
    """One GAF row's GO annotation, kept minimal to what Layer 3 needs."""

    go_id: str
    qualifier: str


@dataclass(frozen=True)
class GafTable:
    by_systematic_name: dict[str, list[GafAnnotation]]


def is_negating_qualifier(qualifier: str) -> bool:
    """A GAF qualifier column can carry a pipe-separated set of relation
    words; a "NOT" among them negates the annotation - the row asserts
    the gene does *not* have that function/process/location, not that it
    does."""
    return "NOT" in qualifier.split("|")


@lru_cache(maxsize=None)
def load_gaf(path: str | None = None) -> GafTable:
    """Load and cache SGD's GO annotation file (GAF format), indexed by
    systematic name.

    A GAF row's "DB Object Synonym" column (index 10) carries the gene's
    systematic name among its pipe-separated synonyms - the GAF's own
    "DB Object ID" is an SGDID, not a systematic name - so the join keys
    off that synonym column. Comment lines (starting with "!") are
    skipped, as required by the GAF format.
    """
    resolved_path = path or gaf_path()

    if not os.path.isfile(resolved_path):
        raise ReferenceDataError(
            f"reference file not found: '{resolved_path}' - the SGD GO "
            f"annotation file (GAF) is expected there. This file is "
            f"local-only (never committed to git); set {GAF_PATH_ENV} to "
            f"its location."
        )

    by_systematic_name: dict[str, list[GafAnnotation]] = {}

    try:
        with open(resolved_path, newline="", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip() or line.startswith("!"):
                    continue
                fields = line.rstrip("\n").split("\t")
                qualifier = fields[3]
                go_id = fields[4]
                synonyms = fields[10].split("|") if len(fields) > 10 else []

                annotation = GafAnnotation(go_id=go_id, qualifier=qualifier)
                for synonym in synonyms:
                    if not synonym:
                        continue
                    by_systematic_name.setdefault(synonym, []).append(annotation)
    except OSError as exc:
        raise ReferenceDataError(
            f"reference file could not be read: '{resolved_path}' - the "
            f"SGD GO annotation file (GAF) is expected there. This file "
            f"is local-only (never committed to git); set {GAF_PATH_ENV} "
            f"to its location."
        ) from exc

    return GafTable(by_systematic_name=by_systematic_name)
