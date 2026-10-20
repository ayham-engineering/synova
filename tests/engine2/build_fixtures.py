"""Build Engine 2's test fixtures from real published data.

Run from the repository root with the project's virtual environment:

    python -m tests.engine2.build_fixtures --reference-dir Data --cache /path/to/cache

The SGD GO annotation file (sgd.gaf) is downloaded from a pinned Gene Ontology release if it is not in --reference-dir; R64.csv and the
verified catalogue must be in --reference-dir (see docs/DATA.md, "Obtaining Engine 2's data files").

Why this exists. The Engine 2 fixtures used to be invented: genes with
placeholder names and made-up counts, a GAF file whose own header said it was
not the real SGD file, and a catalogue citing a placeholder paper. The
project's rule is that no data is synthetic, and that rule covers test data,
so every fixture is now real data, or real data with exactly one named defect
where a test needs a case that real data does not contain. This script is the
only thing that writes them, so each can be traced and rebuilt.

Inputs, all real, each pinned by SHA-256:

* Read counts for 48 wild-type and 48 snf2-deletion Saccharomyces cerevisiae
  replicates (Schurch et al. 2016, RNA 22(6):839-851, doi:10.1261/rna.053959.115;
  Gierlinski et al. 2015, Bioinformatics 31(22):3625-3630,
  doi:10.1093/bioinformatics/btv425). The counts are the repository
  bartongroup/profDGE48 at commit 375dc0d5, under the MIT licence of that
  repository (copyright 2016 Christian Cole, Marek Gierlinski, Pieta Schofield,
  Nicholas Schurch, University of Dundee). The raw reads are public at the
  European Nucleotide Archive, project PRJEB5348, under the INSDC policy of
  free and unrestricted access. The article is CC BY 4.0. The authors' own
  CITATION file asks that both papers be cited, so they are cited here.
  The MIT licence text names "software and associated documentation files";
  the authors published this data inside that repository under it, and this
  project relies on that and on the INSDC policy. That reading is recorded in
  docs/DATA.md; the team accepted it as low-risk on 2026-10-19. It is a
  judgement, not a legal opinion.
* The project's local reference files (R64.csv from Ensembl, which "imposes no
  restrictions on access to, or use of, the data"; sgd.gaf from the Gene
  Ontology Consortium and SGD, licensed CC BY 4.0; and the team's own verified
  catalogue). These live outside git and are checked by hash here, so the same
  fixtures come out for anyone holding the same files.

Replicates 1 to 3 of each condition are used, and no replicate on the
authors' own bad-replicate list (exclude.lst) is used.

Run by hand, never by the test suite: it needs the network once and the local
reference files. The suite checks the committed fixtures against the hashes
this script recorded in PROVENANCE.json.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import tarfile
import urllib.request
import warnings
from pathlib import Path
from typing import Any, cast

import pandas as pd
import pydeseq2
from pydeseq2.dds import DeseqDataSet
from pydeseq2.ds import DeseqStats

from tests.engine2.real_fixtures import REAL, REAL_DERIVED, REAL_SUBSET, REAL_WITH_DEFECT

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
DEFECTS = FIXTURES / "defects"
EXAMPLES = REPO_ROOT / "shell" / "static" / "examples"

PINNED_COMMIT = "375dc0d57d9d1fa96a4245a6530e0fda34305891"
RAW_BASE = f"https://github.com/bartongroup/profDGE48/raw/{PINNED_COMMIT}"
DOWNLOADS = {
    "WT_countdata.tar.gz": (
        f"{RAW_BASE}/Preprocessed_data/WT_countdata.tar.gz",
        "11b33cf3fb8bd9b7c229c81ec00f3ab502f61a1715d0f59821b9bc7a7eb625ac",
    ),
    "Snf2_countdata.tar.gz": (
        f"{RAW_BASE}/Preprocessed_data/Snf2_countdata.tar.gz",
        "8cafcaa7052a760cbec9196605f1e588c58c76f772db064ace599c0bf07d727a",
    ),
    "exclude.lst": (
        f"{RAW_BASE}/Bad_replicate_identification/exclude.lst",
        "57d5e5a7512388b7df2255095b0cb0938438658256262e29b60cd12056214a5e",
    ),
}
REFERENCE_FILES = {
    "r64": (
        "R64.csv",
        "3f6f65fcdb1301bf48923b4de27b00b837d66e66c26fa23ef83fb3f5755acb81",
    ),
    "gaf": (
        "sgd.gaf",
        "e70470bd8a968fd2b3c0818906b30bd8966622d366407de40c36f5ebccf4d0db",
    ),
    "catalogue": (
        "literature_gene_catalog (2).csv",
        "02e518fa6254708e22336342bec265d098f0cb4648dc61de21a66f46bdc1a691",
    ),
}

SUMMARY_ROWS = {"no_feature", "ambiguous", "too_low_aQual", "not_aligned", "alignment_not_unique"}
GENE_COUNT = 200

WT_SAMPLES = ["WT_rep01", "WT_rep02", "WT_rep03"]
SNF2_SET_1 = ["Snf2_rep01", "Snf2_rep02", "Snf2_rep03"]
# Snf2_rep06 is on the authors' exclusion list, so set 2 skips it.
SNF2_SET_2 = ["Snf2_rep04", "Snf2_rep05", "Snf2_rep07"]
CONTRAST_1 = "Snf2set1_vs_WT"
CONTRAST_2 = "Snf2set2_vs_WT"
SINGLE_CONTRAST = "Snf2_vs_WT"

PADJ_THRESHOLD = 0.05
LOG2FC_THRESHOLD = 1.0

# The six GO terms Engine 2's layer 3 checks.
CHECKED_GO_TERMS = {
    "GO:0006067": "ethanol metabolic process",
    "GO:0071361": "cellular response to ethanol",
    "GO:0009408": "response to heat",
    "GO:0008645": "hexose transport",
    "GO:0019318": "hexose metabolic process",
    "GO:0006970": "response to osmotic stress",
}

# Genes chosen for what the tests need. Each is checked against the real data
# below, so the script stops if a source ever stops supporting its role.
ROLE_GENES = {
    "YOR290C": "SNF2, the gene deleted in the knockout condition: falls sharply, reverse strand, "
    "an independent positive control",
    "YGR087C": "PDC6: ethanol metabolic process (GO:0006067) with two evidence rows; rises",
    "YOL162W": "no standard name, forward strand; a primary entry in the verified catalogue; rises",
    "YFL014W": "HSP12: response to osmotic stress (GO:0006970)",
    "YKL062W": "MSN4: cellular response to ethanol (GO:0071361)",
    "YOR178C": "GAC1: response to heat (GO:0009408)",
    "YDR342C": "HXT7: hexose transport (GO:0008645), glucose uptake",
    "YDR343C": "HXT6: hexose transport, a close paralogue of HXT7",
    "YDR345C": "HXT3: hexose transport",
    "YHR092C": "HXT4: hexose transport",
    "YFR053C": "HXK1: hexose metabolic process (GO:0019318)",
    "YOL086C": "ADH1: not significant, so the thresholds drop it",
    "YAR015W": "ADE1: significant, forward strand, named, no checked GO term",
    "YOL052C-A": "DDR2: every real GAF row for it has an ambiguous synonym list",
    "21S_rRNA": "absent from R64, significant: a real unresolved identifier",
    "15S_rRNA": "absent from R64, significant: a real unresolved identifier",
    "YDR134C": "absent from R64, significant: a real unresolved identifier",
    "Q0045": "COX1 (mitochondrial): undefined adjusted p-value, |log2FC| below 1",
    "Q0060": "AI3 (mitochondrial): undefined adjusted p-value, |log2FC| above 1",
    "Q0085": "ATP6 (mitochondrial): undefined adjusted p-value, |log2FC| above 1",
    "YHL020C": "OPI1: a primary catalogue entry that is not significant",
    "YDR007W": "TRP1: a secondary catalogue entry that is not significant",
    "YJL153C": "INO1: a secondary catalogue entry that is not significant",
}
CATALOGUE_GENES = ["YOL162W", "YHL020C", "YDR007W", "YJL153C"]

SYSTEMATIC_NAME = re.compile(r"^(Y[A-P][LR]\d{3}[WC](-[A-Z])?|Q\d{4})$")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def fetch(name: str, cache: Path) -> bytes:
    url, expected = DOWNLOADS[name]
    path = cache / name
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=120) as response:  # noqa: S310 (pinned https URL)
            path.write_bytes(response.read())
    data = path.read_bytes()
    actual = sha256_bytes(data)
    if actual != expected:
        raise SystemExit(f"{name}: SHA-256 {actual} does not match the pinned {expected}")
    return data


# The SGD GO annotation file is fetched from the Gene Ontology Consortium's archived release 2026-05-19, whose sgd.gaf.gz decompresses to
# exactly the file the project has used (date-generated 2026-05-21; checked on 2026-10-20). Both the download and the decompressed file are
# checked against these SHA-256 values, so a clean clone can rebuild the fixtures without any local Data/ file for it.
GAF_URL = "http://release.geneontology.org/2026-05-19/annotations/sgd.gaf.gz"
GAF_GZ_SHA256 = "f9c603d5fc358d7a2fa3dc6cd8d354d0723a13e1dfa92e608091d11943d4559e"

# R64.csv is an export from Ensembl Fungi's BioMart and the catalogue is the team's own file: neither has a versioned address that returns the
# same bytes, so they are read from a local folder and checked by SHA-256, and a clean clone gets them from the team's Zenodo deposit.
ZENODO_HINT = (
    "A clean clone obtains it from the project's Zenodo deposit ([TODO: Zenodo DOI]; see docs/DATA.md, "
    "\"Obtaining Engine 2's data files\"), or from a team member, and passes its folder with --reference-dir."
)


def fetch_gaf(cache: Path) -> Path:
    """Download the pinned Gene Ontology release's SGD annotation file, check both checksums, and return the decompressed file's path."""
    import gzip

    expected = REFERENCE_FILES["gaf"][1]
    target = cache / "sgd.gaf"
    if target.is_file() and sha256_file(target) == expected:
        return target
    cache.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(GAF_URL, headers={"User-Agent": "synova-fixture-build (iGEM Al-Nahrain-IRAQ 2026)"})
    with urllib.request.urlopen(request, timeout=180) as response:  # noqa: S310 (pinned URL; the archive refuses the default Python agent)
        data = response.read()
    if sha256_bytes(data) != GAF_GZ_SHA256:
        raise SystemExit(f"sgd.gaf.gz: SHA-256 {sha256_bytes(data)} does not match the pinned {GAF_GZ_SHA256}")
    plain = gzip.decompress(data)
    if sha256_bytes(plain) != expected:
        raise SystemExit(f"sgd.gaf: SHA-256 {sha256_bytes(plain)} does not match the pinned {expected}")
    target.write_bytes(plain)
    return target


def read_reference(directory: Path, key: str, cache: Path | None = None) -> Path:
    filename, expected = REFERENCE_FILES[key]
    path = directory / filename
    if not path.is_file():
        if key == "gaf" and cache is not None:
            return fetch_gaf(cache)
        raise SystemExit(f"reference file not found: {path}. {ZENODO_HINT}")
    actual = sha256_file(path)
    if actual != expected:
        raise SystemExit(f"{path.name}: SHA-256 {actual} does not match the pinned {expected}")
    return path


def read_counts(archive: bytes, prefix: str) -> pd.DataFrame:
    columns: dict[str, pd.Series] = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for member in sorted(tar.getmembers(), key=lambda m: m.name):
            if not member.isfile() or not member.name.endswith(".gbgout"):
                continue
            base = Path(member.name).name
            sample = base.split("_MID")[0]
            handle = tar.extractfile(member)
            assert handle is not None
            frame = pd.read_csv(handle, sep="\t", header=None, names=["gene", "count"], index_col="gene")
            columns[sample] = frame.loc[~frame.index.isin(SUMMARY_ROWS), "count"]
    if not columns or not all(name.startswith(prefix) for name in columns):
        raise SystemExit(f"unexpected sample names in the {prefix} archive")
    return pd.DataFrame(columns)


def run_deseq2(counts: pd.DataFrame, reference: list[str], test: list[str]) -> pd.DataFrame:
    """A standard DESeq2 run (via pydeseq2, the library Engine 2 itself uses):
    every gene is kept, as in a user's own DESeq2 run, so genes with too few
    reads come out with an undefined adjusted p-value, exactly as DESeq2 gives."""
    samples = reference + test
    metadata = pd.DataFrame(
        {"condition": ["reference"] * len(reference) + ["test"] * len(test)}, index=samples
    )
    dds = DeseqDataSet(counts=counts[samples].T, metadata=metadata, design="~condition", quiet=True)
    dds.deseq2()
    stats = DeseqStats(dds, contrast=["condition", "test", "reference"], quiet=True)
    stats.summary()
    return stats.results_df


def documented_raw_counts_run(counts: pd.DataFrame, genes: list[str]) -> dict[str, Any]:
    """What Engine 2's raw-counts path should report for the 200-gene counts file, worked out here with
    pydeseq2 directly and the procedure the engine documents (genes with fewer than ten reads across
    the kept samples are dropped, design ~condition, test against reference, significant means
    padj < 0.05 and |log2FC| > 1). Recorded in PROVENANCE.json so a test can compare the engine with
    a result it did not produce."""
    samples = WT_SAMPLES + SNF2_SET_1
    subset = counts.loc[genes, samples]
    kept = subset.loc[subset.sum(axis=1) >= 10]
    results = run_deseq2(kept, WT_SAMPLES, SNF2_SET_1)
    chosen = results.loc[significant(results)].copy()
    chosen["magnitude"] = chosen["log2FoldChange"].abs()
    ordered = chosen.sort_values("magnitude", ascending=False)
    return {
        "procedure": "genes with fewer than 10 reads across the six samples dropped; pydeseq2 "
        f"{pydeseq2.__version__}, design ~condition, test against reference; significant = padj < 0.05 "
        "and |log2FC| > 1",
        "genes_after_low_count_drop": len(kept),
        "significant_genes": list(ordered.index),
        "snf2_log2fc": round(number(results, "YOR290C", "log2FoldChange"), 3),
    }


def significant(table: pd.DataFrame) -> pd.Series:
    return (table["padj"] < PADJ_THRESHOLD) & (table["log2FoldChange"].abs() > LOG2FC_THRESHOLD)


def read_r64(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames is not None
        return list(reader.fieldnames), list(reader)


def read_gaf(path: Path) -> list[list[str]]:
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip() and not line.startswith("!"):
                rows.append(line.rstrip("\n").split("\t"))
    return rows


def systematic_names(synonym_field: str) -> list[str]:
    return [name for name in synonym_field.split("|") if SYSTEMATIC_NAME.match(name)]


def write_csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def number(frame: pd.DataFrame, row: str, column: str) -> float:
    """One cell as a float. pandas types a .loc lookup as a wide union, so the conversion is explicit."""
    return float(cast(float, frame.loc[row, column]))


def count_of(frame: pd.DataFrame, row: str, column: str) -> int:
    return int(cast(int, frame.loc[row, column]))


def cell(value: float) -> str:
    return "" if pd.isna(value) else f"{value:.6g}"


def de_rows(genes: list[str], contrasts: dict[str, pd.DataFrame]) -> list[list[Any]]:
    rows = []
    for gene in genes:
        row: list[Any] = [gene]
        for results in contrasts.values():
            row += [cell(number(results, gene, "log2FoldChange")), cell(number(results, gene, "padj"))]
        rows.append(row)
    return rows


def choose_genes(counts: pd.DataFrame) -> list[str]:
    """The roles first, then a fixed-step systematic sample of every other gene
    that has at least ten reads across the six samples, until 200 genes."""
    roles = sorted(ROLE_GENES)
    totals = counts[WT_SAMPLES + SNF2_SET_1].sum(axis=1)
    pool = sorted(g for g in counts.index[totals >= 10] if g not in ROLE_GENES)
    wanted = GENE_COUNT - len(roles)
    step = max(1, len(pool) // wanted)
    sample = pool[::step][:wanted]
    chosen = sorted(set(roles) | set(sample))
    assert len(chosen) == GENE_COUNT, len(chosen)
    return chosen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reference-dir", type=Path, default=REPO_ROOT / "Data")
    parser.add_argument("--cache", type=Path, default=Path("/tmp/profdge48-cache"))
    args = parser.parse_args()
    warnings.filterwarnings("ignore")

    r64_path = read_reference(args.reference_dir, "r64")
    gaf_path = read_reference(args.reference_dir, "gaf", args.cache)
    catalogue_path = read_reference(args.reference_dir, "catalogue")

    excluded = {
        line.strip().split("_MID")[0] for line in fetch("exclude.lst", args.cache).decode().splitlines() if line.strip()
    }
    used = WT_SAMPLES + SNF2_SET_1 + SNF2_SET_2
    assert not excluded & set(used), excluded & set(used)

    counts = pd.concat(
        [
            read_counts(fetch("WT_countdata.tar.gz", args.cache), "WT"),
            read_counts(fetch("Snf2_countdata.tar.gz", args.cache), "Snf2"),
        ],
        axis=1,
    )
    contrast_1 = run_deseq2(counts, WT_SAMPLES, SNF2_SET_1)
    contrast_2 = run_deseq2(counts, WT_SAMPLES, SNF2_SET_2)

    # --- the roles hold in the real data -------------------------------------
    r64_header, r64_rows = read_r64(r64_path)
    r64_by_gene: dict[str, list[dict[str, str]]] = {}
    for row in r64_rows:
        r64_by_gene.setdefault(row["Gene stable ID"], []).append(row)
    gaf_rows = read_gaf(gaf_path)
    checked_by_gene: dict[str, list[tuple[str, str]]] = {}
    for fields in gaf_rows:
        names = systematic_names(fields[10])
        if len(names) == 1 and fields[4] in CHECKED_GO_TERMS:
            checked_by_gene.setdefault(names[0], []).append((fields[4], fields[3]))

    sig_1 = significant(contrast_1)
    for gene in ("YOR290C", "YGR087C", "YOL162W", "YFL014W", "YKL062W", "YOR178C", "YDR342C", "YDR343C",
                 "YDR345C", "YHR092C", "YFR053C", "YAR015W", "YOL052C-A", "21S_rRNA", "15S_rRNA", "YDR134C"):
        assert sig_1[gene], f"{gene} is not significant in contrast 1"
    assert number(contrast_1, "YOR290C", "log2FoldChange") < -5, "SNF2 should fall sharply"
    assert not sig_1["YOL086C"], "ADH1 should not be significant"
    for gene in ("21S_rRNA", "15S_rRNA", "YDR134C"):
        assert gene not in r64_by_gene, f"{gene} should be absent from R64"
    for gene in ("Q0045", "Q0060", "Q0085"):
        assert pd.isna(contrast_1.loc[gene, "padj"]) and pd.notna(number(contrast_1, gene, "log2FoldChange"))
    assert abs(number(contrast_1, "Q0045", "log2FoldChange")) < LOG2FC_THRESHOLD
    assert abs(number(contrast_1, "Q0060", "log2FoldChange")) > LOG2FC_THRESHOLD
    assert abs(number(contrast_1, "Q0085", "log2FoldChange")) > LOG2FC_THRESHOLD
    assert len({r64_by_gene[g][0]["RefSeq DNA ID"] for g in ("Q0045", "Q0060", "Q0085")}) == 1
    expected_terms = {
        "YGR087C": "GO:0006067", "YKL062W": "GO:0071361", "YOR178C": "GO:0009408",
        "YDR342C": "GO:0008645", "YFR053C": "GO:0019318", "YFL014W": "GO:0006970",
    }
    for gene, term in expected_terms.items():
        assert any(go == term and "NOT" not in q.split("|") for go, q in checked_by_gene.get(gene, [])), (gene, term)
    assert sum(1 for go, _ in checked_by_gene["YGR087C"] if go == "GO:0006067") == 2, "PDC6 needs two evidence rows"
    assert "YAR015W" not in checked_by_gene, "ADE1 should have no checked GO term"
    assert all(len(systematic_names(f[10])) > 1 for f in gaf_rows if f[2] == "DDR2"), "DDR2 rows should be ambiguous"
    assert not any(not r["Gene start (bp)"] for r in r64_rows), "real R64 has no blank coordinates"
    assert not any(f[3] and "NOT" in f[3].split("|") and f[4] in CHECKED_GO_TERMS for f in gaf_rows), (
        "real GAF has no NOT-qualified annotation of a checked term"
    )
    assert r64_by_gene["YOL162W"][0]["Gene name"] == "" and r64_by_gene["YOL162W"][0]["Strand"] == "1"
    assert r64_by_gene["YOR290C"][0]["Strand"] == "-1"

    # --- fixtures ------------------------------------------------------------
    genes = choose_genes(counts)
    provenance: dict[str, Any] = {}

    def record(path: Path, kind: str, source: str, licence: str, rows: int, **extra: Any) -> None:
        provenance[str(path.relative_to(REPO_ROOT))] = {
            "class": kind,
            "source": source,
            "licence": licence,
            "rows": rows,
            "sha256": sha256_file(path),
            **extra,
        }

    counts_source = (
        "Schurch et al. 2016, RNA 22(6):839-851, doi:10.1261/rna.053959.115, with Gierlinski et al. 2015, "
        f"Bioinformatics 31(22):3625-3630, doi:10.1093/bioinformatics/btv425; counts from "
        f"github.com/bartongroup/profDGE48 at commit {PINNED_COMMIT[:8]}, Preprocessed_data/"
    )
    counts_licence = (
        "MIT (repository LICENCE, copyright 2016 Christian Cole, Marek Gierlinski, Pieta Schofield, "
        "Nicholas Schurch, University of Dundee); raw reads ENA PRJEB5348 under the INSDC policy of free and "
        "unrestricted access; article CC BY 4.0"
    )

    # real counts, 200 genes x 6 samples
    samples = WT_SAMPLES + SNF2_SET_1
    counts_file = FIXTURES / "schurch2016_counts_wt_vs_snf2_200genes.csv"
    write_csv(counts_file, ["Geneid", *samples], [[g, *[count_of(counts, g, s) for s in samples]] for g in genes])
    record(
        counts_file, REAL, counts_source, counts_licence, len(genes),
        samples=samples, selection=f"{len(ROLE_GENES)} genes chosen for test roles plus a fixed-step "
        "systematic sample",
        expected_raw_counts_run=documented_raw_counts_run(counts, genes),
    )

    # real DESeq2 results: single contrast (also the product's precomputed example) and two contrasts
    single = FIXTURES / "schurch2016_deseq2_snf2_vs_wt_200genes.csv"
    write_csv(single, ["Geneid", f"log2FC_{SINGLE_CONTRAST}", f"padj_{SINGLE_CONTRAST}"],
              de_rows(genes, {SINGLE_CONTRAST: contrast_1}))
    wide = FIXTURES / "schurch2016_deseq2_two_contrasts_200genes.csv"
    write_csv(
        wide,
        ["Geneid", f"log2FC_{CONTRAST_1}", f"padj_{CONTRAST_1}", f"log2FC_{CONTRAST_2}", f"padj_{CONTRAST_2}"],
        de_rows(genes, {CONTRAST_1: contrast_1, CONTRAST_2: contrast_2}),
    )
    deseq_note = (
        f"pydeseq2 {pydeseq2.__version__}, design ~condition, every gene kept (no low-count filter), "
        "contrast test against reference, run on all 7,126 genes and then restricted to the 200"
    )
    record(single, REAL_DERIVED, counts_source + "; computed here from the real counts", counts_licence,
           len(genes), computed_with=deseq_note, reference=WT_SAMPLES, test=SNF2_SET_1)
    record(wide, REAL_DERIVED, counts_source + "; computed here from the real counts", counts_licence,
           len(genes), computed_with=deseq_note, reference=WT_SAMPLES,
           contrasts={CONTRAST_1: SNF2_SET_1, CONTRAST_2: SNF2_SET_2})

    # real R64 rows for the 200 genes, in the file's own order
    r64_keep = [row for row in r64_rows if row["Gene stable ID"] in set(genes)]
    r64_file = FIXTURES / "r64_annotation_subset.csv"
    write_csv(r64_file, r64_header, [[row[c] for c in r64_header] for row in r64_keep])
    r64_source = (
        "R64.csv, the project's local copy of the S. cerevisiae R64 annotation from Ensembl (descriptions from SGD); "
        f"sha256 {REFERENCE_FILES['r64'][1]}"
    )
    r64_licence = (
        "Ensembl: 'imposes no restrictions on access to, or use of, the data' (ensembl.org legal page, checked "
        "2026-10-19), with a caveat on third-party data; descriptions are SGD's (yeastgenome.org footer: CC BY 4.0)"
    )
    record(r64_file, REAL_SUBSET, r64_source, r64_licence, len(r64_keep),
           selection="every real R64 row whose Gene stable ID is one of the 200 genes")

    # real GAF rows: the checked terms for the 200 genes, plus every real row of the ambiguous gene DDR2
    gaf_file = FIXTURES / "sgd_gaf_subset.gaf"
    keep_gaf: list[list[str]] = []
    for fields in gaf_rows:
        names = systematic_names(fields[10])
        if (len(names) == 1 and names[0] in set(genes) and fields[4] in CHECKED_GO_TERMS) or fields[2] == "DDR2":
            keep_gaf.append(fields)
    gaf_header = (
        "!gaf-version: 2.2\n"
        "!Rows copied unchanged from the SGD gene association file generated by the Gene Ontology Consortium on "
        "2026-05-21 (sha256 " + REFERENCE_FILES["gaf"][1] + ").\n"
        "!Kept: annotations of the six GO terms Engine 2 checks for the 200 test genes, and every row for DDR2, "
        "whose synonym list is ambiguous.\n"
        "!Gene Ontology Consortium data are licensed CC BY 4.0. See tests/engine2/fixtures/PROVENANCE.json.\n"
    )
    gaf_file.write_text(gaf_header + "".join("\t".join(f) + "\n" for f in keep_gaf), encoding="utf-8")
    record(gaf_file, REAL_SUBSET, "sgd.gaf, GO Consortium annotations for S. cerevisiae distributed with SGD, "
           f"generated 2026-05-21; sha256 {REFERENCE_FILES['gaf'][1]}",
           "Gene Ontology Consortium data and data products: CC BY 4.0 (geneontology.org citation policy, "
           "checked 2026-10-19)", len(keep_gaf), selection="see the header of the file")

    # the project's own verified catalogue: four real rows
    with catalogue_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames is not None
        catalogue_header = list(reader.fieldnames)
        catalogue_rows = [row for row in reader if row["systematic_name"] in CATALOGUE_GENES]
    assert sorted(r["systematic_name"] for r in catalogue_rows) == sorted(CATALOGUE_GENES)
    catalogue_file = FIXTURES / "verified_catalogue_subset.csv"
    write_csv(catalogue_file, catalogue_header, [[r[c] for c in catalogue_header] for r in catalogue_rows])
    catalogue_licence = "the team's own compilation (Apache-2.0 with this repository) of facts from the cited papers"
    record(catalogue_file, REAL_SUBSET, "the project's verified literature catalogue, 4 of its 18 rows, "
           f"unchanged; sha256 {REFERENCE_FILES['catalogue'][1]}", catalogue_licence, len(catalogue_rows),
           statuses={r["systematic_name"]: r["source_type"].split(" ")[0] for r in catalogue_rows})

    # --- real data with exactly one named defect ------------------------------
    def defect(path: Path, source_class: str, what: str, rows: int, based_on: Path) -> None:
        record(path, REAL_WITH_DEFECT, f"{based_on.name}, " + source_class, "as " + based_on.name,
               rows, defect=what, based_on=str(based_on.relative_to(REPO_ROOT)))

    small = genes[:20]
    # duplicate sample name: a real 3-sample subset whose third column is renamed to the first
    dup = DEFECTS / "defect_duplicate_sample_names.csv"
    write_csv(dup, ["Geneid", "WT_rep01", "WT_rep02", "WT_rep01"],
              [[g, count_of(counts, g, "WT_rep01"), count_of(counts, g, "WT_rep02"), count_of(counts, g, "WT_rep03")]
               for g in small])
    defect(dup, "first 20 genes, three wild-type replicates", "the third column is named WT_rep01, the same "
           "as the first (it holds the counts of WT_rep03)", len(small), counts_file)

    # non-integer count: one real count written as a decimal
    non_integer = DEFECTS / "defect_non_integer_count.csv"
    rows_ni = [[g, count_of(counts, g, "WT_rep01"), count_of(counts, g, "WT_rep02")] for g in small]
    original_count = rows_ni[0][1]
    rows_ni[0][1] = f"{original_count}.5"
    write_csv(non_integer, ["Geneid", "WT_rep01", "WT_rep02"], rows_ni)
    defect(non_integer, "first 20 genes, two wild-type replicates",
           f"one count ({small[0]}, WT_rep01) is written as {original_count}.5 instead of {original_count}",
           len(small), counts_file)

    # legacy group-hint row: a real file with a merged hint row above the header
    legacy = DEFECTS / "defect_legacy_group_hint_row.csv"
    legacy.parent.mkdir(parents=True, exist_ok=True)
    body = io.StringIO()
    writer = csv.writer(body, lineterminator="\n")
    writer.writerow(["", "control", "control", "treatment"])
    writer.writerow(["Geneid", "WT_rep01", "WT_rep02", "Snf2_rep01"])
    for g in small:
        writer.writerow([g, count_of(counts, g, "WT_rep01"), count_of(counts, g, "WT_rep02"), count_of(counts, g, "Snf2_rep01")])
    legacy.write_text(body.getvalue(), encoding="utf-8")
    defect(legacy, "first 20 genes, three replicates", "a group-hint row (control, control, treatment) sits above "
           "the header, the legacy layout that Engine 2 refuses", len(small), counts_file)

    # unrecognised contrast columns: real DESeq2 columns renamed
    unrecognised = DEFECTS / "defect_unrecognised_contrast_columns.csv"
    write_csv(unrecognised, ["Geneid", "log2FoldChange_Snf2_vs_WT", "adjusted_pvalue_Snf2_vs_WT"],
              de_rows(small, {"x": contrast_1}))
    defect(unrecognised, "first 20 genes, one contrast", "the columns are named log2FoldChange_* and "
           "adjusted_pvalue_*, which Engine 2 does not recognise as a contrast", len(small), single)

    # R64 with one resolved gene's coordinates blanked
    blank_target = "YAR015W"
    blank = DEFECTS / "defect_r64_blank_coordinates.csv"
    blank_rows = []
    for row in r64_keep:
        values = [row[c] for c in r64_header]
        if row["Gene stable ID"] == blank_target:
            for column in ("Chromosome/scaffold name", "Gene start (bp)", "Gene end (bp)", "Strand"):
                values[r64_header.index(column)] = ""
        blank_rows.append(values)
    write_csv(blank, r64_header, blank_rows)
    defect(blank, "R64 rows for the 200 genes", f"the chromosome, start, end and strand of {blank_target} (ADE1) "
           "are emptied; the real R64 file has no gene without coordinates", len(blank_rows), r64_file)

    # GAF with one real annotation negated
    negated = DEFECTS / "defect_gaf_not_qualifier.gaf"
    negated_lines, flipped = [], False
    for line in gaf_file.read_text(encoding="utf-8").splitlines():
        fields = line.split("\t")
        if not flipped and not line.startswith("!") and fields[2] == "HSP12" and fields[4] == "GO:0006970":
            fields[3] = "NOT"
            flipped = True
        negated_lines.append("\t".join(fields))
    assert flipped
    negated.write_text("\n".join(negated_lines) + "\n", encoding="utf-8")
    defect(negated, "GAF subset", "the qualifier of HSP12's GO:0006970 annotation is NOT; the real file has "
           "no NOT-qualified annotation of any checked term", len(keep_gaf), gaf_file)

    # GAF with one ambiguous real row carrying a checked term
    collision = DEFECTS / "defect_gaf_alias_collision.gaf"
    collision_lines, changed = [], 0
    for line in gaf_file.read_text(encoding="utf-8").splitlines():
        fields = line.split("\t")
        if not line.startswith("!") and fields[2] == "DDR2" and changed == 0:
            fields[4] = "GO:0006970"
            changed += 1
        collision_lines.append("\t".join(fields))
    assert changed == 1
    collision.write_text("\n".join(collision_lines) + "\n", encoding="utf-8")
    defect(collision, "GAF subset", "the GO identifier of one real DDR2 row is replaced by GO:0006970, so that the "
           "row would credit DDR2 with a checked term if it were wrongly indexed (DDR2 is YOL052C-A, whose "
           "synonym list also names YOL053C-A)", len(keep_gaf), gaf_file)

    # catalogue with one entry's status changed
    flipped_status = DEFECTS / "defect_catalogue_secondary_status.csv"
    secondary_text = next(r["source_type"] for r in catalogue_rows if r["source_type"].startswith("secondary"))
    status_rows = []
    for row in catalogue_rows:
        values = [row[c] for c in catalogue_header]
        if row["systematic_name"] == "YOL162W":
            values[catalogue_header.index("source_type")] = secondary_text
        status_rows.append(values)
    write_csv(flipped_status, catalogue_header, status_rows)
    defect(flipped_status, "catalogue subset", "the source type of YOL162W is replaced by a real secondary-entry "
           "text from the same catalogue, because no gene with a secondary entry is significant in this data",
           len(status_rows), catalogue_file)

    # --- the two product examples are the real example files, byte for byte ---------------
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    for old in EXAMPLES.glob("*.csv"):
        old.unlink()
    for source in (counts_file, single):
        (EXAMPLES / source.name).write_bytes(source.read_bytes())

    genes_tested = int(len(contrast_1))
    summary: dict[str, Any] = {
        "genes_in_each_fixture": len(genes),
        "genome_wide_run": {
            "meaning": "the DESeq2 runs were made on all genes of the study before 200 were chosen; these are "
            "the genes passing padj < 0.05 and |log2FC| > 1 in those full runs, not counts within the 200",
            "genes_tested": genes_tested,
            "significant": {
                CONTRAST_1: int(sig_1.sum()),
                CONTRAST_2: int(significant(contrast_2).sum()),
            },
        },
        "roles": ROLE_GENES,
    }
    (FIXTURES / "PROVENANCE.json").write_text(
        json.dumps({"built_with": "python -m tests.engine2.build_fixtures", "summary": summary, "files": provenance},
                   indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {len(provenance)} fixtures from {genes_tested} genes tested")


if __name__ == "__main__":
    main()
