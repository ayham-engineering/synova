"""Build the committed list of this team's RT-qPCR primer pairs from the team's browser prototype, synova-v7.

Source: synova-v7 data/config/sequence_reference.json, the `primers` list, compiled by the team on 2026-10-06 (the prototype's
`primer_provenance`): published pairs, each with its paper and DOI, and pairs the team designed for this project and has not tested
(status designed_here). Copyright iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0 (this repository's licence and the prototype's). The primer
sequences of published pairs are facts from the cited papers. Copied unmodified apart from format.

Run: `python -m tests.labdata.build_primer_fixture <path to sequence_reference.json>`.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

OUT = Path(__file__).parent / "fixtures" / "team_qpcr_primers.csv"


def build(source: Path) -> None:
    data = json.loads(source.read_text(encoding="utf-8"))
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["gene", "forward", "reverse", "status", "source", "doi", "note"])
        for p in data["primers"]:
            writer.writerow([p["gene"], p["forward"], p["reverse"], p["status"], p["source"], p["doi"], p["note_en"]])
    print(OUT.name, hashlib.sha256(OUT.read_bytes()).hexdigest(), "source", hashlib.sha256(source.read_bytes()).hexdigest())


if __name__ == "__main__":
    build(Path(sys.argv[1]))
