"""Build the upload-ready folder of Engine 2's out-of-git data files, outside the repository.

Nothing is uploaded and no token is asked for: the folder is prepared for a team member to review and upload by hand to the team's Zenodo
deposit. It holds the files a clean clone needs and that the team's existing draft does not yet list by name, a manifest with sizes and
SHA-256 checksums, a licence note per file, and a README written for a reader with high-school biology.

Run from the repository root: `python scripts/build_zenodo_package.py [DESTINATION]` (default ~/synova-zenodo-engine2).
The source files are read from Data/ and checked against the SHA-256 values the Engine 2 fixture build pins.
"""

from __future__ import annotations

import csv
import hashlib
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "Data"

# name in Data/, SHA-256 pinned in tests/engine2/build_fixtures.py, source, licence, what Engine 2 uses it for, whether the draft lists it by name
FILES = (
    {
        "name": "sgd.gaf",
        "sha256": "e70470bd8a968fd2b3c0818906b30bd8966622d366407de40c36f5ebccf4d0db",
        "source": "Gene Ontology Consortium and the Saccharomyces Genome Database, archived release 2026-05-19 (http://release.geneontology.org/2026-05-19/annotations/sgd.gaf.gz, decompressed; date-generated 2026-05-21)",
        "licence": "CC BY 4.0 (the Gene Ontology Consortium's data licence; cite the Consortium and SGD)",
        "use": "Engine 2 layer 3: matching genes to Gene Ontology terms",
        "in_draft": "not listed",
    },
    {
        "name": "literature_gene_catalog (2).csv",
        "sha256": "02e518fa6254708e22336342bec265d098f0cb4648dc61de21a66f46bdc1a691",
        "source": "The team's own hand-built literature catalogue of genes with a published ethanol or stress-tolerance experiment, drawn from Chen et al. 2025, Wang et al. 2022 and Tsegaye et al. 2024",
        "licence": "[TODO: licence to be chosen by the team; the entries quote published papers, each cited in its own row]",
        "use": "Engine 2 layer 4: the literature catalogue",
        "in_draft": "not listed",
    },
)
CHECK_AGAINST_DRAFT = (
    {
        "name": "R64.csv",
        "sha256": "3f6f65fcdb1301bf48923b4de27b00b837d66e66c26fa23ef83fb3f5755acb81",
        "source": "S. cerevisiae R64 gene annotation exported from Ensembl Fungi (descriptions are SGD's)",
        "licence": "Ensembl: \"imposes no restrictions on access to, or use of, the data provided\" (ensembl.org/info/about/legal/disclaimer.html, read 2026-10-20)",
        "use": "Engine 2 layer 1: translating gene identifiers into systematic names, names and descriptions",
        "in_draft": "listed by name inside Metadata.zip; its checksum could not be compared, because the draft's files are not on this machine",
    },
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def build(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    rows = []
    for entry in FILES + CHECK_AGAINST_DRAFT:
        source = DATA / entry["name"]
        found = sha256(source)
        if found != entry["sha256"]:
            raise SystemExit(f"{source}: SHA-256 {found} does not match the pinned {entry['sha256']}")
        if entry in FILES:
            shutil.copyfile(source, destination / entry["name"])
        rows.append({**entry, "bytes": source.stat().st_size, "included": "yes" if entry in FILES else "no: compare with the draft first"})
    with (destination / "MANIFEST.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["name", "bytes", "sha256", "included", "in_draft", "source", "licence", "use"])
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in writer.fieldnames or []})
    (destination / "SHA256SUMS").write_text("".join(f"{r['sha256']}  {r['name']}\n" for r in rows), encoding="utf-8")
    licences = ["# Licence notes, one per file\n"]
    for r in rows:
        licences.append(f"## {r['name']}\n\n- Source: {r['source']}\n- Licence: {r['licence']}\n")
    (destination / "LICENCES.md").write_text("\n".join(licences), encoding="utf-8")
    (destination / "README.md").write_text(README.format(files="\n".join(f"- `{r['name']}` ({r['bytes']:,} bytes): {r['use']}." for r in rows if r['included'] == 'yes')), encoding="utf-8")
    print(f"Wrote {destination}")


README = """# SYNOVA Engine 2: reference data files

These are the files that SYNOVA's Engine 2 needs and that are too large, or not ours to put in the code repository. SYNOVA is the
software tool of iGEM Team Al-Nahrain-IRAQ 2026. Engine 2 takes a yeast RNA-seq experiment (a count of how active each gene was) and ranks
the genes that changed, showing what is already known about each one; the files here are the reference lists it looks genes up in.

## What is here

{files}

`MANIFEST.csv` gives every file's size, its SHA-256 checksum (a fingerprint: if one letter of the file changes, the fingerprint changes),
where it came from, its licence and what Engine 2 uses it for. `SHA256SUMS` can be checked with `sha256sum -c SHA256SUMS`.

## What is not here

`R64.csv`, the gene annotation, is listed in the manifest but not included, because the team's earlier Zenodo draft already holds a file of
that name inside `Metadata.zip`. Compare its checksum with the one in the manifest before relying on it; if they differ, add this project's
copy to the deposit.

## How to use them

Copy the files into a folder called `Data/` in a clean clone of the code repository, or point the environment variables
`ENGINE2_R64_PATH`, `ENGINE2_GAF_PATH` and `ENGINE2_CATALOG_PATH` at them, and see `docs/DATA.md`, \\"Obtaining Engine 2's data files\\".
The deposit's address is [TODO: Zenodo DOI]; do not cite it as resolving until the team confirms that it is published.

## What these files cannot tell you

They are reference lists, not results: a gene's description or Gene Ontology term says what is known about the gene in general, not that it
matters for ethanol in your experiment.
"""

if __name__ == "__main__":
    build(Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "synova-zenodo-engine2")
