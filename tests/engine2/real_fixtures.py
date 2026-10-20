"""Real data for Engine 2's tests: where it lives, which genes the tests name, and
small oracles that read the same files with plain code.

Every file here is real published data, or real data with exactly one named
defect. Where it came from, under what licence, and what each defect is are
recorded in fixtures/PROVENANCE.json, written by build_fixtures.py. The counts
are from Schurch et al. (2016), RNA 22(6):839-851, doi:10.1261/rna.053959.115,
with Gierlinski et al. (2015), Bioinformatics 31(22):3625-3630,
doi:10.1093/bioinformatics/btv425 (wild-type yeast against a snf2 deletion,
3 replicates each, 200 genes). The raw reads are at the European Nucleotide
Archive, project PRJEB5348; the count table is from the repository
bartongroup/profDGE48 (MIT licence, University of Dundee authors); the
reference rows are from R64 (Ensembl, with SGD descriptions), the SGD gene
association file (Gene Ontology Consortium, CC BY 4.0) and the team's own
literature catalogue.

The oracles below deliberately repeat the engine's simple rules (the
significance filter, the "-2.30 (down)" format) in a few lines of pandas-free
Python, so a test compares the engine with an independent statement of the rule
and not with a number copied out of the engine's own output.
"""

from __future__ import annotations

import csv
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).parent / "fixtures"
DEFECTS = FIXTURES / "defects"

COUNTS = FIXTURES / "schurch2016_counts_wt_vs_snf2_200genes.csv"
DE_SINGLE = FIXTURES / "schurch2016_deseq2_snf2_vs_wt_200genes.csv"
DE_TWO_CONTRASTS = FIXTURES / "schurch2016_deseq2_two_contrasts_200genes.csv"
R64 = FIXTURES / "r64_annotation_subset.csv"
GAF = FIXTURES / "sgd_gaf_subset.gaf"
CATALOGUE = FIXTURES / "verified_catalogue_subset.csv"

DEFECT_DUPLICATE_SAMPLE_NAMES = DEFECTS / "defect_duplicate_sample_names.csv"
DEFECT_NON_INTEGER_COUNT = DEFECTS / "defect_non_integer_count.csv"
DEFECT_LEGACY_GROUP_HINT_ROW = DEFECTS / "defect_legacy_group_hint_row.csv"
DEFECT_UNRECOGNISED_CONTRAST_COLUMNS = DEFECTS / "defect_unrecognised_contrast_columns.csv"
DEFECT_R64_BLANK_COORDINATES = DEFECTS / "defect_r64_blank_coordinates.csv"
DEFECT_GAF_NOT_QUALIFIER = DEFECTS / "defect_gaf_not_qualifier.gaf"
DEFECT_GAF_ALIAS_COLLISION = DEFECTS / "defect_gaf_alias_collision.gaf"
DEFECT_CATALOGUE_SECONDARY_STATUS = DEFECTS / "defect_catalogue_secondary_status.csv"

REFERENCE_DATA_PATHS = {
    "ENGINE2_R64_PATH": str(R64),
    "ENGINE2_GAF_PATH": str(GAF),
    "ENGINE2_CATALOG_PATH": str(CATALOGUE),
}

# The six samples of the counts file: three wild type, then three snf2 deletion.
SAMPLES = ["WT_rep01", "WT_rep02", "WT_rep03", "Snf2_rep01", "Snf2_rep02", "Snf2_rep03"]
WT_SAMPLES = SAMPLES[:3]
SNF2_SAMPLES = SAMPLES[3:]

SINGLE_CONTRAST = "Snf2_vs_WT"
CONTRASTS = ["Snf2set1_vs_WT", "Snf2set2_vs_WT"]

# Real genes the tests name. Each is chosen, and checked by build_fixtures.py, for the one property
# a test needs; the comment says which.
SNF2 = "YOR290C"  # the gene deleted in the snf2 condition: falls sharply (log2FC about -7.6); reverse strand
PDC6 = "YGR087C"  # GO:0006067 ethanol metabolic process, annotated twice (two evidence rows); rises
UNNAMED = "YOL162W"  # no standard name; forward strand; a primary entry in the literature catalogue; rises
HSP12 = "YFL014W"  # GO:0006970 response to osmotic stress (the term that carries a caveat)
ADH1 = "YOL086C"  # real, tested, and not significant: the thresholds drop it
ADE1 = "YAR015W"  # significant, named, forward strand, none of the six checked GO terms
DDR2 = "YOL052C-A"  # every real GAF row for it has an ambiguous synonym list
UNRESOLVED = "21S_rRNA"  # significant, and absent from R64
MITO_NA = "Q0060"  # mitochondrial: undefined adjusted p-value although |log2FC| is above 1
SHARED_MITO_ACCESSION = "NC_001224.1"  # the RefSeq accession shared by every mitochondrial gene in R64

