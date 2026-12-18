# Data layout and pipeline notes

What the project's data files are, where they live, and how the exploratory
notebooks and the committed Strain comparison table were produced. For what
the tool does and how to run it, see [README.md](../README.md); for the
engines' design, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Where the data lives

- Raw and intermediate data sit in `Data/`, which is git-ignored. Data files
  stay out of git and are destined for Zenodo (the team's Zenodo record holds some of them; see "Obtaining Engine 2's data files" below, which gives its DOI). The only
  exceptions are the Strain comparison table and its test fixture below
  (ADR-0007), and the small real test fixtures and example files described
  in "Test fixtures and example files" (ADR-0009).
- Dependencies for the whole repository, notebooks included, are pinned in
  the root `requirements.txt`.
- The notebooks in `experiments/` were first run in Google Colab with data
  read from a Drive path. When running them locally, point those paths at
  `Data/`.

## Obtaining Engine 2's data files

Engine 2 reads three reference files that are not in git. The tests and the two example files do not need them (they use small real subsets
committed with the scripts that built them), so this matters only for running Engine 2 on real data and for rebuilding the fixtures.

| File | Bytes | SHA-256 | Source | Licence |
|---|---|---|---|---|
| `R64.csv` | 2,421,455 | `3f6f65fcdb1301bf48923b4de27b00b837d66e66c26fa23ef83fb3f5755acb81` | S. cerevisiae R64 annotation exported from Ensembl Fungi (descriptions are SGD's) | Ensembl states it "imposes no restrictions on access to, or use of, the data provided" |
| `sgd.gaf` | 24,550,099 | `e70470bd8a968fd2b3c0818906b30bd8966622d366407de40c36f5ebccf4d0db` | Gene Ontology Consortium and SGD, archived release 2026-05-19, `sgd.gaf.gz` decompressed (date-generated 2026-05-21) | CC BY 4.0 |
| `literature_gene_catalog (2).csv` | 8,703 | `02e518fa6254708e22336342bec265d098f0cb4648dc61de21a66f46bdc1a691` | the team's own literature catalogue (rows cite Chen et al. 2025, Wang et al. 2022, Tsegaye et al. 2024) | not yet chosen by the team |

Where to get them: the team's Zenodo record is https://doi.org/10.5281/zenodo.23533297 (the record was published on 2026-10-18 as version 1, and version v3 was published on 2026-10-21). It holds `R64.csv` (inside `Metadata.zip`) and `sgd.gaf`. The literature catalogue is not published in the record, because the team has not chosen its licence, so it must come from a team member, and Engine 2's test fixtures cannot be rebuilt from a clean clone yet. Copy them into `Data/` or point `ENGINE2_R64_PATH`, `ENGINE2_GAF_PATH` and `ENGINE2_CATALOG_PATH` at them, and check them with `sha256sum`. `sgd.gaf` can also be downloaded without Zenodo: `python -m tests.engine2.build_fixtures` fetches it from `http://release.geneontology.org/2026-05-19/annotations/sgd.gaf.gz` (the compressed file's SHA-256 is `f9c603d5fc358d7a2fa3dc6cd8d354d0723a13e1dfa92e608091d11943d4559e`) and checks both checksums, and rebuilding the fixtures this way reproduced the committed ones byte for byte. `R64.csv` is an Ensembl BioMart export and has no versioned address that returns the same bytes.

The team's Zenodo record was compared with what a clean clone needs, first for version 1 (2026-10-18) and again for version v3 (2026-10-21). In v3, the `R64.csv` inside `Metadata.zip` (which also holds `ethanol yeild.csv`) has the size and SHA-256 pinned above, and so does `sgd.gaf` (both checked on 2026-10-21 against the files downloaded from the record). `RNA_SNPs.zip`, `Gene exprassion counts.zip` (spelled that way on the record) and `DESeq2_Experimental_model.zip` hold the team's RNA-seq inputs and results, which Engine 2 does not need from a clean clone; the record's other files are `exp1_colab.ipynb`, `exp6_deseq2_code_reconstructed.py` and `README(1).txt`. The record says that its table `exp6 DESeq2.csv` could not be reproduced and that the other, `exp1 DESeq2.csv`, is unreviewed. Version 1 did not list `sgd.gaf` or the catalogue; v3 lists `sgd.gaf` and still not the catalogue. `python scripts/build_zenodo_package.py` builds, outside the repository, an upload-ready folder of `sgd.gaf` and the catalogue with a manifest, checksums and a licence note per file (default `~/synova-zenodo-engine2/`); the script uploads nothing.

### What Engine 2 does when a full file is not installed

Engine 2 no longer fails when one of the three files above is absent. It reads, instead, small real subsets of the same sources, committed under `engine2/data/fallback/`:

| File (in `engine2/data/fallback/`) | Bytes | Rows | SHA-256 | Source | Licence |
|---|---|---|---|---|---|
| `r64_annotation_subset.csv` | 69,101 | 199 | `01021585fcf90ebd07eeec69ea47f315bada44bdca519bee7c3a9cc6e9f68764` | the same R64 annotation as `R64.csv` (Ensembl Fungi, descriptions are SGD's), restricted to the genes of the example files | Ensembl states it "imposes no restrictions on access to, or use of, the data provided", with a caveat on third-party data; the descriptions are SGD's (CC BY 4.0) |
| `sgd_gaf_subset.gaf` | 3,250 | 19 | `a9118e44683e36ddc5fec38fbb1a8a10be565c4a23fb0e6c16e6d822b8fb6462` | the same SGD GO annotation file as `sgd.gaf` (Gene Ontology Consortium, archived release 2026-05-19), restricted to the rows the example files' genes carry for the six checked terms | CC BY 4.0 |
| `verified_catalogue_subset.csv` | 1,822 | 4 | `586182933c6c342da1359d8adb33575288b311dfaab67ac9911ce834351329b2` | four of the 18 rows of the team's own literature catalogue, unchanged | the team's own compilation of facts from the papers it cites, under this repository's Apache-2.0 licence (the full catalogue's licence is still not chosen) |

These three files are byte-for-byte copies of the test fixtures of the same names in `tests/engine2/fixtures/`, whose class, source, licence, row count and SHA-256 are registered in `tests/engine2/fixtures/PROVENANCE.json` and described under "Test fixtures and example files" below. They exist twice because nothing at runtime may import from `tests/`; `tests/engine2/test_reference_data_fallback.py` fails if the two copies ever differ. They are committed under the same documented exception as the fixtures (ADR-0009): small, real, licensed and checksummed, each well under 1 MB.

How a path is chosen, for each of the three files separately: the environment variable (`ENGINE2_R64_PATH`, `ENGINE2_GAF_PATH`, `ENGINE2_CATALOG_PATH`) if it is set, else the file under `Data/` if it is there, else the bundled subset. An environment variable wins even when it names a file that is not there, so a wrong setting still fails loudly rather than being quietly replaced by a subset.

**What the subsets cover, and what the full files add.** The subsets hold the 199 R64 rows, 19 GAF rows and 4 catalogue rows that the two example files' genes need. On them, Engine 2's whole pipeline runs and the example file reaches the ranked-genes page, but only those genes get a name, a description, a locus, GO terms and catalogue entries. Any other gene — every gene of a user's own experiment that is outside the subset — is still ranked and still shown, marked `unresolved`, and never dropped. The run-level counts on the page (the catalogue's size, the number of GAF rows that could not be indexed) are the subsets' counts, not the full files'. The full files add the other 7,049 R64 genes, the rest of the ~139k GAF rows and the other 14 catalogue rows, which is what makes the engine usable on a real experiment. Every Engine 2 page says, while a subset is in use, that the full annotation is not installed, what that means for the results, and how to install the full files; it never presents a subset as the full annotation.

**Lab data's Ensembl reference has no fallback.** The primer and isolate-sequence tools compare sequences with the genome itself, so a subset would give wrong answers rather than fewer answers. Without `Data/reference/` (installed by `make reference`), the page says the reference is not installed, names `make reference`, and lists the checks that were not done: whether each primer binds its own gene, where else in the genome it could bind, and the comparison of an isolate with the reference genes. The primer list and the mismatch limit are still read and checked, so a mistake in them is still reported.

## Data layout (`Data/`)

Key inputs, and what they represent:
- `med15 (2).xlsx` — RNA-seq read counts, one column per sample (SRR ID), gene rows keyed by `Geneid`.
- `DESeq2_Integration_FINAL_CORRECTED.csv` — differential expression comparisons (not raw counts) across contrasts, e.g. LAB vs delta-MED15, WY23 (wine allele) vs LAB. Has `padj` for significance.
- `ethanol yeild (3).xlsx` — ethanol yield measurements across multiple independent studies distinguished by the `exp` column (e.g. MED15 study: grape juice/25°C allele swaps; Z100 study: wheat straw, adaptive strains at 30°C). Rows are NOT one homogeneous dataset — always group by `exp`/`strain` before comparing.
- `R64.csv` — S. cerevisiae reference genome annotation (7,248 genes): DNA ID, gene stable ID, gene name, description, gene type. Used to translate IDs into gene names/annotations. Note: some IDs (e.g. `NC_001224`, the mitochondrial ID) are shared across multiple genes — merging on ID alone can duplicate rows; use gene-name+ID and check for row-count changes after any merge.
- `literature_gene_catalog (2).csv` — curated list of genes reported in the literature as correlated with ethanol stress/tolerance, used to cross-reference DE results (correlation in literature ≠ proven effect on ethanol yield).
- `exp1.xlsx` … `exp7 (2).xlsx` — raw per-experiment count matrices.
- `CCM_screening_data_strains.csv`, `S4_Table_metabolites_article.csv`, `S5_Table_yields_article.csv` — supplementary strain/metabolite/yield tables from a separate screening dataset; see `Data/S2_CCM_screening_data_readme.txt` for its column definitions (concentrations in g/L).
- `sgd.gaf` — Saccharomyces Genome Database gene association file (GO annotations).

## Strain comparison data (exception to the no-data-in-git rule)

The Strain comparison feature commits one derived data table to git: the Trivellin et al. (2023) phenotype data, one row per strain × condition × replicate (2,059 rows, a few hundred KB: the 2,088 upstream wells, 24 strains × 29 conditions × 3 replicates, minus the 29 wells the paper's preprocessing drops). This is a deliberate, documented exception to the hard constraint that data files stay out of git (ADR-0007), for these reasons:
- The table is small and fixed in size.
- It is regenerated by a build script from a pinned upstream commit (github.com/cectri/Robustness_Trade-offs @ `923a2e8`, MIT licence; the LICENSE is committed beside it).
- The application cannot run without it, much like a lookup table.

The table is `strains/data/trivellin_phenotypes.csv`, with the pinned commit and the table's SHA-256 recorded in `trivellin_phenotypes.provenance.json` (a test fails if the table is edited by hand) and the upstream licence in `LICENSE-Trivellin`. Rebuild it with `python -m strains.build_trivellin_table` (needs network). Columns: `strain`, `strain_category` (lab, industrial, culture-collection), `condition`, `chemical`, `dose` (low/high; low/mid/high for glucose; **derived by us**, not upstream: each chemical's concentrations ranked, so always display it next to the real concentration), `concentration_g_per_l` (upstream value, from the condition name), `group`, `initial_glucose_g_per_l` and `initial_other_sugar_g_per_l` (upstream `group`, `glu_conc` and `other_sugar_conc` from `plate_layout/sugar_initial_concentration.xlsx`, copied unchanged; a test checks them against that file for every condition), `well`, `replicate`, `no_growth` (µmax = 0, computed before preprocessing), `CDW`, `Yx`, `Yp`, `umax` (µmax), `lag`. Dropped wells are absent rows; µmax2 is excluded. The build stops if any upstream well has a missing µmax, so no-growth can never default to "grew".

**No-growth wells in a mean.** Strain comparison averages the table's values exactly as the paper's preprocessing left them. A no-growth well holds 0 for CDW, Yx, Yp and µmax, so those zeros are in the mean. Its lag is NA, because the paper turns lag = 0 into NA, so a lag mean is "lag among the wells that grew". The n shown with a mean is the number of values in it, so for lag it counts only the wells that grew. A cell where some wells did not grow carries a "k replicate(s) no growth" flag next to its value, and every lag cell's tooltip says the mean covers only the wells that grew. A cell where no well grew shows "no growth" rather than a mean.

**Yp under the ethanol conditions.** In `EtOH_45` and `EtOH_90` the table holds Yp = 0.0 for every well. That is not a measurement: ethanol yield cannot be separated from the ethanol added to the medium. Strain comparison therefore reports Yp in those two conditions as "no data" and leaves it out of the rank. The table itself is unchanged, so it still matches the pinned commit.

**Carbon background: most conditions also contain glucose.** Only galactose and mannose are the sole sugar (0 g/L glucose). The pentose conditions contain 5 g/L glucose besides the pentose (e.g. Xyl_36 is xylose 36 g/L + glucose 5 g/L). Every inhibitor, salt and ethanol condition sits on 20 g/L glucose. Growth in a pentose condition is therefore not growth on the pentose alone, and relevance hints (#39) must read accordingly.

The constraint exists for large and unpublished artifacts. Neither applies here. The raw upstream plate data is **not** vendored. The relevance-hint mapping (profile × condition) is a separate file, `strain_comparison/relevance_hints.csv` (columns: profile, condition, hint, rationale, source, status). It holds our interpretation, not upstream data. Since 2026-10-09 (#49) it holds only the lignocellulosic profile's 16 hints; the 46 interpretation-only hints of the removed Sucrose and Date flesh profiles are kept, marked "our interpretation, not sourced", in `docs/research/unverified-profile-hints.md`. Lignocellulosic hints cite Trivellin et al. 2023, Life Sci Alliance 7(1):e202302215, Table S1 (`inline-supplementary-material-1.xls`, downloaded from the article page and read 2026-10-08). The `source` column holds the Table S1 file, row and the author-year reference string exactly as Table S1 gives it; Table S1 gives one string per chemical, not per concentration. Hint status is one of three values:

- `interpretation`: our reasoning, not sourced to a paper.
- `sourced`: the cited paper's own text or tables were read in this session and support the hint. The `rationale` holds a short verbatim quote with its section or table.
- `unsourced`: not verified by us. If the source column still holds a Table S1 reference, the app shows it ("unsourced; Trivellin cites Palmqvist et al., 1998, not verified by us"); with an empty source it shows plain "unsourced".

All 16 lignocellulosic hints are `sourced` as of 2026-10-08. Full text was read for Koppram et al. 2012 (Biotechnol Biofuels 5:32, Europe PMC), van Dijk et al. 2019 (Bioresour Technol 292:121922, Chalmers repository copy of the version of record) and Kim 2018 (read as Kim D, Molecules 23:309, Europe PMC; the only single-author Kim 2018 in Trivellin's reference list). Favaro et al. 2013 (Biotechnol Biofuels 6:168) was read for the lactic-acid caveat. Not read: Palmqvist et al. 1998 (no open full text found) and Cavka & Jönsson 2013 (the publisher page refused automated access); no hint rests on either alone. A `sourced` hint shows that the chemical occurs in a pretreated lignocellulosic hydrolysate. It does not show that Trivellin's concentrations match any hydrolysate we will use. Lactic acid is the weakest: Trivellin et al. attribute it to Lactobacillus contamination, and Favaro et al. say it is "not present in high amounts in lignocellulosic hydrolysates"; its quotes are in the rationale and the profile note.

**Profile notes.** Profile-level notes live in `strain_comparison/profile_notes.csv` (columns: profile, note, source), next to the hints file, and are shown under the profile selector and in the JSON as `profile_notes`. Each note carries its source. The selector offers only "No profile" and "Pretreated lignocellulosic waste"; "none" has no notes and the lignocellulosic profile has five. The removed Sucrose and Date flesh profiles' notes (the wet-lab medium YPS30 and the planned-extension note) moved with their hints to `docs/research/unverified-profile-hints.md`; the YPS30 figures stay here, under "Derived calculations for the sucrose gap statement", because the optional "Your process" sugar type (sucrose, glucose or fructose) and its gap statements are unchanged. An old URL naming a removed profile falls back to "none" with a short notice, never an error. No profile pre-fills a sugar type, concentration or process temperature: those stay user inputs (#38, #40). A test checks that the lignocellulosic note's claim ("each of the 8 chemicals" verified) still matches the hints file.

### Raw growth curves for the µmax check (ticket 04)

`tests/labdata/fixtures/` holds the first-cultivation growth-profiler curves of two Trivellin et al. strains, CEN.PK113-7D and Ethanol Red (green values; 87 and 96 time points; the 87 plate wells, with the empty wells H4 to H12 dropped as the authors drop them), the plate legend, and the µmax each well was given in the authors' processed table (0 marks no growth). They are about 130 KB, taken unmodified from github.com/cectri/Robustness_Trade-offs @ `923a2e8` (`growth_data_1/`, `plate_layout/plate_legend.xlsx`, `processed_data/`), MIT licence, copyright 2023 cectri, kept beside them as `LICENSE-Trivellin`; the article is CC BY 4.0. The repository names no separate data licence and the MIT text refers to software and documentation, which is the reading ADR-0007 already relies on. `python -m tests.labdata.build_fixtures` rebuilds them, checking each source file's SHA-256. They exist so the µmax method can be checked against published values (ADR-0010). Observation about the source data: in the authors' processed tables `processed_data/CENPK7D_phenotype.csv` and `processed_data/ETRED_phenotype.csv`, the second-cultivation rate `µmax2` is identical in all 87 wells, although the raw second-cultivation curve files for the two strains differ (96 and 83 time points). It looks like one strain's values copied into the other's table. The committed phenotype table excludes µmax2, so nothing here uses it, and the authors have not been contacted. One upstream curve file spells its time column "time " with a trailing space, and the Ethanol Red record has irregular time steps; both are handled, not corrected.

### Wells removed by the paper's preprocessing

`scripts/Preprocessing.Rmd` (upstream `923a2e8`) drops any well with Yx > 0.61, Yp > 0.61, CDW > 39.65 g/L, or NA in any of those three, because dplyr's `filter()` drops rows where the condition is NA. It filters the wide table, so a dropped well loses **all five phenotypes** (µmax, lag, CDW, Yx, Yp), not only the one that failed. We follow the paper exactly.
- In total it drops 29 wells = 145 values, matching the paper's "145 of 10,440". 138 of those cells held a value; 7 were already NA.
- None of the dropped wells is a no-growth well (µmax = 0). All 225 no-growth wells survive.
- This list was obtained on 2026-10-06 by replicating the filters in base R on the upstream `processed_data/` files.

| Strain | Condition | Well | Reason | Note |
|---|---|---|---|---|
| LBCM1001 | Ara_2 | B11, B12 | Yx > 0.61 | |
| LBCM1003 | Ara_2 | B12 | Yx > 0.61 | |
| LBCM1017 | Ara_2 | B10, B11 | Yx > 0.61 | |
| PE2 | Ara_2 | B10 | Yp > 0.61 | |
| S288C | Ara_2 | B11, B12 | Yx > 0.61 | |
| PE2 | Ara_4 | B8, B9 | Yp > 0.61 | |
| ETRED | Gal_2 | B4, B5, B6 | Yx > 0.61 | all 3 replicates lost, so "no data" |
| LBCM1001 | Gal_2 | B6 | Yx > 0.61 | |
| LBCM1008 | Gal_2 | B6 | Yx > 0.61 | |
| LBCM109 | Gal_2 | B4 | Yp > 0.61 | |
| S288C | Gal_2 | B6 | Yx > 0.61 | |
| ETRED | Gal_4.5 | B2 | Yx > 0.61 | |
| Redstar | Gal_4.5 | B2 | Yx > 0.61 | |
| LBCM1046 | HMF_6 | F7, F8 | Yp NA | Yx = 0, µmax > 0, CDW ≤ 0.06 g/L |
| LBCM1079 | HMF_6 | F8, F9 | Yp NA | as above |
| LBCM37 | HMF_6 | F8 | Yp NA | as above |
| LBCM1046 | LacAcid_7 | E7 | Yx > 0.61 | |
| LBCM1046 | NaCl_25 | D4, D5 | Yx > 0.61 | |
| ETRED | Van_2 | G8 | Yp NA | Yx = 0, µmax > 0, CDW ≤ 0.03 g/L |
| LBCM109 | Van_2 | G9 | Yp NA | as above |

Strain × condition cells left with 1 of 3 replicates: LBCM1001/Ara_2, LBCM1017/Ara_2, S288C/Ara_2, PE2/Ara_4, LBCM1046/HMF_6, LBCM1079/HMF_6, LBCM1046/NaCl_25.

Replicate counts were checked against the upstream `replicate` column: every well is a distinct replicate, and all 696 strain × condition cells start with 3. After preprocessing, 1 cell has 0 replicates (ETRED/Gal_2), 7 have 1, and 12 have 2 (3 + 7×2 + 12×1 = 29 wells dropped).

### Chemistry constants for the computed gap statements

The Strain comparison computes its gap statements from the user's sugar input (sugar type and concentration, given together). These constants assume ideal solutions and complete conversion:
- hexoses (glucose and fructose): 180.16 g/mol;
- sucrose: 342.30 g/mol, with hydrolysis factor 360.32 / 342.30 = 1.053 g hexose per g sucrose;
- ethanol: 0.511 g per g hexose (Gay-Lussac: 2 × 46.07 / 180.16);
- NaCl: 58.44 g/mol, 2 osmoles per mole; 80 g/L gives 2.738 osmol/L. For sucrose the fully hydrolysed osmolarity is the one compared with it to decide whether the osmotic clause reports a gap;
- dataset limits: 65 g/L glucose, 90 g/L ethanol, 80 g/L NaCl, 30 °C (the only temperature tested). They are fixed in `strain_comparison/gaps.py`; the optional process temperature only changes the gap statement, never a result.

### Derived calculations for the sucrose gap statement

These assume ideal solutions and complete conversion. They come from stoichiometry and molar masses, not measurements.

- **Medium concentration:** the wet-lab recipe YPS30 (Teeba Waddah, 2026-10-08) is 300 g sucrose, 20 g tryptone and 10 g yeast extract in 1000 mL total (800 mL water added), and the 1000 mL includes the 10% (100 mL) inoculum of *S. cerevisiae* in normal saline (confirmed by Teeba Waddah, 2026-10-08). That is 300 g/L sucrose at the start of fermentation. The earlier ~250 g/L alternative (240 g dissolved into 800 mL of water) is withdrawn.
- **Theoretical maximum ethanol:** C12H22O11 + H2O → 2 C6H12O6 → 4 C2H5OH + 4 CO2. Sucrose is 342.30 g/mol and ethanol is 46.07 g/mol, so the maximum is 4 × 46.07 / 342.30 = 0.538 g ethanol per g sucrose. That gives ~161 g/L at 300 g/L sucrose. Trivellin's highest ethanol dose is 90 g/L.
- **Osmolarity:**
  - 80 g/L NaCl: 80 / 58.44 = 1.37 M, which is ~2.74 osmol/L when fully dissociated.
  - 300 g/L sucrose: 300 / 342.30 = 0.88 osmol/L, or ~1.75 osmol/L if fully hydrolysed to glucose and fructose.

  So Trivellin's high NaCl condition is *more* osmotically severe than the sucrose medium. The gap lies in the kind of stress (ionic, not sugar) and in the sugar range tested (≤ 65 g/L glucose), not in its severity.

## Test fixtures and example files (real data)

The project's rule is that no data is synthetic, and that rule covers test data. Until 2026-10-19 Engine 2's fixtures were invented, and the two example files offered to visitors on the Engine 2 page were copies of them, labelled "a synthetic test file". They are replaced by small real subsets of published data, built by one script and checked by a test. The decision and its trade-offs are in [ADR-0009](adr/0009-test-fixtures-are-small-real-subsets.md), and the audit that found the problem is cycle 23 of [ENGINEERING_v2.md](ENGINEERING_v2.md).

Every fixture is **real**, or **real with exactly one named defect** where a test needs a case that real data does not contain. `tests/engine2/fixtures/PROVENANCE.json` records, for each file, its class, source, licence, row count, SHA-256 and (for a defect) what was changed and which real file it is based on. `tests/test_fixtures_are_real.py` fails the suite if a fixture is unregistered, if a checksum no longer matches, or if a marker of the old invented data returns.

### What the fixtures are

| File (in `tests/engine2/fixtures/`) | Class | Rows | Used for |
|---|---|---|---|
| `schurch2016_counts_wt_vs_snf2_200genes.csv` | real | 200 genes, 6 samples | the raw-counts path; also the example file offered on the Engine 2 page |
| `schurch2016_deseq2_snf2_vs_wt_200genes.csv` | real (derived) | 200 | the precomputed path and the layer evidence; also the other example file |
| `schurch2016_deseq2_two_contrasts_200genes.csv` | real (derived) | 200 | contrast selection (two contrasts that share a reference) |
| `r64_annotation_subset.csv` | real (subset) | 199 | gene names, descriptions and loci |
| `sgd_gaf_subset.gaf` | real (subset) | 19 | GO term matching |
| `verified_catalogue_subset.csv` | real (subset) | 4 | the literature catalogue |
| `defects/defect_duplicate_sample_names.csv` | real with one named defect | 20 | rejection of a duplicated sample name |
| `defects/defect_non_integer_count.csv` | real with one named defect | 20 | rejection of a count written as a decimal |
| `defects/defect_legacy_group_hint_row.csv` | real with one named defect | 20 | rejection of the legacy layout |
| `defects/defect_unrecognised_contrast_columns.csv` | real with one named defect | 20 | rejection of a file with no recognisable contrast |
| `defects/defect_r64_blank_coordinates.csv` | real with one named defect | 199 | a resolved gene with no coordinates |
| `defects/defect_gaf_not_qualifier.gaf` | real with one named defect | 19 | a negated annotation |
| `defects/defect_gaf_alias_collision.gaf` | real with one named defect | 19 | an ambiguous annotation row that carries a checked term |
| `defects/defect_catalogue_secondary_status.csv` | real with one named defect | 4 | a catalogue entry with a secondary status |

The two example files in `shell/static/examples/` are byte-for-byte copies of the first two files, and a test checks that. Two small tests also build a defect at test time from a real row: a hint with a changed status (Strain comparison), and an identifier changed on a real DESeq2 row (an accession with its version altered, and the shared mitochondrial accession).

### Where each real source comes from, and its licence

**Read counts and the DESeq2 results derived from them.** Schurch NJ, Schofield P, Gierliński M, Cole C, et al. (2016), *RNA* 22(6):839–851, [doi:10.1261/rna.053959.115](https://doi.org/10.1261/rna.053959.115), with Gierliński M, Cole C, Schofield P, Schurch NJ, et al. (2015), *Bioinformatics* 31(22):3625–3630, [doi:10.1093/bioinformatics/btv425](https://doi.org/10.1093/bioinformatics/btv425). The experiment has 48 wild-type and 48 *snf2*-deletion replicates of *S. cerevisiae* (BY4741). The counts are `Preprocessed_data/WT_countdata.tar.gz` and `Snf2_countdata.tar.gz` from [bartongroup/profDGE48](https://github.com/bartongroup/profDGE48) at commit `375dc0d57d9d1fa96a4245a6530e0fda34305891`, pinned by SHA-256 in the build script. Wild-type replicates 1 to 3 are the reference. The test group is *snf2* replicates 1 to 3 (contrast `Snf2set1_vs_WT`, also used as the single contrast `Snf2_vs_WT`), and the second contrast uses *snf2* replicates 4, 5 and 7 against the same wild-type replicates, skipping replicate 6, which is on the authors' own bad-replicate list. The DESeq2 results were computed here with pydeseq2 0.5.4, design `~condition`, on all 7,126 genes with no low-count filter (as a user's own DESeq2 run would give), and then restricted to the 200 genes, so some rows have the undefined adjusted p-value that DESeq2 genuinely gives to low-count genes.

*Licence evidence, read on 2026-10-19.* The repository's `LICENCE` is the MIT licence, "Copyright (c) 2016 Christian Cole, Marek Gierlinski, Pieta Schofield, Nicholas Schurch. The University of Dundee". The article's page states "available under a Creative Commons License (Attribution 4.0 International)", and the raw reads are in the European Nucleotide Archive (project PRJEB5348), where the INSDC policy is "free and unrestricted access to all of the data records" with credit given by citation. The authors' `CITATION` file asks that both papers be cited, which this project does. This is the project's reading and not a legal opinion. The MIT text refers to "software and associated documentation files", and the authors published these preprocessed counts inside that repository. The project relies on that and on the INSDC policy, and the team accepted this reading as low-risk on 2026-10-19. The accepted reading rests on three public statements: the repository's MIT licence, the article's CC BY 4.0, and the INSDC policy for the raw reads at the European Nucleotide Archive (PRJEB5348).

*The two readings, stated plainly.* (1) If the MIT licence covers the count data as well as the code, its notice must travel with copies, and it does: the upstream text, with its copyright line unchanged, is in [`tests/engine2/fixtures/LICENSE-Schurch`](../tests/engine2/fixtures/LICENSE-Schurch), beside the fixture files, as `strains/data/LICENSE-Trivellin` is for the Strain table. (2) If the MIT licence covers only the code, the counts are still derived from reads that are public at the European Nucleotide Archive (PRJEB5348) under the INSDC policy of unrestricted use, and the experiment is credited by citing Schurch et al. (2016) and Gierliński et al. (2015) above. Either way the notice is kept and the sources are cited.

**R64 gene annotation.** `Data/R64.csv`, the project's local copy of the R64 annotation from Ensembl (descriptions are SGD's). Ensembl's legal page states that it "imposes no restrictions on access to, or use of, the data", with a caveat that users are responsible for any third-party restrictions; SGD's site footer carries a Creative Commons Attribution 4.0 badge. SHA-256 `3f6f65fc…acb81`.

**GO annotations.** `Data/sgd.gaf`, generated by the Gene Ontology Consortium on 2026-05-21. The Consortium's citation policy states that its data and data products "are licensed under the Creative Commons Attribution 4.0 Unported License", and asks that the release be named, which the subset's header does. SHA-256 `e70470bd…0db`.

**Literature catalogue.** Four of the 18 rows of the team's own literature catalogue (12 rows marked primary, 6 secondary rows marked NEEDS PRIMARY VERIFICATION) (`Data/literature_gene_catalog (2).csv`, SHA-256 `02e518fa…a1691`), unchanged. It is the team's compilation of facts from the papers it cites, under this repository's licence.

### How the genes were chosen

The 200 genes are 23 chosen for what the tests need (each is validated against the real data by the build script, which stops if a source stops supporting its role) plus a fixed-step systematic sample of the other genes that have at least ten reads across the six samples. The roles include SNF2 itself, the gene deleted in the knockout condition, which falls by a log2 fold change of about −7.6 and so gives the suite an independent positive control; the four hexose transporter genes that matter for glucose uptake; genes carrying each of the six GO terms Engine 2 checks; an unnamed gene that is a real catalogue entry; real genes absent from R64; and mitochondrial genes with an undefined adjusted p-value.

### Cases that real data does not contain

The tests need several cases that the real files do not contain, which is why the defect fixtures exist. In each, exactly one thing is changed and the change is recorded.

- The real GAF has no NOT-qualified annotation of any of the six checked terms, so one real annotation has its qualifier changed to NOT.
- The real GAF has no ambiguous row that carries a checked term, so one real row of the gene DDR2 has its GO term replaced by a checked one.
- The real R64 has no gene without coordinates, so one real row has its coordinates emptied.
- No real mitochondrial gene is significant, so the shared mitochondrial accession is tested with the real 21S rRNA row (an mtDNA gene) keyed by that accession, and an accession with its version altered is tested the same way. Both are made inside the test.
- None of the six genes with a secondary catalogue entry is significant, so the unnamed gene's real entry has its source type replaced by a real secondary text from the same catalogue.
- The malformed uploads (a duplicated sample name, a decimal count, a legacy hint row, unrecognised column names) are malformed by definition, so each is real data with that one fault.

`tests/engine2/test_defect_fixtures_catch_faults.py` checks that the defect fixtures do their job: it breaks the engine on purpose in the three ways the GAF and catalogue fixtures are designed to expose, and confirms that each fault shows on its fixture.

### Rebuilding, and its limits

`python -m tests.engine2.build_fixtures --reference-dir Data --cache <directory>` rebuilds every file. It needs the network, for the counts and, if `sgd.gaf` is not in `--reference-dir`, for that file from a pinned Gene Ontology release (both checksums are checked). `R64.csv` and the literature catalogue must be in `--reference-dir`, with their SHA-256 checked: `R64.csv` can be taken from the team's Zenodo record (inside `Metadata.zip`), and the catalogue must come from a team member because it is not in the record. Without the catalogue the fixtures cannot be rebuilt from a clean clone yet, but the committed fixtures and their checksums let anyone run the test suite. The subsets are small by design (200 genes), so they show that the engine behaves correctly on real genes and cannot show how well it performs on a whole genome.

### Engine validation data (ticket 11)

`tests/engine1/fixtures/vanaalst2023_ime324_batch.csv`: 16 rows (two replicates of eight sampling times) of time, OD, dry weight, glucose, ethanol, evaporation-corrected ethanol, glycerol and acetate, copied unchanged from the 'IME324 R1' and 'IME324 R2' sheets of van Aalst et al. 2023 Additional file 3 (CC BY 4.0; sha256 of the xlsx is in `tests/engine1/fixtures/PROVENANCE.json`). Rebuilt with `python -m tests.engine1.build_validation_fixture <xlsx>`. The data are tabulated by the authors, not read from a figure, so there is no digitising and no reading error. Used only by the engine validation test and, later, by the Lab data fermentation-run comparison tests.

### Lab data: the fermentation run template (ticket 13)

A lab's run is a CSV: first the conditions and methods as `# key: value` lines (`temperature_c`, `initial_sugar_g_per_l`, `initial_biomass_g_per_l`, optional `initial_ethanol_g_per_l`; `strain`, `medium`, `aeration`, `culture_mode`, `ph`, `biomass_method`, `sugar_method`, `ethanol_method`), then a table with `time_h`, `biomass_g_per_l`, `sugar_g_per_l`, `ethanol_g_per_l` and optionally `glycerol_g_per_l` (all concentrations in g/L, times in hours since the start, at most 1000 samples, times increasing, an empty cell meaning not measured). The blank template is downloadable from the page; `labdata/runs.py` is the definition and `tests/labdata/test_fermentation_runs.py` the tests. Uploaded files are read in memory and not stored.

### Lab data: the growth curve template and the held-out plate (ticket 14)

A growth plate is a CSV: `# key: value` lines for `strain`, `reference_strain`, `medium`, `plate_format`, `temperature_c`, `instrument`, `signal_type`, `blank_correction` and `growth_rate_method`, then a table with `time_h` (hours) and one column per well, named `lab_N` for the strain, `reference_N` for the reference strain grown beside it and optionally `blank_N`, with a reading in every cell (at most 96 wells and 1000 readings). `labdata/growth.py` defines and validates it. Uploaded files are read in memory and not stored.

The held-out µmax check uses LBCM1001's first-cultivation plate of Trivellin et al. (2023): `tests/labdata/fixtures/trivellin_lbcm1001_cultivation1_gv.csv` (the raw green values) and `trivellin_heldout_published_umax.csv` (the authors' published µmax of each well), built from the same pinned commit and licence as the other Trivellin fixtures by `python -m tests.labdata.build_fixtures`, with SHA-256 checks on the two upstream files added.

### Lab data: the RT-qPCR template (ticket 15)

A CSV with optional `# efficiency_GENE: 1.95` lines (the amplification factor per cycle, above 1 and at most 2.5; 2 is a doubling) and `# systematic_id_GENE: YLR044C` lines (an R64 systematic name, used to join to Engine 2), then a table with the columns `sample_type` (`sample`, `no_rt` or `no_template`, the two controls MIQE asks for), `sample`, `gene`, `replicate`, `ct` (empty or `undetermined` for a control that gave no signal). At most 20,000 rows. The reference genes, the calibrator and the quality limits are entered on the page, not in the file. `labdata/qpcr.py` defines it; the preset genes (this team's panel and ALG9, TAF10 and UBC6) are in `labdata/presets.py`, ported from the prototype's gene list. Uploaded files are read in memory and not stored. The tests use the crossing points printed in Table 2 of Pfaffl (2001), which are facts of a published paper, labelled in the test file with the one named defect (E. coli genes carry yeast systematic names only to exercise the join).

### Lab data: the Ensembl reference and its committed subset (ticket 16)

The primer and sequence tools use one pinned release of the *S. cerevisiae* coding sequences (assembly R64-1-1) from Ensembl Genomes Fungi release 63: `Saccharomyces_cerevisiae.R64-1-1.cds.all.fa.gz`, 3,801,332 bytes, SHA-256 `159651a0141d5302c0541c33651fce5c067a47731eabc0955911a6fedd5d296d` (first recorded by the prototype on 2026-10-12 and reproduced by a fresh download on 2026-10-20). `make reference` installs it at `Data/reference/` (outside git); `LABDATA_REFERENCE_PATH` points the app elsewhere. The tests use `tests/labdata/fixtures/ensembl_r64_cds_subset.fa`, 37 records copied unmodified (this team's panel genes GPD1, GPD2, SSK1, ADH1, PDC1, HXT1, HXT7, ALD6, the reference genes ALG9, TAF10, UBC6 and TFC1, MKT1, every HXT gene the release names except HXT1 and HXT7 which are above (HXT2 to HXT6, HXT8 to HXT11, HXT13 to HXT17; HXT12 has no coding-sequence record in this release), PDC5, PDC6, ADH2 to ADH5 and ALD2 to ALD5), built by `python -m tests.labdata.build_sequence_fixtures`, which stops if a listed gene is missing from, or duplicated in, the Ensembl file. `tests/labdata/fixtures/team_qpcr_primers.csv` is the team's own 12 primer pairs from the prototype. Licence: Ensembl states it imposes no restrictions on use of its data; it states no redistribution or attribution term, so Ensembl is credited. Uploaded sequences are read in memory and not stored.

## Analysis pipeline (`experiments/`)

The notebooks form a sequential pipeline; later ones assume outputs/conclusions from earlier ones:

1. `experiment_2_data_eda.ipynb` — EDA over each raw dataset independently (counts, DESeq2 comparisons, ethanol yield, R64 reference). Establishes that full MED15 deletion changes ~40% of genes, while swapping the lab allele for wine alleles changes almost nothing (8/6,050 genes).
2. `experiment_3_engine2.ipynb` — merges DESeq2 results with R64 annotations (watch for row duplication from the mitochondrial-ID collision above), filters to significant genes (`padj < 0.05`, ~2,418 genes), ranks genes by magnitude of change under MED15 deletion, and cross-references top genes against the literature catalog.
3. `experiment_4_standarizing.ipynb` — normalizes/standardizes sample naming (SRR-to-strain mapping) and yield data across studies for combined analysis (e.g. PCA over samples colored by strain).

When adding a new notebook or script, follow this same pattern: load from `Data/`, join to `R64.csv` for gene names, and filter/report using `padj` significance — don't re-derive ad hoc ID mappings when `srr2strain`-style dictionaries built from `yield_df`/`counts` already exist in earlier cells.

### Upstream robustness fixture (#33)

`tests/strains/fixtures/trivellin_robustness_upstream*.csv` hold R for every strain × phenotype over all 29 conditions. They are serialised from Trivellin's own `Preprocessing.Rmd` and `robusntess.Rmd` (sic, the upstream spelling) at `923a2e8`, run unmodified (R 4.5.3, 2026-10-06). Provenance, script hashes and file SHA-256s are in the adjacent `.provenance.json`. This is a test-only exception to the no-data-in-git rule, recorded in ADR-0007.

Regenerate with `strains/upstream_r/reproduce_robustness.sh <upstream checkout> <out dir> trimmed`, which reproduces both files byte for byte. It needs an R with the scripts' libraries (we used conda-forge, because the system R lacked headers to compile packages).
- **Inferred link:** `robusntess.Rmd` reads `~/data/data.rds`, which no upstream script writes. We supplied `Preprocessing.Rmd`'s trimmed `df_strain_long_tr.rds` (10,295 of 10,440 values; the 145 removed match the paper). This is our assumption, not documented upstream.
- `robusntess.Rmd` only keeps the replicate-1 rows of `df_R`, so per-replicate R is not in the fixture; per-replicate mean and SD are (`*_replicates.csv`).

**What a test against this fixture proves.** Our committed table holds the same 10,295 values as `df_strain_long_tr.rds` (checked value by value on 2026-10-06; largest difference 5e-14). So the R reproduction test proves "our R code = Trivellin's R code on the paper's preprocessed data", and that holds whatever `data.rds` really was. Only whether the fixture matches the *published* figures depends on the inferred link.

**Sensitivity to the inferred link.** We re-ran `robusntess.Rmd` on the untrimmed `df_strain_long.rds` (`reproduce_robustness.sh … untrimmed`, compared with `python -m strains.upstream_r.compare_robustness_inputs`). That output is not committed.

| Phenotype | Max abs change in R | Max relative change | Strains whose rank moves |
|---|---|---|---|
| CDW | 0.050 | 4.0% | 10 of 24 (by at most 3 places) |
| lag | 0.029 | 5.3% | 8 (by 1 place) |
| µmax | 0.021 | 16.4% | 10 (by at most 2 places) |
| Yp | 4.64 | 590% | 15 (Redstar 6 → 23) |
| Yx | 21.5 | 2,391% | 13 (S288C 14 → 24, Redstar 12 → 23) |

The choice of input matters little for CDW, lag and µmax, and a great deal for the two yields, where the trimmed-out wells are the extreme yields.

**Check against the paper's text** (Trivellin et al. 2023, Results, "Ethanol Red is a unique compromise…"; numbers from the text only, never from figures):

| Paper statement | Trimmed fixture | Untrimmed run |
|---|---|---|
| 10,295 data points analysed | the trimmed input has 10,295 | 10,440 |
| LBCM1095, LBCM1079, LBCM97 highest mean robustness: −0.3, −0.3, −0.4 | −0.29, −0.31, −0.41, ranks 1–3 ✓ | −0.28, −0.30, −0.39 ✓ |
| Ethanol Red mean robustness −0.5 | −0.548 ✓ | −0.63 ✗ |
| LBCM1001 and LBCM1106 overall low | the two lowest ✓ | Redstar and S288C lower ✗ |
| LBCM1106 significantly lower CDW robustness | lowest CDW ✓ | lowest CDW ✓ |
| Red Star strong for some phenotypes, low for others | Yp rank 6, lag rank 22 ✓ | ✓ |
| Ethanol Red lag: lowest robustness of all strains | lowest lag ✓ | ✓ |
| Yp, Yx, CDW about −0.9 (mean over strains) | −0.92, −0.89, **−0.97** | −1.29 ✗, −1.92 ✗, −0.97 |
| lag −0.2, µmax −0.3 (mean over strains) | **lag −0.33, µmax −0.22** | same |

Every ordering statement holds on the trimmed fixture, and the untrimmed run fails three of them. The paper's text therefore supports the inferred link. Two discrepancies between the paper's text and its own code remain:
- **lag and µmax.** The text gives lag −0.2 and µmax −0.3. Trivellin's code gives lag −0.33 and µmax −0.22 on either input. Swapping the two labels would make them agree after rounding (µmax −0.22 → −0.2, lag −0.33 → −0.3), which suggests a labelling slip in the text. This is unconfirmed: a possibility, not a conclusion. The text's claim that both are more robust than the yields and CDW still holds.
- **CDW.** The text gives −0.9; the code gives −0.97. Unexplained.

**Our tool shows values from the code, not from the paper's text.** Anyone comparing the tool's R values with the numbers quoted in the paper should expect these two differences, and the explanation above applies.

### Yp under ethanol in the paper's R, and what the tool does (#37)

**Finding.** `robusntess.Rmd` (pinned commit) takes `mean()` and `sd()` over every row of its input with no condition or phenotype filter, so Trivellin's Yp R includes the Yp = 0.0 values for `EtOH_45` and `EtOH_90`, although the paper's text says Yp is not reported there. We confirmed it numerically: our R with those zeros in matches the committed fixture within the test tolerance (relative 1e-9; observed about 1e-14); with them left out, Yp R differs by up to 0.26, mean Yp R moves from −0.92 to −0.79, and 6 strains change Yp rank.

**What the tool does.** `strain_comparison/robustness.py` has one R function with two modes:
- `paper` includes the zeros. Only the reproduction test uses it; it must match the fixture for every strain × phenotype.
- `tool` leaves those 144 Yp values out and is used for the page, the JSON and the CSV, so R agrees with the "no data" cells. When Yp and an ethanol condition are selected, each R cell shows the note: "Excludes EtOH_45/EtOH_90, where Yp is not a measurement; differs from the paper's published Yp R."
- Tool mode computes m after dropping the ethanol Yp values, so m differs from paper mode for Yp whenever an ethanol condition is selected; this is part of why every strain's Yp R moves.
- A test checks the two modes differ only for Yp with an ethanol condition selected. With all 29 conditions selected, the tool's Yp R is therefore not the paper's, by design; the other four phenotypes are identical.

### CSV export and shareable URL (#42)

`GET /comparison.csv` takes the same query parameters as the page (`phenotype`, repeated `condition`, `profile`, `sugar_type`, `sugar_g_per_l`, `process_temperature_c`) and returns the comparison as CSV. It is built for each request and sent; no CSV is written to disk or committed (a test spies on file writes). The page shows two links for the view it is displaying: a shareable link (`?…`, the same query string) and a CSV download (`comparison.csv?…`). Both are relative, so they work under the shell's `/strain-comparison` mount. There is no server state: the view is the query string.

**Layout.** Header rows first, each a `# key` cell followed by its values. A reader skips down to the row whose first cell is `strain`; the `# table` row says so. A row is written only when its item applies (for example, sugar rows only when a sugar is given), and some keys repeat (one `condition`, `profile_note`, `gap_value`, `gap_statement`, `dataset_limit` or `hint` row per item).

**Header keys (complete list, in the order written; a test checks it against the code).** `citation`, `doi`, `evidence`, `upstream_repo`, `upstream_commit`, `phenotype`, `condition`, `sorted_by`, `sort_note`, `profile`, `profile_status`, `profile_note`, `sugar_type`, `sugar_g_per_l`, `process_temperature_c`, `gap_value`, `gap_statement`, `robustness_definition`, `robustness_sign`, `robustness_ranking`, `robustness_mode`, `robustness_label`, `robustness_paper_note`, `robustness_disabled`, `robustness_yp_ethanol_note`, `dataset_limit`, `hint_fields`, `hint`, `table`.

What they hold: the citation ("Trivellin et al. 2023 (online 2023-10-30), Life Sci Alliance 7(1):e202302215"), the DOI, the evidence label, the upstream repository and pinned commit (read from `trivellin_phenotypes.provenance.json`); the phenotype (value, label, direction); each selected condition (id, label with its real concentration); how the table is sorted, and with one condition the page's sort note; the profile, its validation status and each profile note with its source; the sugar type and concentration and the process temperature when given; every computed gap value and gap statement; the R definition, sign convention ("closer to zero = more robust"), that R is never used for ranking or sorting, the R mode (tool), then either R's label and the paper note or the message that R is disabled, and the Yp-ethanol note when Yp and an ethanol condition are selected; each static dataset limit; the names of the hint fields; and each selected condition's hint (hint, status, source, rationale, and the "unsourced; Trivellin cites …" label, or "none" if the profile has no hint for it).

**Table.** One row per strain. For each selected condition: `mean`, `sd`, `n`, `status` as text (`ok`, `no growth`, `no data`; with one condition selected, the page's wording `ranked last (no growth)` and `not ranked (no data)`) and `flags` as text (single replicate, weak SD, replicates with no growth, lag mean covers only wells that grew, Yp not a measurement in an ethanol condition). With two or more conditions: `avg rank` and `avg rank basis` ("(k of N)", or "no result (0 of N)"). With R shown: `robustness r` and `robustness note` ("(k of 3 replicates)" or the undefined reason, with the Yp-ethanol note when it applies). No number sits without its caveat column in the same row. If R is shown, every strain must have an R entry; a missing one stops the export with an error rather than writing a short row.

**Exact values.** Numbers are written with Python's shortest round-trip form (`repr`; 300.0 as `300`), so every CSV value parses to the float the JSON carries. A test compares them for five selections.

**URL rules.** The query string carries the phenotype, the conditions in the order chosen, the profile (left out for "none"), the sugar type and concentration, and the process temperature, each only if given. Anything else is rejected with HTTP 400 and a message, by the page and the CSV alike, never dropped: an unknown phenotype, condition, profile or sugar type; a sugar concentration or temperature that is not a number; a sugar type without a concentration or the reverse; a query parameter name we do not use (a typo would otherwise vanish); a single-valued parameter given twice; a condition given twice. `POST /comparison` rejects a repeated condition too (422, the same message), so the JSON and the CSV accept the same requests. A form submitted with empty fields still shows the blank form.

### Questions for the upstream authors

1. Yp R: the code includes Yp = 0.0 for `EtOH_45` and `EtOH_90`, but the text says Yp is not reported there. Was including them intended?
2. The text gives lag −0.2 and µmax −0.3 (mean R); the code gives lag −0.33 and µmax −0.22. Are the labels swapped in the text?
3. The text gives CDW −0.9; the code gives −0.97. What explains it?
4. `robusntess.Rmd` reads `~/data/data.rds`, which no script writes. Is it `Preprocessing.Rmd`'s trimmed `df_strain_long_tr.rds`?
