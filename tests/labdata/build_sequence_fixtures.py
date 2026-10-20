"""Build the committed subset of real Ensembl coding sequences used to test the primer and sequence tools.

Source: Ensembl Genomes Fungi release 63, Saccharomyces_cerevisiae.R64-1-1.cds.all.fa.gz (assembly R64-1-1), pinned by SHA-256 in
labdata/sequence/reference.py. Ensembl "imposes no restrictions on access to, or use of, the data provided"
(https://www.ensembl.org/info/about/legal/disclaimer.html, read 2026-10-20). The records are copied unmodified, header and sequence.

The subset holds this team's panel genes and reference genes, and the paralogue families that make an off-target check meaningful: every
HXT gene the release names (HXT1 to HXT11 and HXT13 to HXT17; HXT12 has no coding-sequence record in this release), PDC5 and PDC6 beside
PDC1, ADH2 to ADH5 beside ADH1, and ALD2 to ALD5 beside ALD6. The script stops if any listed gene is missing from the Ensembl file or appears
twice, which is how each list is checked against Ensembl, and it records the full file's checksum and the subset's own.

Run from the repository root: `python -m tests.labdata.build_sequence_fixtures [path to the .fa.gz]`; without a path it uses the installed
reference (`make reference`).
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

from labdata.sequence import reference as ref

FIXTURES = Path(__file__).parent / "fixtures"
OUT = FIXTURES / "ensembl_r64_cds_subset.fa"
PANEL = ("GPD1", "GPD2", "SSK1", "ADH1", "PDC1", "HXT1", "HXT7", "ALD6")
REFERENCE_GENES = ("ALG9", "TAF10", "UBC6", "TFC1")
OTHERS = ("MKT1",)
PARALOGUES = (
    tuple(f"HXT{i}" for i in (2, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14, 15, 16, 17))
    + ("PDC5", "PDC6", "ADH2", "ADH3", "ADH4", "ADH5", "ALD2", "ALD3", "ALD4", "ALD5")
)
WANTED = PANEL + REFERENCE_GENES + OTHERS + PARALOGUES


def build(path: Path) -> None:
    raw = gzip.open(path, "rt", encoding="ascii").read()
    full_sha = ref.sha256_of(path)
    if full_sha != ref.SHA256:
        raise SystemExit(f"{path} is not the pinned file: {full_sha}")
    blocks: dict[str, str] = {}
    for block in raw.split("\n>"):
        text = block if block.startswith(">") else ">" + block
        for record in ref.parse_cds_fasta(text):
            if record.symbol in WANTED:
                if record.symbol in blocks:
                    raise SystemExit(f"{record.symbol} appears twice in the Ensembl file")
                blocks[record.symbol] = text.rstrip("\n") + "\n"
    missing = [g for g in WANTED if g not in blocks]
    if missing:
        raise SystemExit(f"These listed genes are not in the Ensembl file: {', '.join(missing)}")
    FIXTURES.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(blocks[g] for g in WANTED), encoding="ascii")
    print(f"{OUT.name}: {len(blocks)} records, sha256 {hashlib.sha256(OUT.read_bytes()).hexdigest()}; full file sha256 {full_sha}")
    print(json.dumps({"genes": list(WANTED)}))


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ref.reference_path())
