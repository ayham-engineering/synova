# Team Al-Nahrain-IRAQ 2026 Software

SYNOVA is the software tool of iGEM Team Al-Nahrain-IRAQ 2026, a team working on yeast fermentation of date-palm waste into ethanol. It helps a
team look at an experiment from several sides without mixing the kinds of evidence: what a model predicts, what published experiments measured,
and what the team's own lab measures. All of the tool's source code is in this repository's `main` branch, under the open-source licence below;
the competition's requirements for software projects are on the [Software Project](https://teams.igem.org/go/deliverables/software) page, and
`docs/IGEM_REQUIREMENTS.md` lists how this repository meets each one and which it does not yet.

> **Using an AI assistant (e.g. Claude Code)?** Please read [.claude/RESPONSIBLE_AI_USE.md](.claude/RESPONSIBLE_AI_USE.md) first. You remain fully responsible for everything you commit: don't misrepresent what your tool does, never commit secrets, and review every change.

> **AI use disclosure:** Most of this repository's code, tests and documentation were written with Claude Code (Anthropic), with the team reviewing and editing before each commit. The models named in the commit trailers are Claude Sonnet 5, Claude Opus 5, Claude Opus 5.5 and Claude Sonnet 5.5. Model versions changed during the project, so which model made a change is recorded commit by commit in the `Co-Authored-By` trailer, which is the authoritative record. The number of commits per model is given by `git log --format=%B | grep -o 'Co-Authored-By: Claude [^<]*' | sort | uniq -c`, and the commits with no trailer by `git log --invert-grep --grep='Co-Authored-By: Claude' --oneline` (both last run on 2026-10-20); no model is named for a commit with no trailer. Those commits are the project's own early commits (2026-09-11 to 2026-10-04) and iGEM's yearly template releases and the team setup from before the project's code. The GitLab issues carry no trailer either. One of the early commits records that the spec, ADR-0005 and CONTEXT.md entries in it were drafted with Claude Opus 5. This covers Engine 1 (kinetics, bounds, grid sweep, and the parameter records with their source locations and conditions, written from sources the assistant read itself and not yet re-checked by a team member), Engine 2 (all layers and screens), the shared shell and frontend, and Strain comparison (including the Trivellin data-table build script, and the scripts that run Trivellin's own R code to produce the robustness test fixture; the fixture values themselves come only from that upstream code). It also covers the µmax spline in `labdata/` and the script that builds its raw-curve fixtures (the values come only from Trivellin et al.'s published data). It also covers the script that builds Engine 2's test fixtures from published data (the values come only from that data and from pydeseq2's analysis of it) and the test that checks every fixture is real. It also covers the project's initial docs setup (architecture, engineering log, domain docs), the input-stage spec, tickets 25–30 and GitLab issues #25–42 (the Strain comparison work breakdown), and the specs in `docs/specs/`, the ADRs in `docs/adr/`, the architecture, engineering-log, data and plain-language docs, and the literature sourcing of Engine 1's kinetic parameters (`docs/research/`). Commits Claude co-wrote carry a `Co-Authored-By: Claude` trailer. Some AI-drafted commits and the GitLab issues carry no such trailer; they are covered by this note. No AI model is used at runtime by the tool itself: differential expression is computed by [pydeseq2](https://pydeseq2.readthedocs.io/), a deterministic statistical package, and Strain comparison only reads published measurements. Limitations: AI-assisted contributions were not independently re-derived from first principles, and AI-assisted literature sourcing can misattribute values, so cited values should be checked against their source. AI-assisted contributions go through the same review as any other change.

## Tools and Data Sources

- **Claude Code** (Anthropic) — used to help write most of the code, tests and documentation across Engine 1, Engine 2, the shell and Strain comparison (see the disclosure above). Every change is reviewed by the team before being committed; see the AI use disclosure above and [.claude/RESPONSIBLE_AI_USE.md](.claude/RESPONSIBLE_AI_USE.md). Not used at runtime by the tool itself.
- **[pydeseq2](https://pydeseq2.readthedocs.io/)** — deterministic differential-expression statistics package. Runs the raw-counts input path's DESeq2 analysis (fold change, p-value, adjusted p-value); not a machine-learning model.
- **Schurch et al. (2016) RNA-seq read counts** (test fixtures and the two example files on the Engine 2 page) — 200 genes from a published experiment on wild-type yeast against yeast with the *SNF2* gene deleted, three replicates each. Schurch NJ, Schofield P, Gierliński M, et al. *RNA* 22(6):839–851, [doi:10.1261/rna.053959.115](https://doi.org/10.1261/rna.053959.115) (CC BY 4.0), with Gierliński M, et al. *Bioinformatics* 31(22):3625–3630, [doi:10.1093/bioinformatics/btv425](https://doi.org/10.1093/bioinformatics/btv425). Counts from [bartongroup/profDGE48](https://github.com/bartongroup/profDGE48) (MIT licence, University of Dundee); raw reads at the European Nucleotide Archive, PRJEB5348. The upstream MIT licence text is kept at [tests/engine2/fixtures/LICENSE-Schurch](tests/engine2/fixtures/LICENSE-Schurch); if it covers only code, the underlying reads are public under the INSDC policy of unrestricted use (both readings are in `docs/DATA.md`). Where each fixture comes from, and each licence, is in `docs/DATA.md` and `tests/engine2/fixtures/PROVENANCE.json`.
- **SGD Gene Ontology annotation file (`sgd.gaf`)** — Saccharomyces Genome Database gene association file, used for GO-term matching (Layer 3). Downloaded from the [Saccharomyces Genome Database](https://www.yeastgenome.org/) / Gene Ontology Consortium on 2026-05-21.
- **R64 genome annotation (`R64.csv`)** — S. cerevisiae reference genome annotation (gene IDs, names, descriptions, types), sourced from SGD via Ensembl Fungi's R64 release. Used to translate gene IDs into names and annotations throughout the pipeline.
- **Literature gene catalogue** — a hand-built, 18-gene literature catalogue of genes with a published, measured ethanol/stress-tolerance effect (Engine 2 Layer 4), drawn from three papers: 12 rows are marked primary (Chen 2025: 8, Wang 2022: 4) and 6 rows come from a secondary source (the Tsegaye 2024 review) and are marked "NEEDS PRIMARY VERIFICATION":
  - Chen et al. 2025, *Biotechnol Biofuels Bioprod* 18:50 — DOI: [10.1186/s13068-025-02653-2](https://doi.org/10.1186/s13068-025-02653-2)
  - Wang et al. 2022, *Biotechnol Biofuels Bioprod* 15:11 — DOI: [10.1186/s13068-022-02109-x](https://doi.org/10.1186/s13068-022-02109-x)
  - Tsegaye et al. 2024, *Front Bioeng Biotechnol* 12:1466644 — DOI: [10.3389/fbioe.2024.1466644](https://doi.org/10.3389/fbioe.2024.1466644)
- **Chivo** and **Source Code Pro** (`shell/static/fonts/`) — the two typefaces the interface is set in (Chivo for all text, Source Code Pro for numbers), both under the SIL Open Font License 1.1 and all self-hosted so the tool makes no third-party request. They come from the `@fontsource-variable` packages pinned in `package.json`, subsetted to the Latin range; the licences are kept alongside them (see "Front-end assets").
- **Colab notebooks (`experiments/`)** — exploratory data analysis notebooks (`experiment_2_data_eda.ipynb`, `experiment_3_engine2.ipynb`, `experiment_4_standarizing.ipynb`), originally run in Google Colab against data in a Drive folder. Used for early EDA, DE/annotation merging, and cross-study normalization ahead of Engine 2's implementation; see [docs/DATA.md](docs/DATA.md) for the pipeline they form.

All data files above are kept out of git per this repo's size/data constraints (see [CLAUDE.md](CLAUDE.md)) and are archived on Zenodo only in part (see "Data and large files" below), with one documented exception: the test fixtures and example files are small real subsets of the sources above, committed with the script that built them ([ADR-0009](docs/adr/0009-test-fixtures-are-small-real-subsets.md)).

## Attributions
- **synova-v7, the team's browser prototype** (Apache-2.0) is the source of the
  batch kinetics model that is replacing Engine 1, and of the sequence tools
  planned for the Lab data app. Code ported from it carries the header
  "ported from synova-v7, the team's browser prototype" and keeps the licence
  notices it already had. The port is credited to iGEM Team Al-Nahrain-IRAQ 2026,
  and so is this repository. So far this has ported the batch kinetics model's
  equations (`engine1/kinetics.py`), its parameter records and guards
  (`engine1/parameters.py`, `engine1/data/kinetics.json`), its temperature model
  (`engine1/environment.py`, `engine1/data/environment.json`) and its
  simulation and summary figures (`engine1/simulate.py`). The one reference
  file used to check the port is copied unchanged from the prototype
  (`tests/engine1/fixtures/`). The parameter-records step ported nothing further: it re-read each
  parameter's source and rewrote the records in `engine1/data/kinetics.json` and `engine1/data/environment.json`
  with their measurement conditions and verification levels (see `docs/research/engine1-batch-model-parameter-sourcing.md`).
  The cardinal-temperature step (ticket 06) also ported nothing: it replaced the values the ported
  temperature model (`engine1/environment.py`) reads with CEN.PK113-7D's own fit from Lip et al. (2020),
  Table 1, kept in `engine1/data/environment.json`.
  The modelling-choices step (ticket 07) ported the one-at-a-time sensitivity pattern of the
  prototype's economics module (each input moved by a fraction of its value with everything else
  held, and no swing for an input at zero), adapted to move the model's kinetic values and
  read the batch's outputs, in `engine1/sensitivity.py`. It also searched for sources for four
  values and kept all four as modelling choices (see `docs/research/engine1-modelling-choices-source-search.md`).
  The uncertainty-bands step (ticket 08) ported nothing: `engine1/uncertainty.py` is new code written
  for this repository (seeded draws, percentile bands and the paired comparison), credited to
  iGEM Team Al-Nahrain-IRAQ 2026 and licensed Apache-2.0 like the rest.
  The conditions-optimizer step (ticket 09) ported the optimizer of the prototype's
  `packages/core/src/optimize.ts` to `engine1/optimizer.py`: a grid search over temperature, initial
  sugar and inoculum (inoculum on a log scale) followed by a bounded pattern-search refine, the
  rule that a run leaving more sugar than the user's limit is infeasible, the refusal to name a best
  when the objective varies by less than 0.5%, and the flag on a best that sits on a search bound.
  Left out: the economic and yield objectives and the one-at-a-time slices. Changed: a
  time-to-depletion objective, a fixed cap on simulations and a clock limit per request, a smaller
  grid, and a short ranking in place of a single answer. The module's header credits iGEM Team
  Al-Nahrain-IRAQ 2026 and keeps the Apache-2.0 notice. The same step also gave the Monte Carlo
  draws the solver tolerances the prototype used for its uncertainty runs (`engine1/simulate.py`).
  The primer-and-sequence step (ticket 16) ported the prototype's sequence tools to `labdata/sequence/`:
  FASTA reading, banded affine-gap alignment, variant calling, protein consequence, primer checking with 3′-end
  mismatches reported separately, and word-based gene finding in an assembly, together with the prototype's
  regression tests and the team's primer list (`tests/labdata/fixtures/team_qpcr_primers.csv`). Each module's header
  says it was ported from synova-v7, the team's browser prototype, credits iGEM Team Al-Nahrain-IRAQ 2026 and keeps
  the Apache-2.0 notice. New code, not ported: the off-target scan, the Ensembl reference loader and the handling of
  related genes in an assembly. The RT-qPCR step (ticket 15) and the growth-curve step (ticket 14) ported nothing.
  Each later step lists what it ported here and in `CHANGELOG.md`.

## Description
SYNOVA has four apps behind one landing page, and every result says which kind of evidence it is: **predicted** (a model calculated it),
**measured, published** (someone published the measurement) or **measured, your lab** (you measured it). The kinds are never combined into one number.

- **Engine 1** predicts one batch fermentation (yeast, sugar, ethanol and glycerol over time) from a batch kinetics model ported from the team's
  browser prototype, with uncertainty bands, a conditions optimizer and a strain-condition simulation. Its status is stated plainly: it has
  **failed validation** against one independent published fermentation and failed a consistency check against the one published date-waste study.
- **Engine 2** takes a yeast RNA-seq experiment and ranks the genes that changed, showing what is already known about each (measured evidence).
- **Strain comparison** compares 24 yeast strains on 29 growth conditions from a published dataset (measured, published).
- **Lab data** takes a lab's own fermentation runs, growth curves, RT-qPCR Ct values, primer lists and isolate sequences, computes results by published
  methods and compares a run with Engine 1's simulation (measured, your lab). It never changes a prediction.

Why the project exists, how it was built and what it cannot tell you are in `docs/` (start with `docs/PROJECT_EXPLAINED.md` and
`docs/ENGINEERING_v2.md`). See "Known limitations and future work" below.

## Installation
Needs Python 3.12.

```
make install
```

This creates `venv/` and installs the pinned dependencies (`requirements-dev.txt`, which includes the runtime ones). To install only what the tool
needs to run, use `pip install -r requirements.txt` inside a virtual environment. Nothing else has to be installed: `make install && make run` runs
all four apps from a fresh clone. Two parts work on less data until you install reference files that are not in git - Engine 2 on bundled
annotation subsets, and Lab data's primer and isolate-sequence tools with their genome checks switched off. Each says so on its own page; see
"Usage" and "Data and large files" below.

## Usage
The tool is a local web app. The **shell** (`shell/`) serves the landing page and mounts the four apps beneath it, so one address reaches the whole tool:

```
make run
```

(or `uvicorn shell.app:app --reload`). Then open `http://127.0.0.1:8000/`: Engine 1 is at `/engine1/`, Engine 2 at `/engine2/`, Strain comparison at
`/strain-comparison/` and Lab data at `/lab-data/`.

Engine 1, Engine 2, Strain comparison and Lab data can each also run on their own (ADR-0005):

```
uvicorn engine1.app:app --reload
uvicorn engine2.app:app --reload
uvicorn labdata.app:app --reload
```

Run on its own, Lab data has no simulation to compare a fermentation run with, and says so. Each app answers at `/health`, under the shell at
`/engine1/health`, `/engine2/health` and so on.

### On a fresh clone, before you install any reference file

No missing local file stops the tool or faults a page. Engine 1, Strain comparison, and Lab data's fermentation-run, growth-curve and RT-qPCR
tools read only files that are committed, so they are complete from the start. Two parts are not:

- **Engine 2** reads its three reference files (`R64.csv`, `sgd.gaf` and the literature catalogue) if they are installed, and otherwise falls
  back to small real subsets of the same sources committed under `engine2/data/fallback/`. The example file then runs the whole way to the
  ranked-genes page, but only the genes in those subsets get a name, a description, GO terms and literature-catalogue entries. Every other gene
  - including every gene of your own experiment that is outside the subsets - is still ranked and still shown, marked `unresolved`, and never
  dropped. The catalogue size and the GAF row counts shown on the page are the subsets' and not the full files'. Every Engine 2 page says, while
  a subset is in use, that the full annotation is not installed and how to install it. The subsets are never presented as the full annotation.
  Installing the full files (see "Data and large files" below) changes nothing else: an `ENGINE2_*_PATH` setting and a file in `Data/` both keep
  priority over the bundled subset, for each of the three files separately.
- **Lab data's primer and isolate-sequence tools** need the Ensembl reference genome, which `make reference` downloads. Without it the page says
  the reference is not installed, names `make reference`, and lists the checks it could not do: whether each primer binds its own gene, where
  else in the genome it could bind, and the comparison of an isolate's sequences with the reference genes. There is no subset fallback here,
  because these tools compare sequences with the genome itself, so a partial genome would give wrong answers rather than fewer answers. Your
  primer list and mismatch limit are still read and checked, so a mistake in them is still reported.

### The stored examples, and the hosted copy

Presentation mode opens Engine 1 and Engine 2 on fixed examples that always give the same result, so their results are stored instead of being
worked out on every visit: `engine1/example_run.json` and `engine2/data/example_result.json`. `scripts/build_example_cache.py` writes both, by
calling the engines' own code, and a test (`tests/shell/test_example_cache.py`) fails if a stored file differs from a fresh computation. Run the
script again after anything that changes the examples' numbers. Engine 2's stored example is used only while Engine 2 reads the bundled reference
subsets; with the full files installed it is worked out as before. A run of your own is never stored.

`pydeseq2` and `scipy` are imported inside the routes that use them, so the app starts without them. On the hosted copy (Render sets
`RENDER=true`) the Engine 1 and Engine 2 pages add a notice that the copy is limited and point back to the run instructions above.

Run the tests and the type check with `make test` (or `pytest`, then `mypy`).

## Front-end assets
The interface uses two bundled OFL fonts (Chivo and Source Code
Pro). They come from npm, are pinned in `package.json` and
`package-lock.json`, and are copied into `shell/static/fonts/` by
`npm ci && npm run vendor`; the copies are committed, so running the app
needs no Node and no network. Motion uses the browser's own Web Animations
API, except presentation mode, which uses GSAP 3.15.1 (pinned the same way,
copied to `shell/static/vendor/`, under the GSAP standard no-charge licence).

## Visual tests
A real browser drives the shell. Every page is checked at 360 and 1280 px, in
the light and the dark theme, for sideways overflow, clipped text, controls
under 24×24 px, a visible focus ring on every tab stop and AA text contrast.
Six pages or sections are also compared with approved reference images (the
landing page, the opening of Engine 1, Engine 2 and Strain comparison). These
tests are optional: without the browser they skip, saying why, and the core
suite runs everywhere.

```
venv/bin/python -m playwright install chromium
venv/bin/python -m pytest -m visual
```

Reference images change only on request:

```
venv/bin/python -m pytest -m visual --update-visual-references
```

Review every regenerated image in `tests/visual/references/` before
committing it: an update accepts whatever the page now looks like, including
a regression.

## Documentation
`docs/` holds the project's working design documentation — architecture,
domain glossary, ADRs, specs, and engineering log. These are **working
drafts**, updated as Engine 2 evolves, not a finished or stable reference.

## Known limitations and future work
**Engine 1 has been rebuilt and has failed validation.** The earlier engine,
built from Ghose and Tyagi (1979), failed its check against the only
published date-waste study, because temperature acted on growth only, and it
did not account for all the sugar it consumed: 45 to 60% of the consumed
sugar's mass at 20 to 35 °C in the team's own check. It was retired on
2026-10-19. Its code and tests are kept in `legacy/engine1/` and nothing in
the website serves it. The replacement is a batch kinetics model ported from
synova-v7, the team's browser prototype. It is solved with scipy's Radau method and
reproduces the prototype's reference output at all 289 time points within 1e-5 g/L
(port fidelity: the Python copy is faithful to the original; this is not validation).
On the date-waste consistency check (a qualitative comparison of the order of conditions with Ahmad et al. 2021, not validation) it **failed** on 2026-10-19: at 36 h it ranks 30 °C with 50% seed culture first (the paper's best is 25%), and at 72 h 22 conditions tie. The failure is kept as a strict expected failure and no value was changed. The study's abstract reports 15% v/v ethanol while its own Table 2 maximum is 11.4 mL per 100 mL. On engine validation (the pre-registered comparison with an independent published anaerobic batch of a CEN.PK-lineage yeast, van Aalst et al. 2023, whose paper supplies no model parameter) it **failed all four tests** on 2026-10-19: it made 2.4 g/L of ethanol by 13.25 h where 7.6 g/L was measured, and took 23.7 h to use up the sugar where 13.1 h was measured. The failure is kept as a strict expected failure and no value was changed; it is one comparison on one yeast in one medium. Its final ethanol yield is a cited input, not a prediction, and temperature
changes only the speed of a batch. It shows seeded uncertainty bands that understate the real uncertainty (values with no published spread are held fixed), and several of its
values are modelling choices that no source supports; the page lists each with its source or tag. Details: `docs/adr/0008-replace-engine-1-with-the-batch-kinetics-model.md`
and `docs/ENGINEERING_v2.md`, cycles 19, 20 and 22. The yeast-GEM genotype
side described in `docs/ARCHITECTURE.md` is not built and is outside the
rebuild, because a gene-to-yield prediction would break the project's rule
against merging measured and predicted evidence.

Strain-condition simulation: Engine 1 can simulate one Trivellin et al. 2023 strain under 17 of their 29 conditions by multiplying the model's maximum growth rate by that strain's measured growth ratio (its rate under the condition over CEN.PK113-7D's on 20 g/L glucose). The 12 other conditions are shown disabled with their reasons. The bands come from the strain's replicates and are not a full uncertainty estimate; carrying a plate ratio into a fermenter simulation is a modelling choice; and because the model failed validation, the output is predicted evidence only and never enters Strain comparison.

Lab data (`/lab-data/`): a fourth app for a lab's own measurements, kept apart from the model. Its first feature compares an uploaded fermentation run with Engine 1's simulation of the same conditions, showing the error for each variable at each time. The run goes in a documented CSV template (download it from the page: `# key: value` lines for the conditions and methods, then a table of time_h, biomass_g_per_l, sugar_g_per_l, ethanol_g_per_l and optionally glycerol_g_per_l). Nothing is fitted: calibration would need a pre-registered held-out design and is future work. Growth curves go in a second documented template (`# key: value` protocol lines for strain, reference strain, medium, plate format, temperature, instrument, signal type, blank correction and growth-rate method, then `time_h` and one column per well named `lab_N`, `reference_N` and optionally `blank_N`); Lab data works out each well's maximum growth rate by the Trivellin et al. method and the growth ratio of the strain over its reference, and can hand the ratio to Engine 1 (only when the reference is CEN.PK113-7D) and show it in Strain comparison as the lab's own measurement beside, and never in, the ranking. See `docs/adr/0011-lab-data-is-a-separate-mounted-app.md` and `docs/adr/0012-lab-growth-ratio-row-is-shown-beside-the-ranking-and-never-in-it.md`.

RT-qPCR: Lab data also works out fold changes from a lab's raw Ct values (a documented CSV template with `# efficiency_GENE` and `# systematic_id_GENE` lines and a table of `sample_type, sample, gene, replicate, ct`, where sample_type is `sample`, `no_rt` or `no_template`), by 2^-ΔΔCt (Livak and Schmittgen 2001), the efficiency-corrected ratio (Pfaffl 2001) and normalisation to several reference genes (Vandesompele et al. 2002). Uncertainty is shown only where a cited paper gives a method; quality limits are the lab's own settings and stay off until set. The fold changes can be shown beside Engine 2's reference data for the same genes at `/engine2/lab-genes`, joined on the systematic name. They never change a prediction.

Primers and sequences: Lab data checks any primer list against the Ensembl reference and an isolate's sequences against the reference genes (`labdata/sequence/`, ported from synova-v7, the team's browser prototype). Install the reference once with `make reference` (about 4 MB from Ensembl Genomes Fungi release 63, SHA-256 checked, kept out of git); `make reference-check` verifies the checksum again over the network. Reference sequences are Ensembl records: Ensembl "imposes no restrictions on access to, or use of, the data provided" (ensembl.org/info/about/legal/disclaimer.html) and is credited here. Sequence results never change a prediction.

Future work (not scheduled):
- **Calibration on wet-lab time-course data**: fit the same equations to
  a strain's own sugar, ethanol and biomass time-courses.
- **Date-variety feedstock presets**, once a published composition table
  passes our checks (units, basis, moisture, sugars consistent with total
  carbohydrate). None found so far does.
- **Multi-strain comparison**, predicted only, never shown with or merged
  into Strain comparison's measured data.

## Data and large files
Source code lives here; data files, model weights and large artefacts stay out of git (see `.gitignore`) and are meant for [Zenodo](https://teams.igem.org/go/deliverables/software/zenodo).

**Data deposit.** The team's data and scripts are on Zenodo: https://doi.org/10.5281/zenodo.23533297 (the record was published on 2026-10-18 as version 1, and version v3 was published on 2026-10-21). The literature catalogue is not published in that record, because the team has not chosen its licence. The record holds the data and scripts for a re-analysis of public RNA-seq studies of ethanol-producing *Saccharomyces cerevisiae*, and no prediction model. Its files are `DESeq2_Experimental_model.zip`, `exp1_colab.ipynb`, `exp6_deseq2_code_reconstructed.py`, `Gene exprassion counts.zip` (spelled that way on the record), `Metadata.zip` (which holds `ethanol yeild.csv` and `R64.csv`), `README(1).txt`, `RNA_SNPs.zip` and `sgd.gaf`. Of its two result tables, `exp6 DESeq2.csv` could not be reproduced from the record's own counts, and the other, `exp1 DESeq2.csv`, is unreviewed. Engine 2's `R64.csv` (inside `Metadata.zip`) and `sgd.gaf` can be taken from the record; their sizes and SHA-256 checksums are in `docs/DATA.md`. The literature catalogue must still come from a team member, so Engine 2's test fixtures cannot be rebuilt from a clean clone yet.

What a clean clone needs from outside git:

- **Engine 2** uses three reference files in a `Data/` folder (or at the paths in `ENGINE2_R64_PATH`, `ENGINE2_GAF_PATH` and `ENGINE2_CATALOG_PATH`): `R64.csv`, `sgd.gaf` and `literature_gene_catalog (2).csv`. `R64.csv` and `sgd.gaf` are in the Zenodo record and the literature catalogue is not (see above); their sizes, SHA-256 checksums, sources and licences are listed in `docs/DATA.md` ("Obtaining Engine 2's data files"). `sgd.gaf` can also be downloaded from a pinned Gene Ontology release by `python -m tests.engine2.build_fixtures` when rebuilding the test fixtures. The tests and the example files need none of these: they use small real subsets committed with the scripts that built them, and Engine 2 falls back to three of those subsets (`engine2/data/fallback/`) when a full file is not installed, saying so on every page (see "On a fresh clone" above and `docs/DATA.md`).
- **Lab data's primer and sequence tools** need the Ensembl reference: run `make reference` (about 4 MB, SHA-256 checked). Without it the tools' genome checks are switched off and the page says so; nothing errors.
- The Strain comparison table is committed and is rebuilt by `make reproduce`.

## Contributing
This repository is a competition project and is not currently seeking outside contributions, but the code is open and issues are welcome. To work on
it: `make install`, then `make test` (pytest and mypy; browser tests skip themselves until `venv/bin/python -m playwright install chromium`). Rules the
code keeps, which a change must too: no data files, model weights or large artefacts in git; no invented test data (every fixture is real or real with
one named defect, and says its source and licence); every number on a page shows its unit and where it came from; a check against the outside world
is written down before it is run and is never edited after a result; every dependency is pinned. `docs/ENGINEERING_v2.md` is the log of what was
designed, built, tested and learned, and `docs/adr/` records the decisions.

## Authors and acknowledgment
Built by iGEM Team Al-Nahrain-IRAQ 2026 (Al-Nahrain University, Iraq), with Claude Code (Anthropic) as an assistant (see the AI use disclosure above). The
data come from published work credited under "Tools and Data Sources", "Attributions" and "Datasets"; the wet-lab contact for the team's sucrose
medium is named in `docs/DATA.md`.

### Datasets
- **Strain comparison** reads a derived copy of the phenotype data from Trivellin, Rugbjerg
  and Olsson, "Performance and robustness analysis reveals phenotypic trade-offs in yeast",
  *Life Science Alliance* 7(1) e202302215 (2023), [DOI 10.26508/lsa.202302215](https://doi.org/10.26508/lsa.202302215).
  The data come from [cectri/Robustness_Trade-offs](https://github.com/cectri/Robustness_Trade-offs)
  at commit `923a2e8`, under the MIT licence (copied to
  [strains/data/LICENSE-Trivellin](strains/data/LICENSE-Trivellin)). The table is rebuilt with
  `python -m strains.build_trivellin_table`. See docs/DATA.md and ADR-0007.
- **The µmax method check** uses the raw growth curves of two strains from the same Trivellin et al.
  repository and commit (MIT; licence at
  [tests/labdata/fixtures/LICENSE-Trivellin](tests/labdata/fixtures/LICENSE-Trivellin)) and follows their
  method: a smoothing spline of the log signal, as in their script and the R package growthrates. The
  spline is our own Python code, written from R's and growthrates' published documentation and R's documented
  return values (no GPL source read). It reproduces their published µmax for the 160 growing wells of the two
  strains within 0.07% and their 14 no-growth calls exactly (ADR-0010).

## License
This repository is licensed under the [Apache License 2.0](LICENSE), an OSI-approved open-source licence: you may use, modify and distribute it,
provided you keep the licence and attribution notices. Third-party data and code keep their own licences, listed under "Tools and Data Sources",
"Attributions" and "Datasets" and in `docs/SOURCES.md` and `docs/DATA.md`.
