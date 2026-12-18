"""Layers 1, 3 and 4: translating gene identifiers via the R64 genome
annotation, loading SGD's GO annotation file (GAF) for term matching,
and loading the hand-built literature catalogue for literature
cross-reference.

The three full reference files live outside git under the gitignored
`Data/` directory (docs/DATA.md). Each one's path is resolved on its own, in
this order: `ENGINE2_R64_PATH`, `ENGINE2_GAF_PATH` or `ENGINE2_CATALOG_PATH`
if set (so a test, or an install elsewhere, can point at another copy), else
the file under `Data/` if it is there, else the small real subset bundled in
`data/fallback/`, so that a fresh clone with no `Data/` folder runs rather
than faulting. An environment variable wins even when it names a file that is
not there, so a wrong setting still fails loudly instead of being quietly
replaced by a subset. `reference_data_status` reports which of the three are
subsets and carries the notice the pages show while any of them is; the
subsets are never presented as the full annotation. Each file is parsed once
per path and cached for the process - the full GAF is ~139k lines. See
docs/specs/spec-layers-0-4.md.
"""

from __future__ import annotations

import csv
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from engine2.schemas import CatalogStatus, Locus, ResolutionKind, Strand

# The bundled annotation subsets, used only when a full file is not installed.
# They are byte-for-byte copies of the test fixtures in
# tests/engine2/fixtures/ (a test checks that), kept here so nothing at
# runtime imports from tests/. They are small real subsets of the same
# sources as the full files, recorded with their SHA-256, source and licence
# in docs/DATA.md; the fixtures' own provenance is in
# tests/engine2/fixtures/PROVENANCE.json.
FALLBACK_DIR = Path(__file__).resolve().parent / "data" / "fallback"
FALLBACK_R64_PATH = FALLBACK_DIR / "r64_annotation_subset.csv"
FALLBACK_GAF_PATH = FALLBACK_DIR / "sgd_gaf_subset.gaf"
FALLBACK_CATALOG_PATH = FALLBACK_DIR / "verified_catalogue_subset.csv"

R64_PATH_ENV = "ENGINE2_R64_PATH"
DEFAULT_R64_PATH = "Data/R64.csv"


class ReferenceDataError(RuntimeError):
    """A reference data file Layer 1 needs is missing or unreadable.

    The message names the file, its expected (configurable) location,
    and that it is local-only - never in git - so a request fails loudly
    rather than returning a silently partial result.
    """


def _resolve_path(env_variable: str, installed_path: str, fallback_path: Path) -> str:
    """Where a reference file is read from: the environment variable if it is
    set, else the installed file under `Data/`, else the bundled subset.

    An explicit environment variable always wins, even when it names a file
    that is not there, so a wrong setting fails loudly instead of being
    quietly replaced by the subset. An installed `Data/` file wins over the
    subset. Only a clone with neither reaches the fallback.
    """
    override = os.environ.get(env_variable)
    if override:
        return override
    if os.path.isfile(installed_path):
        return installed_path
    return str(fallback_path)


def r64_path() -> str:
    return _resolve_path(R64_PATH_ENV, DEFAULT_R64_PATH, FALLBACK_R64_PATH)


def _strip_version(identifier: str) -> str:
    return identifier.split(".")[0]


# R64 records strand as 1/-1; `Strand` carries the +/- form. One named
# place for the encoding, so nothing else in the loader has to know it.
_STRAND_BY_R64_CODE = {"1": Strand.FORWARD, "-1": Strand.REVERSE}


@dataclass(frozen=True)
class GeneAnnotation:
    systematic_name: str
    common_name: str | None
    description: str | None
    locus: Locus | None = None


def _parse_locus(row: dict[str, str]) -> Locus | None:
    """Read a row's position columns, or `None` when the annotation does
    not place the gene.

    A row missing any of the four values, or carrying a strand outside
    R64's 1/-1 encoding, yields no locus: a position is reported whole
    or not at all, rather than half-stated. See `RankedGeneRow` for why
    that absence is not a resolution failure. The columns themselves are
    indexed directly, as everywhere else in this loader, so an R64 file
    without them fails loudly instead of silently unplacing every gene.
    """
    chromosome = row["Chromosome/scaffold name"].strip()
    start = row["Gene start (bp)"].strip()
    end = row["Gene end (bp)"].strip()
    strand = _STRAND_BY_R64_CODE.get(row["Strand"].strip())

    if not (chromosome and start and end) or strand is None:
        return None

    try:
        start_bp, end_bp = int(start), int(end)
    except ValueError:
        return None

    return Locus(chromosome=chromosome, start=start_bp, end=end_bp, strand=strand)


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
                    locus=_parse_locus(row),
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
    return _resolve_path(GAF_PATH_ENV, DEFAULT_GAF_PATH, FALLBACK_GAF_PATH)