PADJ_THRESHOLD = 0.05
LOG2FC_THRESHOLD = 1.0

# The only classes a fixture may have, written once so the build script, the register test and the
# documentation cannot drift apart.
REAL = "real"
REAL_DERIVED = "real (derived)"
REAL_SUBSET = "real (subset)"
REAL_WITH_DEFECT = "real with one named defect"
FIXTURE_CLASSES = (REAL, REAL_DERIVED, REAL_SUBSET, REAL_WITH_DEFECT)


def _number(text: str) -> float | None:
    return float(text) if text.strip() else None


@lru_cache(maxsize=None)
def _de_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def de_row(gene: str, contrast: str = SINGLE_CONTRAST, path: Path = DE_SINGLE) -> dict[str, Any]:
    """One real DESeq2 result row, shaped as the /layers endpoint takes it."""
    for row in _de_rows(path):
        if row["Geneid"] == gene:
            return {
                "Geneid": gene,
                "log2FoldChange": float(row[f"log2FC_{contrast}"]),
                "padj": _number(row[f"padj_{contrast}"]),
            }
    raise KeyError(f"{gene} is not in {path.name}")


def with_identifier(row: dict[str, Any], identifier: str) -> dict[str, Any]:
    """A real row keyed by a different identifier. Used only where a test is about identifier
    resolution and says so; the values stay the real gene's."""
    return {**row, "Geneid": identifier}


def layers_payload(de_table: list[dict[str, Any]], **provenance_overrides: Any) -> dict[str, Any]:
    """A /layers request body: the given real DESeq2 rows plus a provenance record that names the real
    samples of the counts file."""
    provenance: dict[str, Any] = {
        "input_path": "raw_counts",
        "reference_group": "WT",
        "test_group": "Snf2",
        "contrast_label": "Snf2_vs_WT",
        "sample_roles": {
            "WT_rep01": "reference",
            "WT_rep02": "reference",
            "Snf2_rep01": "test",
            "Snf2_rep02": "test",
            "WT_rep03": "excluded",
        },
        "filters_applied_by_us": ["low_count_drop"],
        "filters_unknown_upstream": [],
    }
    provenance.update(provenance_overrides)
    return {"de_table": de_table, "provenance": provenance}


def is_significant(row: dict[str, Any]) -> bool:
    """The significance rule, stated independently of the engine: padj under 0.05 and
    |log2FC| over 1 (both strict)."""
    return (
        row["padj"] is not None
        and row["padj"] < PADJ_THRESHOLD
        and abs(row["log2FoldChange"]) > LOG2FC_THRESHOLD
    )


def significant_genes(contrast: str = SINGLE_CONTRAST, path: Path = DE_SINGLE) -> list[dict[str, Any]]:
    rows = [de_row(r["Geneid"], contrast, path) for r in _de_rows(path)]
    return [r for r in rows if is_significant(r)]


def fold_change_text(value: float) -> str:
    """How a ranked row prints its fold change: sign, two decimals, direction in words."""
    return f"{value:+.2f} ({'up' if value > 0 else 'down'})"


@lru_cache(maxsize=None)
def r64_rows(path: Path = R64) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def r64_row(gene: str, path: Path = R64) -> dict[str, str]:
    return next(r for r in r64_rows(path) if r["Gene stable ID"] == gene)


def accession_of(gene: str) -> str:
    return r64_row(gene)["RefSeq DNA ID"]


def locus_text(gene: str) -> str:
    """How a ranked row prints a locus, for example 'XV:855147-860258 (-)'."""
    row = r64_row(gene)
    strand = "+" if row["Strand"] == "1" else "-"
    return f"{row['Chromosome/scaffold name']}:{row['Gene start (bp)']}-{row['Gene end (bp)']} ({strand})"


def genes_sharing_accession(accession: str) -> list[str]:
    return [r["Gene stable ID"] for r in r64_rows() if r["RefSeq DNA ID"] == accession]


_SYSTEMATIC_NAME = re.compile(r"^(Y[A-P][LR]\d{3}[WC](-[A-Z])?|Q\d{4})$")


def gaf_rows_without_one_systematic_name(path: Path = GAF) -> int:
    """How many GAF rows the engine cannot index: those whose synonym list holds no, or more than
    one, systematic-name-shaped entry (the rule the GAF format forces on any join)."""
    count = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("!"):
            continue
        synonyms = line.split("\t")[10].split("|")
        if sum(1 for s in synonyms if _SYSTEMATIC_NAME.match(s)) != 1:
            count += 1
    return count


@lru_cache(maxsize=None)
def catalogue_rows(path: Path = CATALOGUE) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def catalogue_row(gene: str, path: Path = CATALOGUE) -> dict[str, str]:
    return next(r for r in catalogue_rows(path) if r["systematic_name"] == gene)


def fixture_text(path: Path) -> bytes:
    return path.read_bytes()
