"""Build the committed Trivellin et al. (2023) phenotype table.

Fetches github.com/cectri/Robustness_Trade-offs at a pinned commit and
writes one row per strain x condition x replicate to `data/`, applying the
paper's own preprocessing (`scripts/Preprocessing.Rmd`) exactly:

- lag = 0 becomes NA;
- whole wells are dropped where Yx > 0.61, Yp > 0.61, CDW > 39.65 g/L, or
  any of those three is NA (dplyr `filter()` drops NA rows).

The no-growth flag (umax = 0) is computed before preprocessing. umax2 is
excluded. This committed table is the documented exception in ADR-0007;
the wells the filters drop are listed in docs/DATA.md.

Run from the repo root: `python -m strains.build_trivellin_table`.
"""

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

DATA_DIR = Path(__file__).parent / "data"
TABLE_PATH = DATA_DIR / "trivellin_phenotypes.csv"
PROVENANCE_PATH = DATA_DIR / "trivellin_phenotypes.provenance.json"
LICENSE_PATH = DATA_DIR / "LICENSE-Trivellin"

# Preprocessing.Rmd: theoretical aerobic yield on glucose 0.51 + 0.1, and the
# biomass that yield allows from 65 g/L glucose.
MAX_YIELD = 0.61
MAX_CDW_G_PER_L = 39.65

PHENOTYPES = ["CDW", "Yx", "Yp", "umax", "lag"]

CHEMICALS = {
    "Glu": "glucose",
    "Gal": "galactose",
    "Man": "mannose",
    "Xyl": "xylose",
    "Ara": "arabinose",
    "EtOH": "ethanol",
    "NaCl": "NaCl",
    "AcAcid": "acetic acid",
    "FrAcid": "formic acid",
    "LacAcid": "lactic acid",
    "LevAcid": "levulinic acid",
    "HMF": "HMF",
    "Furf": "furfural",
    "Van": "vanillin",
}

STRAIN_CATEGORIES = {"lab": "lab", "ind": "industrial", "LBCM": "culture-collection"}


def _fetch_archive() -> tarfile.TarFile:
    with urllib.request.urlopen(ARCHIVE_URL) as response:
        return tarfile.open(fileobj=io.BytesIO(response.read()), mode="r:gz")


def _member(archive: tarfile.TarFile, relative: str) -> bytes:
    name = f"Robustness_Trade-offs-{PINNED_COMMIT}/{relative}"
    extracted = archive.extractfile(name)
    if extracted is None:
        raise FileNotFoundError(name)
    return extracted.read()


def _condition_metadata(archive: tarfile.TarFile) -> pd.DataFrame:
    sugars = pd.read_excel(
        io.BytesIO(_member(archive, "plate_layout/sugar_initial_concentration.xlsx"))
    )
    meta = sugars.drop_duplicates("condition")[
        ["condition", "group", "glu_conc", "other_sugar_conc"]
    ].copy()
    prefix_and_dose = meta["condition"].str.split("_", expand=True)
    meta["chemical"] = prefix_and_dose[0].map(CHEMICALS)
    meta["concentration_g_per_l"] = prefix_and_dose[1].astype(float)
    if meta["chemical"].isna().any():
        raise ValueError(f"unmapped chemical in {list(meta['condition'])}")
    meta = meta.rename(columns={
        "glu_conc": "initial_glucose_g_per_l",
        "other_sugar_conc": "initial_other_sugar_g_per_l",
    })
    meta["dose"] = meta.groupby("chemical")["concentration_g_per_l"].transform(_dose_labels)
    return meta


def _dose_labels(concentrations: pd.Series) -> pd.Series:
    labels = {2: ["low", "high"], 3: ["low", "mid", "high"]}[len(concentrations)]
    ranks = concentrations.rank(method="first").astype(int) - 1
    return ranks.map(lambda r: labels[r])


def build(archive: tarfile.TarFile) -> pd.DataFrame:
    root = f"Robustness_Trade-offs-{PINNED_COMMIT}/"
    strain_files = sorted(
        name.removeprefix(root)
        for name in archive.getnames()
        if name.startswith(root + "processed_data/") and name.endswith("_phenotype.csv")
    )
    raw = pd.concat(
        pd.read_csv(io.BytesIO(_member(archive, f))) for f in strain_files
    ).rename(columns={"µmax": "umax"})

    # A missing umax would silently read as "grew"; stop instead.
    if raw["umax"].isna().any():
        missing = raw.loc[raw["umax"].isna(), ["strain", "condition", "well"]]
        raise ValueError(f"umax missing upstream, cannot flag no growth:\n{missing}")
    # Flag no growth before preprocessing, which turns lag = 0 into NA.
    raw["no_growth"] = raw["umax"] == 0
    raw["lag"] = raw["lag"].mask(raw["lag"] == 0)
    # A NaN comparison is False, so NA in Yx, Yp or CDW drops the well, as
    # dplyr's filter() does.
    kept = raw[
        (raw["Yx"] <= MAX_YIELD) & (raw["Yp"] <= MAX_YIELD) & (raw["CDW"] <= MAX_CDW_G_PER_L)
    ]

    # The phenotype files carry `group` too; joining on it fails the build
    # if they disagree with the plate layout.
    table = kept.merge(
        _condition_metadata(archive), on=["condition", "group"],
        how="left", indicator=True, validate="many_to_one",
    )
    if (table.pop("_merge") != "both").any():
        raise ValueError("phenotype group disagrees with plate layout")
    table["strain_category"] = table["strain_type"].map(STRAIN_CATEGORIES)
    columns = [
        "strain", "strain_category", "condition", "chemical", "dose",
        "concentration_g_per_l", "group", "initial_glucose_g_per_l",
        "initial_other_sugar_g_per_l", "well",
        "replicate", "no_growth", *PHENOTYPES,
    ]
    return table[columns].sort_values(["strain", "condition", "replicate"])


def main() -> None:
    archive = _fetch_archive()
    DATA_DIR.mkdir(exist_ok=True)
    build(archive).to_csv(TABLE_PATH, index=False)
    table_sha256 = hashlib.sha256(TABLE_PATH.read_bytes()).hexdigest()
    LICENSE_PATH.write_bytes(_member(archive, "LICENSE"))
    PROVENANCE_PATH.write_text(json.dumps({
        "upstream_repo": UPSTREAM_REPO,
        "upstream_commit": PINNED_COMMIT,
        "table_sha256": table_sha256,
        "citation": "Trivellin et al. (2023), Life Science Alliance 7(1) e202302215",
        "doi": "10.26508/lsa.202302215",
        "license": "MIT (see LICENSE-Trivellin)",
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
