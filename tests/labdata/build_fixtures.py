"""Build the Trivellin et al. (2023) raw-curve fixtures used to check the µmax method.

Real data, unmodified apart from format: two strains' first-cultivation growth-profiler curves
(green values, one column per well, time in minutes), the plate legend that names each well's
condition, and the µmax each well was given in the authors' processed table. Taken from
github.com/cectri/Robustness_Trade-offs at the pinned commit below (MIT licence, copyright 2023
cectri; the article is CC BY 4.0). Every source file is checked against a SHA-256 before use.

Run from the repository root: `python -m tests.labdata.build_fixtures [--upstream-dir DIR]`.
Without --upstream-dir the pinned commit's archive is downloaded.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import tarfile
import urllib.request
from pathlib import Path

import pandas as pd

PINNED_COMMIT = "923a2e872c216c058886bb0678197bf68632dd64"
UPSTREAM_REPO = "https://github.com/cectri/Robustness_Trade-offs"
ARCHIVE_URL = f"{UPSTREAM_REPO}/archive/{PINNED_COMMIT}.tar.gz"

FIXTURES = Path(__file__).parent / "fixtures"
STRAINS = {"CENPK7D": "CEN.PK113-7D", "ETRED": "Ethanol Red"}
# The held-out strain of the pre-registered check (ENGINEERING_v2.md cycle 22, step 4): the first of the pinned commit's 24 strain
# codes by ASCII sort after CENPK7D and ETRED, chosen before its data were opened. Kept in its own files so that the two strains above
# keep the fixtures their tests were written for.
HELD_OUT = {"LBCM1001": "LBCM1001"}

# SHA-256 of each upstream file this script reads, so the same inputs give the same fixtures.
SOURCE_SHA256 = {
    "growth_data_1/CENPK7D_1.xlsx": "b067bf1e90c30c07d8099e13adaccfd16e245d93b10b537a35fc0f2e6ffd24ca",
    "growth_data_1/ETRED_1.xlsx": "419a77c0e43c79952f520e2bb2d2a36818804cf2b0c177ffc551550a671d3f71",
    "plate_layout/plate_legend.xlsx": "c80f05bc0a30995e5c591c4e77d870a5a20aadf3347a9951ac46cba592aaa7e6",
    "processed_data/CENPK7D_phenotype.csv": "43f9011610338ccad0f134af3fab3a0d0db8b1d5f94e8439c6d957e42f857990",
    "processed_data/ETRED_phenotype.csv": "82beaec0a35d911b5a0191b11f9f385f5c766b8ef87929e615f6a7262e027f6e",
    "growth_data_1/LBCM1001_1.xlsx": "711441e4d1117faa14f749543e5f319cd315266f1c5899888c5bdac8e1ac55c1",
    "processed_data/LBCM1001_phenotype.csv": "e8e32fc30ef0836cd0ab74437a90db1eccbb429422aed018423e2534e4a9702c",
}
LICENCE_SOURCE = "LICENSE"


def _read_sources(upstream_dir: Path | None) -> dict[str, bytes]:
    wanted = [*SOURCE_SHA256, LICENCE_SOURCE]
    if upstream_dir is not None:
        return {name: (upstream_dir / name).read_bytes() for name in wanted}
    with urllib.request.urlopen(ARCHIVE_URL) as response:
        archive = tarfile.open(fileobj=io.BytesIO(response.read()), mode="r:gz")
    root = f"Robustness_Trade-offs-{PINNED_COMMIT}/"
    sources = {}
    for name in wanted:
        member = archive.extractfile(root + name)
        if member is None:
            raise FileNotFoundError(name)
        sources[name] = member.read()
    return sources


def build(upstream_dir: Path | None = None) -> None:
    sources = _read_sources(upstream_dir)
    for name, expected in SOURCE_SHA256.items():
        found = hashlib.sha256(sources[name]).hexdigest()
        if found != expected:
            raise ValueError(f"{name} is not the pinned file: {found}")

    legend = pd.read_excel(io.BytesIO(sources["plate_layout/plate_legend.xlsx"]))
    wells = list(legend["well"])
    FIXTURES.mkdir(parents=True, exist_ok=True)
    legend.to_csv(FIXTURES / "trivellin_plate_legend.csv", index=False)

    published = []
    for code in STRAINS:
        curves = pd.read_excel(io.BytesIO(sources[f"growth_data_1/{code}_1.xlsx"]), sheet_name="GV")
        # One upstream file spells its time column "time " with a trailing space.
        curves = curves.rename(columns=lambda name: str(name).strip())
        # The authors drop the empty wells H4 to H12, which the legend does not list either.
        curves = curves[["time", *wells]]
        if curves.isna().any().any():
            raise ValueError(f"{code}: missing values in the curves")
        curves.to_csv(FIXTURES / f"trivellin_{code.lower()}_cultivation1_gv.csv", index=False)

        table = pd.read_csv(io.BytesIO(sources[f"processed_data/{code}_phenotype.csv"]))
        table = table.rename(columns={"µmax": "umax_published"})
        if list(table["well"]) != wells:
            raise ValueError(f"{code}: processed table wells differ from the legend")
        published.append(table[["strain", "well", "condition", "replicate", "umax_published"]])
    pd.concat(published).to_csv(FIXTURES / "trivellin_published_umax.csv", index=False)

    held_out = []
    for code in HELD_OUT:
        curves = pd.read_excel(io.BytesIO(sources[f"growth_data_1/{code}_1.xlsx"]), sheet_name="GV")
        curves = curves.rename(columns=lambda name: str(name).strip())
        curves = curves[["time", *wells]]
        if curves.isna().any().any():
            raise ValueError(f"{code}: missing values in the curves")
        curves.to_csv(FIXTURES / f"trivellin_{code.lower()}_cultivation1_gv.csv", index=False)
        table = pd.read_csv(io.BytesIO(sources[f"processed_data/{code}_phenotype.csv"])).rename(columns={"µmax": "umax_published"})
        if list(table["well"]) != wells:
            raise ValueError(f"{code}: processed table wells differ from the legend")
        held_out.append(table[["strain", "well", "condition", "replicate", "umax_published"]])
    pd.concat(held_out).to_csv(FIXTURES / "trivellin_heldout_published_umax.csv", index=False)

    (FIXTURES / "LICENSE-Trivellin").write_bytes(sources[LICENCE_SOURCE])

    contents = {
        "trivellin_cenpk7d_cultivation1_gv.csv": "CEN.PK113-7D, first cultivation: time in minutes and the green value of each of the 87 wells on the plate legend (87 rows, one every 30 minutes).",
        "trivellin_etred_cultivation1_gv.csv": "Ethanol Red, first cultivation, same columns (96 rows at irregular intervals).",
        "trivellin_lbcm1001_cultivation1_gv.csv": "LBCM1001, the held-out strain of the pre-registered check, first cultivation, same columns as the two files above.",
        "trivellin_heldout_published_umax.csv": "The µmax the authors' processed table gives each well of LBCM1001; 0 marks a well they called no growth.",
        "trivellin_plate_legend.csv": "Each well's condition, replicate and group, as the authors give it.",
        "trivellin_published_umax.csv": "The µmax the authors' processed table gives each well of the two strains; 0 marks a well they called no growth (fit r² below 0.985).",
    }
    files = {
        name: {"sha256": hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest(), "content": text}
        for name, text in contents.items()
    }
    record = {
        "class": "real (the authors' raw growth-profiler curves and their published µmax, unmodified apart from format and dropping the empty wells H4 to H12 the authors also drop)",
        "source": "Trivellin C, Rugbjerg P, Olsson L (2023), Life Science Alliance 7(1):e202302215, doi:10.26508/lsa.202302215; growth_data_1/, plate_layout/ and processed_data/ of github.com/cectri/Robustness_Trade-offs at the commit below",
        "licence": "MIT (the upstream repository's LICENSE, copyright 2023 cectri, kept beside the data as LICENSE-Trivellin); the article is CC BY 4.0. The repository names no separate data licence and the MIT text refers to software and documentation: the same reading ADR-0007 relies on for the processed table.",
        "upstream_repo": UPSTREAM_REPO,
        "upstream_commit": PINNED_COMMIT,
        "source_sha256": SOURCE_SHA256,
        "built_with": "python -m tests.labdata.build_fixtures",
        "files": files,
    }
    (FIXTURES / "PROVENANCE.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream-dir", type=Path, default=None)
    build(parser.parse_args().upstream_dir)
