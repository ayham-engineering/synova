# Team Al-Nahrain-IRAQ 2026 Software

If your team competes in the [**Software & AI** village](https://villages.igem.org) or wants to
apply for the [**Best Software** award](https://competition.igem.org/judging/awards/special), you **MUST** host all the
source code of your team's software tool in this repository, `main` branch. By the **Wiki Freeze**, a
[release](https://docs.gitlab.com/ee/user/project/releases/) will be automatically created as the judging artifact of
this software tool. You will be able to keep working on your software after the Grand Jamboree.

See the [Software Project](https://teams.igem.org/go/deliverables/software) page for the full requirements (including the
open-source license requirement; note that **Software & AI** village teams are not eligible for the Best Software award).

> If your team does not have any software tool, you can totally ignore this repository. If left unchanged, this
repository will be automatically deleted by the end of the season.

> **Using an AI assistant (e.g. Claude Code)?** Please read [.claude/RESPONSIBLE_AI_USE.md](.claude/RESPONSIBLE_AI_USE.md) first. You remain fully responsible for everything you commit: don't misrepresent what your tool does, never commit secrets, and review every change.

> **AI use disclosure:** Most of this repository's code, tests and documentation were written with Claude Code (Anthropic; Claude Sonnet 5, Claude Opus 5 and Claude Opus 5.5), with the team reviewing and editing before each commit. This covers Engine 1 (kinetics, bounds, grid sweep), Engine 2 (all layers and screens), the shared shell and frontend, and Strain comparison (including the Trivellin data-table build script, and the scripts that run Trivellin's own R code to produce the robustness test fixture; the fixture values themselves come only from that upstream code). It also covers the project's initial docs setup (architecture, engineering log, domain docs), the input-stage spec, tickets 25–30 and GitLab issues #25–42 (the Strain comparison work breakdown), and the specs in `docs/specs/`, the ADRs in `docs/adr/`, the architecture, engineering-log, data and plain-language docs, and the literature sourcing of Engine 1's kinetic parameters (`docs/research/`). Commits Claude co-wrote carry a `Co-Authored-By: Claude` trailer. Some AI-drafted commits and the GitLab issues carry no such trailer; they are covered by this note. No AI model is used at runtime by the tool itself: differential expression is computed by [pydeseq2](https://pydeseq2.readthedocs.io/), a deterministic statistical package, and Strain comparison only reads published measurements. Limitations: AI-assisted contributions were not independently re-derived from first principles, and AI-assisted literature sourcing can misattribute values, so cited values should be checked against their source. AI-assisted contributions go through the same review as any other change.

## Tools and Data Sources

- **Claude Code** (Anthropic) — used to help write most of the code, tests and documentation across Engine 1, Engine 2, the shell and Strain comparison (see the disclosure above). Every change is reviewed by the team before being committed; see the AI use disclosure above and [.claude/RESPONSIBLE_AI_USE.md](.claude/RESPONSIBLE_AI_USE.md). Not used at runtime by the tool itself.
- **[pydeseq2](https://pydeseq2.readthedocs.io/)** — deterministic differential-expression statistics package. Runs the raw-counts input path's DESeq2 analysis (fold change, p-value, adjusted p-value); not a machine-learning model.
- **SGD Gene Ontology annotation file (`sgd.gaf`)** — Saccharomyces Genome Database gene association file, used for GO-term matching (Layer 3). Downloaded from the [Saccharomyces Genome Database](https://www.yeastgenome.org/) / Gene Ontology Consortium on 2026-05-21.
- **R64 genome annotation (`R64.csv`)** — S. cerevisiae reference genome annotation (gene IDs, names, descriptions, types), sourced from SGD via Ensembl Fungi's R64 release. Used to translate gene IDs into names and annotations throughout the pipeline.
- **Literature gene catalogue** — a hand-built, 18-gene catalogue of genes with a published, measured ethanol/stress-tolerance effect (Engine 2 Layer 4), drawn from three papers:
  - Chen et al. 2025, *Biotechnol Biofuels Bioprod* 18:50 — DOI: [10.1186/s13068-025-02653-2](https://doi.org/10.1186/s13068-025-02653-2)
  - Wang et al. 2022, *Biotechnol Biofuels Bioprod* 15:11 — DOI: [10.1186/s13068-022-02109-x](https://doi.org/10.1186/s13068-022-02109-x)
  - Tsegaye et al. 2024, *Front Bioeng Biotechnol* 12:1466644 — DOI: [10.3389/fbioe.2024.1466644](https://doi.org/10.3389/fbioe.2024.1466644)
- **Inter** and **Source Serif 4** (`shell/static/fonts/`) — the two typefaces the interface is set in, both under the SIL Open Font License 1.1 and both self-hosted so the tool makes no third-party request. Variable fonts subsetted to the Latin range with `fonttools`; the licences are kept alongside them.
- **Colab notebooks (`experiments/`)** — exploratory data analysis notebooks (`experiment_2_data_eda.ipynb`, `experiment_3_engine2.ipynb`, `experiment_4_standarizing.ipynb`), originally run in Google Colab against data in a Drive folder. Used for early EDA, DE/annotation merging, and cross-study normalization ahead of Engine 2's implementation; see [docs/DATA.md](docs/DATA.md) for the pipeline they form.

All data files above are kept out of git per this repo's size/data constraints (see [CLAUDE.md](CLAUDE.md)) and are not yet archived on Zenodo.

## Description
Let people know what your project can do specifically. Provide context and add a link to any reference visitors might
be unfamiliar with (for example your team wiki). A list of Features or a Background subsection can also be added here.
If there are alternatives to your project, this is a good place to list differentiating factors.

## Installation
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage
The tool is a local web app. The **shell** (`shell/`) serves the landing page
and mounts both engines beneath it, so one address reaches the whole tool:

```
uvicorn shell.app:app --reload
```

Then open `http://127.0.0.1:8000/` — Engine 2 is at `/engine2/`, Strain comparison at `/strain-comparison/`, Engine 1 at
`/engine1/`.

Each engine also remains runnable on its own, exactly as before (ADR-0005):

```
uvicorn engine2.app:app --reload
uvicorn legacy.engine1.app:app --reload
```

Either way, each engine answers at its own `/health` for a status response —
`http://127.0.0.1:8000/health` when an engine is run standalone, and
`/engine1/health` or `/engine2/health` under the shell.

Run the test suite with:

```
pytest
```

Type-check `engine2/`, `shell/` and `strain_comparison/` with:

```
mypy
```

## Front-end assets
The interface uses three bundled OFL fonts (Fraunces, Source Serif 4, IBM
Plex Sans). They come from npm, are pinned in `package.json` and
`package-lock.json`, and are copied into `shell/static/fonts/` by
`npm ci && npm run vendor`; the copies are committed, so running the app
needs no Node and no network. Motion uses the browser's own Web Animations
API; there is no animation library.

## Visual tests
A real browser drives the shell and compares each page with approved
reference images at 1280 and 360 px. They are optional: without the browser
they skip, saying why, and the core suite runs everywhere.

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
**Engine 1 fails its validation check.** Its ranking of fermentation
conditions does not recover the published optimum it is checked against,
because temperature acts on growth only; its rankings are not usable for
choosing a temperature or an inoculum size. The Engine 1 page states this
before any run. Details: `docs/ENGINEERING_v2.md`, cycles 19-20. The
yeast-GEM genotype side described in `docs/ARCHITECTURE.md` is not built.

Future work (not scheduled):
- **Rebuild Engine 1 on a source that passes a reproduction gate**: the
  paper's own experiments must be reproduced from its printed parameters
  before any model code. Candidates: Coleman, Fish & Block 2007 (pending
  the authors' reply on inconsistent table values) and Rivera et al. 2017
  (pending full-text access).
- **Calibration on wet-lab time-course data**: fit the same equations to
  a strain's own sugar, ethanol and biomass time-courses.
- **Date-variety feedstock presets**, once a published composition table
  passes our checks (units, basis, moisture, sugars consistent with total
  carbohydrate). None found so far does.
- **Multi-strain comparison**, predicted only, never shown with or merged
  into Strain comparison's measured data.

## Data and large files
Keep this repository for **source code**. For datasets, machine-learning model weights, large media, and other heavy
artifacts, use [Zenodo](https://teams.igem.org/go/deliverables/software/zenodo) — it gives each upload a citable DOI and
is the recommended long-term archive for iGEM teams. Reference your Zenodo records from this README so judges and future
teams can find them.

## Contributing
State if you are open to contributions and what your requirements are for accepting them.

For people who want to make changes to your project, it's helpful to have some documentation on how to get started.
Perhaps there is a script that they should run or some environment variables that they need to set. Make these steps
explicit. These instructions could also be useful to your future self.

You can also document commands to lint the code or run tests. These steps help to ensure high code quality and reduce
the likelihood that the changes inadvertently break something. Having instructions for running tests is especially
helpful if it requires external setup, such as starting a Selenium server for testing in a browser.

## Authors and acknowledgment
Show your appreciation to those who have contributed to the project.

### Datasets
- **Strain comparison** reads a derived copy of the phenotype data from Trivellin, Rugbjerg
  and Olsson, "Performance and robustness analysis reveals phenotypic trade-offs in yeast",
  *Life Science Alliance* 7(1) e202302215 (2023), [DOI 10.26508/lsa.202302215](https://doi.org/10.26508/lsa.202302215).
  The data come from [cectri/Robustness_Trade-offs](https://github.com/cectri/Robustness_Trade-offs)
  at commit `923a2e8`, under the MIT licence (copied to
  [strains/data/LICENSE-Trivellin](strains/data/LICENSE-Trivellin)). The table is rebuilt with
  `python -m strains.build_trivellin_table`. See docs/DATA.md and ADR-0007.

## License
This repository is licensed under the [Apache License 2.0](LICENSE) — a permissive
open-source license recommended for software (Creative Commons licenses are *not*
intended for source code). You are free to use, modify, and distribute this software,
provided you keep the license and attribution notices. If you prefer different terms
for your own tool, you may replace this license, but it must remain an
[OSI-approved open-source license](https://opensource.org/licenses).

