"""Layer 1: translating gene identifiers via the R64 genome annotation.

Reference data lives outside git under the gitignored `Data/` directory
(docs/DATA.md). Its location is configurable via `ENGINE2_R64_PATH` so
tests can point at a synthetic fixture instead. The file is parsed once
per path and cached for the process (the real file is small, but this is
also where the GAF and catalogue loaders will eventually live, and the
GAF is ~139k lines). See docs/specs/spec-layers-0-4.md.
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