@dataclass(frozen=True)
class GafAnnotation:
    """One GAF row's GO annotation, kept minimal to what Layer 3 needs."""

    go_id: str
    qualifier: str


@dataclass(frozen=True)
class GafTable:
    by_systematic_name: dict[str, list[GafAnnotation]]
    # How many GAF rows were skipped because their synonym list held no
    # unambiguous systematic name. A skipped row's gene loses annotations
    # it really has, so the count is carried out to the layer notes rather
    # than dropped silently - an unindexable gene must not be reported as
    # simply having no match.
    ambiguous_rows_skipped: int = 0


def is_negating_qualifier(qualifier: str) -> bool:
    """A GAF qualifier column can carry a pipe-separated set of relation
    words; a "NOT" among them negates the annotation - the row asserts
    the gene does *not* have that function/process/location, not that it
    does."""
    return "NOT" in qualifier.split("|")


# A yeast systematic name: a nuclear ORF (e.g. YAL001C, with an optional
# -A/-B suffix for a dubious/overlapping ORF) or a mitochondrial gene
# (e.g. Q0045). Used to pick the one true systematic name out of a GAF
# row's pipe-separated synonym list - see `_systematic_name_from_synonyms`.
_SYSTEMATIC_NAME_RE = re.compile(r"^(Y[A-P][LR]\d{3}[WC](-[A-Z])?|Q\d{4})$")


def _systematic_name_from_synonyms(synonyms: list[str]) -> str | None:
    """Pick the systematic name out of a GAF row's synonym list.

    The synonym column mixes the systematic name in with human-readable
    aliases (gene names, historical names). Only a synonym shaped like a
    systematic name is a candidate; if none or more than one match
    (e.g. a listed former systematic name from a rename), the row is
    ambiguous and is not indexed - joining on the wrong one silently
    mismatches a gene, which is worse than dropping the row.
    """
    candidates = [s for s in synonyms if _SYSTEMATIC_NAME_RE.match(s)]
    return candidates[0] if len(candidates) == 1 else None


