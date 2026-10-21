# iGEM software requirements: compliance checklist

Maps each requirement to the file or command that satisfies it. The list follows
the team's brief and this repo's hard constraints ([CLAUDE.md](../CLAUDE.md)); check it
against the official [Software Project](https://teams.igem.org/go/deliverables/software)
page before submission. Audited 2026-10-09 (#49); open rule failures added 2026-10-19 (ticket 07).

Status: **done** = verified from a clean clone; **pending — Ayham** = README prose
the team lead is writing.

| # | Requirement | Status | Where / how to check |
|---|---|---|---|
| 1 | OSI-approved open-source licence | done | [LICENSE](../LICENSE): Apache 2.0 (OSI-approved), notice filled in as `Copyright 2026 iGEM Al-Nahrain-IRAQ 2026` |
| 2 | Third-party licences respected | done | Trivellin et al. 2023 article: CC BY 4.0. Upstream code and data repo (cectri/Robustness_Trade-offs): MIT, kept at [strains/data/LICENSE-Trivellin](../strains/data/LICENSE-Trivellin) and, for the raw growth curves used to check the µmax method, at [tests/labdata/fixtures/LICENSE-Trivellin](../tests/labdata/fixtures/LICENSE-Trivellin). Test fixtures and example files: Schurch et al. 2016 counts (MIT repository, licence kept at [tests/engine2/fixtures/LICENSE-Schurch](../tests/engine2/fixtures/LICENSE-Schurch), article CC BY 4.0, raw reads at ENA under the INSDC unrestricted-access policy), R64 from Ensembl ("no restrictions on access to, or use of, the data"), SGD (CC BY 4.0 badge) and the Gene Ontology Consortium (CC BY 4.0), each read at its source on 2026-10-19 and quoted in [DATA.md](DATA.md). **One reading is a judgement the team accepted as low-risk on 2026-10-19:** the count table's MIT licence refers to software and documentation. Code ported from synova-v7 (the team's browser prototype, Apache-2.0) carries its credit header. Engine 1's agreement with the prototype's reference output is port fidelity and is not validation; the engine remains unvalidated. Fonts: OFL texts in `shell/static/fonts/`. See below |
| 3 | Dependencies pinned exactly | done | [requirements.txt](../requirements.txt) (runtime, 57 packages) and [requirements-dev.txt](../requirements-dev.txt) (adds tests, mypy, browser tests, notebooks; 102 more). Every line is `==`, transitive packages included. Check: `grep -vE '^(#\|-r\|$)' requirements*.txt \| grep -vc '=='` prints 0 for each file |
| 4 | Installs on a fresh machine | done | `make install` (creates `venv/`, installs `requirements-dev.txt`). Needs **Python 3.12** (`PYTHON=` overrides the interpreter); stops with a message if 3.12 is not found. Verified in a clean clone with Python 3.12 |
| 5 | Runs | done | `make run` serves the shell at http://127.0.0.1:8000 (`PORT=…` to change) |
| 6 | Tests pass | done | `make test` runs pytest, then mypy. Browser tests skip themselves until `venv/bin/python -m playwright install chromium` is run |
| 7 | Results reproducible | done | `make reproduce` rebuilds [strains/data/trivellin_phenotypes.csv](../strains/data/trivellin_phenotypes.csv) from the pinned upstream commit (needs network), fails if the file differs from the committed one, checks its SHA-256, then runs the retired Engine 1's date-waste check (`tests/legacy`), which reports its known, expected failure (2 xfailed; [ENGINEERING_v2.md](ENGINEERING_v2.md) cycle 19) |
| 8 | Repo size under 50 MB | done | `.git` is about 41 MB (`du -sb .git`; the project's own stop line is 47,000,000 bytes). Since the ui-redesign there are six visual-test reference images, lossless WebP, 0.56 MB in all; older references remain in history; see below |
| 9 | No data, weights or large artefacts in git | done | [.gitignore](../.gitignore). Documented exceptions: the 308 KB Trivellin table and its test fixture ([ADR-0007](adr/0007-commit-derived-trivellin-table.md)), and the small real test fixtures and example files for Engine 2, about 200 KB in all (175 KB of fixture data, its provenance record, and a 12 KB copy of two files as the visitor examples), each registered with its source, licence and checksum ([ADR-0009](adr/0009-test-fixtures-are-small-real-subsets.md)) |
| 10 | No compiled binaries committed | done | Tracked files by type: `.py .md .html .csv .png .txt .woff2 .json .js .ipynb .ini`. No `.so .dll .exe .whl .pyc .pkl .zip` or other executables. WebP images are the six visual-test references; woff2 are the self-hosted fonts |
| 11 | No secrets or `.env` | done | Nothing tracked matches; keep it that way |
| 12 | Source on the team's iGEM GitLab main branch | done | `origin` is `gitlab.igem.org/2026/software/al-nahrain-iraq/synova.git` |
| 13 | AI use disclosed (model, data source, evaluation, limitations) | pending — Ayham | A disclosure paragraph exists in [README.md](../README.md) (top, and "Tools and Data Sources"). It names the four Claude models found in the commit trailers with their date ranges, says that model versions changed during the project, and says that fourteen commits carry no trailer (seven of the project's own early commits and seven iGEM template and setup commits), so no model is named for them. Ayham to review the wording |
| 14 | README: what the tool is and does | done (to be reviewed by Ayham) | README "Description" (rewritten 2026-10-20: the four apps, the three kinds of evidence, Engine 1's status) |
| 15 | README: install and usage | done (to be reviewed by Ayham) | README "Installation" and "Usage": `make install`, `make run`, `make test`, the four apps' addresses, `make reproduce`, `make reference` |
| 16 | README: licence statement | done (to be reviewed by Ayham) | README "License" (Apache-2.0, third-party licences pointed to) |
| 17 | README: data sources and attribution | pending — Ayham | README "Datasets"; add the Trivellin attribution below |
| 18 | README: known limitations | done (to be reviewed by Ayham) | README "Known limitations and future work": Engine 1 failed validation and the date-waste consistency check; what each Lab data feature cannot do |
| 19 | README: contributing and authors | done (to be reviewed by Ayham) | README "Contributing" and "Authors and acknowledgment" (the team, not individuals) |
| 20 | Attributions Form | pending — Ayham | iGEM form, outside the repo. The wet-lab contact cited in `docs/DATA.md`, the strain-comparison spec and the profile notes is Teeba Waddah |
| 21 | No unsourced claims shown as evidence | done for Strain comparison; **4 open rule failures for Engine 1** (see "Open rule failures" below) | Strain comparison offers only "No profile" and "Pretreated lignocellulosic waste" (16 sourced hints). The 46 interpretation-only hints were moved to [research/unverified-profile-hints.md](research/unverified-profile-hints.md), marked "our interpretation, not sourced" (#49) |
| 23 | Engine validation status stated plainly | done | Engine 1 is reported as **failed validation** (README, Engine 1 page, CONTEXT.md): the pre-registered comparison with van Aalst et al. 2023 failed all four tests. `tests/engine1/test_engine_validation.py` keeps the failure as a strict expected failure |
| 24 | Engine 2's data outside git can be obtained from a clean clone | **partly done; needs a person** | Listed with size, SHA-256, source and licence in [DATA.md](DATA.md) ("Obtaining Engine 2's data files"); `sgd.gaf` downloads from a pinned Gene Ontology release; an upload-ready Zenodo folder is built outside the repository by `scripts/build_zenodo_package.py`. **Done:** the team's Zenodo record (https://doi.org/10.5281/zenodo.23533297, version v3 published on 2026-10-21) holds `R64.csv` (inside `Metadata.zip`) and `sgd.gaf`, with the sizes and SHA-256 pinned in DATA.md (checked 2026-10-21). **Not done:** the literature catalogue is not in the record, because the team has not chosen its licence, so it must come from a team member, and Engine 2's test fixtures cannot be rebuilt from a clean clone yet. |
| 22 | Future work stated honestly | done | The Strain comparison page says, under the dataset limits, that Iraqi isolates are future work, not data |

## Open rule failures

The project's rule is that no value shown as evidence is unsourced. These values break it. Each is shown on the Engine 1 page as a modelling choice with a plain explanation, and the page shows how much each one changes a prediction. The search for a source is logged in [research/engine1-modelling-choices-source-search.md](research/engine1-modelling-choices-source-search.md) (searches on 2026-10-19; abstracts only; not yet verified by the team). Each stays open until a published source that gives the value for the yeast behind the model's other values is found and read.

| # | Value | Used as | Why it fails the rule | What was found | Status |
|---|---|---|---|---|---|
| F1 | Ki,S, 150 g/L (sugar level at which sugar starts to slow growth) | The constant in the equation for growth, in g/L | The one paper found (Thatipamala et al. 1992, abstract) gives a level above which sugar began to slow the yeast, which is not the constant the equation needs. Using it as the constant is the team's choice. | No paper whose reachable text gives the constant for this yeast | **open** |
| F2 | nx, 1 (shape of ethanol's effect on growth) | The exponent in the growth equation, a plain number | The abstract of Ghose and Tyagi (1979) reports a straight line for one other strain, and Luong (1985) writes the relation with an exponent for a third strain without giving its value in the abstract. Neither full text was reached. | Abstract-level support for the form only, for another strain | **open** |
| F3 | np, 1 (shape of ethanol's effect on upkeep) | The exponent on the maintenance term, a plain number | The straight line in the Ghose and Tyagi abstract is for ethanol production, a different quantity from the upkeep term. | No paper found gives a value for the upkeep term | **open** |
| F4 | kd, 0 1/h (yeast death rate) | The loss rate of the yeast during a batch | No source read gives a rate for this yeast in a closed batch. Zero means no yeast die. | Five abstracts mention yeast death in fermentations, with no rate | **open** |

These four are the only rule failures the project holds for unsourced numbers in Engine 1. Other numbers are sourced, with their reading levels (full text, abstract only, source not reached) on the page and in [research/engine1-batch-model-parameter-sourcing.md](research/engine1-batch-model-parameter-sourcing.md), and several carry warnings that the conditions they were measured under differ from the model's use. The depletion threshold (1 g/L) is a definition and not a measurement, and the page says so.

## Trivellin et al. 2023: licence and attribution

- **Article** (Life Science Alliance 7(1):e202302215, DOI 10.26508/lsa.202302215): the
  journal page says "© 2023 Trivellin et al." and "available under a Creative Commons
  License (Attribution 4.0 International)", **CC BY 4.0**. (Read from the journal's
  page, the first 100,000 of 175,734 characters, which held the licence statement.)
- **Code and data we actually pull** (github.com/cectri/Robustness_Trade-offs at commit
  `923a2e8`): **MIT**, © 2023 cectri. MIT requires the copyright and permission notice
  to travel with copies; that is [strains/data/LICENSE-Trivellin](../strains/data/LICENSE-Trivellin).
- **For redistributing our derived table**, CC BY 4.0 requires: credit the authors,
  cite the paper, link the licence (https://creativecommons.org/licenses/by/4.0/),
  and **say the data were changed**. Ours are: wells dropped by the paper's preprocessing,
  lag = 0 set to NA, a no-growth flag and a derived dose column added
  ([DATA.md](DATA.md)). It must not suggest the authors endorse the tool. The MIT
  notice stays beside the table.
- Suggested README wording (Ayham to edit): "Phenotype data: Trivellin et al. (2023), Life
  Sci Alliance 7(1):e202302215, CC BY 4.0, obtained via cectri/Robustness_Trade-offs
  (MIT). Modified: filtered and reshaped as described in docs/DATA.md."

## Repo size

- `.git`: 41,519,036 bytes after the ui-redesign reference swap (2026-10-20); the final figure is in
  `docs/ENGINEERING_v2.md` (UI redesign entry).
- At HEAD: six visual-test references, lossless WebP, 560,110 bytes in all; the largest is 136 KB.
- History: the 34 earlier references (about 4 MB at their last versions) and their older versions stay in
  history; no history rewrite has been made.
