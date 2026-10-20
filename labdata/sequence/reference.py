"""The Ensembl reference coding sequences: where they come from, how they are installed and checked, and how they are read.

The reference is one pinned release of the *Saccharomyces cerevisiae* coding sequences (assembly R64-1-1) from Ensembl Genomes Fungi,
release 63. It is downloaded by `make reference` (which runs `python -m labdata.sequence.reference`), checked against the SHA-256 below,
and kept in `Data/reference/`, which stays out of git. Without it the app says it is not installed and how to install it. Ensembl says it
"imposes no restrictions on access to, or use of, the data provided" (https://www.ensembl.org/info/about/legal/disclaimer.html, read
2026-10-20); the file's records are unmodified Ensembl records.

The release and checksum were first recorded by the team's browser prototype synova-v7 (2026-10-12); the checksum was reproduced here on
2026-10-20 by a fresh download.
"""

from __future__ import annotations

import gzip
import hashlib
import os
import re
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ASSEMBLY = "R64-1-1"
RELEASE = "Ensembl Genomes Fungi release 63"
URL = "https://ftp.ensemblgenomes.ebi.ac.uk/pub/fungi/release-63/fasta/saccharomyces_cerevisiae/cds/Saccharomyces_cerevisiae.R64-1-1.cds.all.fa.gz"
SHA256 = "159651a0141d5302c0541c33651fce5c067a47731eabc0955911a6fedd5d296d"
FILE_NAME = "Saccharomyces_cerevisiae.R64-1-1.cds.all.fa.gz"
PATH_ENV = "LABDATA_REFERENCE_PATH"
INSTALL_HINT = "Install it once with `make reference` (it downloads about 4 MB from Ensembl and checks its SHA-256), then reload this page."


class ReferenceMissing(Exception):
    """The reference is not installed. The message says how to install it."""


class ReferenceCorrupt(Exception):
    """The reference file is not the pinned release. The message says what to do."""


@dataclass(frozen=True)
class CdsRecord:
    systematic: str
    symbol: str  # the Ensembl gene_symbol, or "" for a gene without one
    chromosome: str
    start: int
    end: int
    strand: int
    cds: str

    @property
    def intronless(self) -> bool:
        """A gene whose genomic span equals its coding length has no intron, which the assembly search relies on."""
        return self.end - self.start + 1 == len(self.cds)

    @property
    def name(self) -> str:
        return self.symbol or self.systematic


def reference_path() -> Path:
    return Path(os.environ.get(PATH_ENV) or Path(__file__).resolve().parents[2] / "Data" / "reference" / FILE_NAME)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def verify(path: Path) -> None:
    found = sha256_of(path)
    if found != SHA256:
        raise ReferenceCorrupt(f"{path} has SHA-256 {found}, not the pinned {SHA256}. Delete it and run `make reference` again.")


_HEADER = re.compile(r"^>(\S+)\s+cds\s+chromosome:([^:]+):([^:]+):(\d+):(\d+):(-?1)\s+gene:(\S+)(.*)$")
_SYMBOL = re.compile(r"gene_symbol:(\S+)")


def parse_cds_fasta(text: str) -> list[CdsRecord]:
    """Read Ensembl coding-sequence FASTA: `>YPL071C_mRNA cds chromosome:R64-1-1:XVI:420048:420518:-1 gene:YPL071C ... gene_symbol:X`."""
    records: list[CdsRecord] = []
    header: str | None = None
    chunks: list[str] = []

    def flush() -> None:
        if header is None:
            return
        m = _HEADER.match(header)
        if m is None:
            raise ReferenceCorrupt(f"A record header is not in Ensembl's format: {header[:80]}")
        _, _, chrom, start, end, strand, gene, rest = m.groups()
        sym = _SYMBOL.search(rest)
        records.append(CdsRecord(gene, sym.group(1) if sym else "", chrom, int(start), int(end), int(strand), "".join(chunks).upper()))

    for line in text.splitlines():
        if line.startswith(">"):
            flush()
            header, chunks = line, []
        else:
            chunks.append(line.strip())
    flush()
    return records


def load_reference(path: Path | None = None, check: bool = True) -> list[CdsRecord]:
    """The pinned reference, or ReferenceMissing with how to install it. A plain-text FASTA (the committed subset) is read as it is."""
    path = path or reference_path()
    if not path.is_file():
        raise ReferenceMissing(f"The Ensembl reference sequences are not installed (looked for {path}). {INSTALL_HINT}")
    if path.suffix == ".gz":
        if check:
            verify(path)
        with gzip.open(path, "rt", encoding="ascii") as handle:
            return parse_cds_fasta(handle.read())
    return parse_cds_fasta(path.read_text(encoding="ascii"))


def download(destination: Path | None = None) -> Path:
    destination = destination or reference_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file():
        try:
            verify(destination)
            print(f"{destination} is already installed and matches the pinned SHA-256.")
            return destination
        except ReferenceCorrupt:
            destination.unlink()
    with urllib.request.urlopen(URL, timeout=120) as response:  # noqa: S310 - the pinned Ensembl address above
        data = response.read()
    found = hashlib.sha256(data).hexdigest()
    if found != SHA256:
        raise ReferenceCorrupt(f"The download has SHA-256 {found}, not the pinned {SHA256}; it was not saved. Check your network or the release.")
    destination.write_bytes(data)
    print(f"Installed {destination} ({len(data):,} bytes, SHA-256 verified).")
    return destination


if __name__ == "__main__":
    try:
        download()
    except (ReferenceCorrupt, OSError) as error:
        print(f"make reference failed: {error}", file=sys.stderr)
        sys.exit(1)
