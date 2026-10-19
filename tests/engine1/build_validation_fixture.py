"""Build tests/engine1/fixtures/vanaalst2023_ime324_batch.csv from the paper's Additional file 3.

Source: van Aalst ACA, Jansen MLA, Mans R, Pronk JT (2023), "Quantification and mitigation of byproduct formation
by low-glycerol-producing Saccharomyces cerevisiae strains containing Calvin-cycle enzymes", Biotechnology for
Biofuels and Bioproducts, doi:10.1186/s13068-023-02329-9, Additional file 3 (13068_2023_2329_MOESM3_ESM.xlsx):
measured OD, dry weight, glucose, ethanol, glycerol and acetate of two independent duplicate anaerobic batch
bioreactor cultures of the reference strain IME324 on 20 g/L glucose. The article and its additional files are CC BY 4.0.

Run: python -m tests.engine1.build_validation_fixture <path to the xlsx>. The values are copied unchanged; only the
growth-and-metabolites block of the 'IME324 R1' and 'IME324 R2' sheets is kept and the two replicates are stacked.
"""

from __future__ import annotations

import csv
import hashlib
import pathlib
import sys

import openpyxl

OUT = pathlib.Path(__file__).parent / "fixtures" / "vanaalst2023_ime324_batch.csv"
COLUMNS = ("time_h", "OD", "dry_weight_g_per_l", "glucose_mM", "ethanol_mM", "ethanol_corrected_mM", "glycerol_mM", "acetate_mM")


def build(xlsx: pathlib.Path) -> None:
    book = openpyxl.load_workbook(xlsx, data_only=True, read_only=True)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("replicate",) + COLUMNS)
        for replicate in ("R1", "R2"):
            started = False
            for row in book[f"IME324 {replicate}"].iter_rows(max_col=8, values_only=True):
                if row[0] == "time" and not started:
                    started = True
                    continue
                if started:
                    if not isinstance(row[0], (int, float)):
                        break
                    writer.writerow((replicate,) + tuple(row))
    print(OUT, hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == "__main__":
    build(pathlib.Path(sys.argv[1]))