@lru_cache(maxsize=None)
def load_gaf(path: str | None = None) -> GafTable:
    """Load and cache SGD's GO annotation file (GAF format), indexed by
    systematic name.

    A GAF row's "DB Object Synonym" column (index 10) carries the gene's
    systematic name among its pipe-separated synonyms - the GAF's own
    "DB Object ID" is an SGDID, not a systematic name - so the join keys
    off that column, but only the one entry in it that is actually
    shaped like a systematic name (see `_systematic_name_from_synonyms`);
    the other, human-readable synonyms are not indexed, so a row is never
    joined under an alias that happens to collide with another gene's
    systematic name. Comment lines (starting with "!") are skipped, as
    required by the GAF format.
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
    ambiguous_rows_skipped = 0

    try:
        with open(resolved_path, newline="", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip() or line.startswith("!"):
                    continue
                fields = line.rstrip("\n").split("\t")
                qualifier = fields[3]
                go_id = fields[4]
                synonyms = fields[10].split("|") if len(fields) > 10 else []

                systematic_name = _systematic_name_from_synonyms(synonyms)
                if systematic_name is None:
                    ambiguous_rows_skipped += 1
                    continue

                annotation = GafAnnotation(go_id=go_id, qualifier=qualifier)
                by_systematic_name.setdefault(systematic_name, []).append(annotation)
    except OSError as exc:
        raise ReferenceDataError(
            f"reference file could not be read: '{resolved_path}' - the "
            f"SGD GO annotation file (GAF) is expected there. This file "
            f"is local-only (never committed to git); set {GAF_PATH_ENV} "
            f"to its location."
        ) from exc

    return GafTable(
        by_systematic_name=by_systematic_name,
        ambiguous_rows_skipped=ambiguous_rows_skipped,
    )


CATALOG_PATH_ENV = "ENGINE2_CATALOG_PATH"
DEFAULT_CATALOG_PATH = "Data/literature_gene_catalog (2).csv"


def catalog_path() -> str:
    return _resolve_path(CATALOG_PATH_ENV, DEFAULT_CATALOG_PATH, FALLBACK_CATALOG_PATH)


@dataclass(frozen=True)
class CatalogEntry:
    """One literature-catalogue row, carried through verbatim - the
    quantified effect is quoted, never paraphrased or recomputed."""

    intervention: str
    quantified_effect: str
    condition: str
    source: str
    doi: str
    status: CatalogStatus


@dataclass(frozen=True)
class CatalogTable:
    by_systematic_name: dict[str, CatalogEntry]


def _parse_status(source_type: str) -> CatalogStatus:
    if source_type.startswith("primary"):
        return CatalogStatus.PRIMARY
    return CatalogStatus.SECONDARY


@lru_cache(maxsize=None)
def load_catalog(path: str | None = None) -> CatalogTable:
    """Load and cache the hand-built literature catalogue, indexed by
    systematic name.

    `source_type` carries a longer note alongside the primary/secondary
    label (e.g. "secondary (review citing ...) - NEEDS PRIMARY
    VERIFICATION"); only the leading word decides the status, the rest
    is not currently surfaced.
    """
    resolved_path = path or catalog_path()

    if not os.path.isfile(resolved_path):
        raise ReferenceDataError(
            f"reference file not found: '{resolved_path}' - the verified "
            f"literature catalogue is expected there. This file is "
            f"local-only (never committed to git); set {CATALOG_PATH_ENV} "
            f"to its location."
        )

    by_systematic_name: dict[str, CatalogEntry] = {}

    try:
        with open(resolved_path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                by_systematic_name[row["systematic_name"]] = CatalogEntry(
                    intervention=row["intervention"],
                    quantified_effect=row["quantified_effect"],
                    condition=row["stress_context"],
                    source=row["source_paper"],
                    doi=row["doi"],
                    status=_parse_status(row["source_type"]),
                )
    except OSError as exc:
        raise ReferenceDataError(
            f"reference file could not be read: '{resolved_path}' - the "
            f"literature catalogue is expected there. This file "
            f"is local-only (never committed to git); set "
            f"{CATALOG_PATH_ENV} to its location."
        ) from exc

    return CatalogTable(by_systematic_name=by_systematic_name)


ZENODO_DOI = "https://doi.org/10.5281/zenodo.23533297"


@dataclass(frozen=True)
class ReferenceDataStatus:
    """Which reference files Engine 2 is reading, and the notice to show when
    any of them is a bundled subset rather than the installed full file.

    `notice` is `None` when every full file is installed, so a page can show
    it or not without asking a second question. The wording never calls the
    subset the full annotation: it says what the subset covers and what it
    leaves unresolved.
    """

    using_fallback: bool
    missing: tuple[str, ...]
    notice: str | None


def reference_data_status() -> ReferenceDataStatus:
    """What Engine 2 will read for this request, resolved the same way the
    loaders resolve it, so the notice cannot disagree with the data."""
    installed_names = {
        DEFAULT_R64_PATH: "R64.csv",
        DEFAULT_GAF_PATH: "sgd.gaf",
        DEFAULT_CATALOG_PATH: "literature_gene_catalog (2).csv",
    }
    resolved = {
        DEFAULT_R64_PATH: r64_path(),
        DEFAULT_GAF_PATH: gaf_path(),
        DEFAULT_CATALOG_PATH: catalog_path(),
    }
    missing = tuple(
        installed_names[default]
        for default, path in resolved.items()
        if path.startswith(str(FALLBACK_DIR))
    )

    if not missing:
        return ReferenceDataStatus(using_fallback=False, missing=(), notice=None)

    return ReferenceDataStatus(
        using_fallback=True,
        missing=missing,
        notice=(
            "The full annotation is not installed. These reference files are "
            f"missing: {', '.join(missing)}. Engine 2 is reading the small "
            "annotation subsets bundled with the tool instead, which are the "
            "same subsets as the example file's. Only the genes in that "
            "bundled subset get a name, a description, GO terms and "
            "literature-catalogue entries; every other gene is listed in the "
            "results and shown as unresolved, and no gene is dropped. This is "
            "not the full annotation, and the counts on this page (the "
            "catalogue's size, the GO rows not indexed) are the subsets' and "
            "not the full files'. To install the full files: R64.csv and "
            f"sgd.gaf are in the team's Zenodo record, {ZENODO_DOI}, and the "
            "literature catalogue has to come from a team member, because the "
            "team has not chosen its licence. Put them in a Data/ folder at "
            "the top of the repository, or set ENGINE2_R64_PATH, "
            "ENGINE2_GAF_PATH and ENGINE2_CATALOG_PATH to where they are, and "
            "reload the page. Each file's name, size, SHA-256, source and "
            "licence are listed in docs/DATA.md under \"Obtaining Engine 2's "
            "data files\"."
        ),
    )
