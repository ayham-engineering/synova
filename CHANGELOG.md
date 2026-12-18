# Changelog

All notable changes to this project are recorded here, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The project has no numbered releases yet,
so entries are grouped by date under "Unreleased" until one is made.


## Unreleased

### 2026-12-10: a fresh clone runs all four apps with no extra step

- **Engine 2 no longer faults when a reference file is not installed.** Confirming the reference group used to return
  HTTP 500 with "reference file not found: 'Data/R64.csv'" on a fresh clone. Each of the three reference paths is now
  resolved separately: the environment variable (`ENGINE2_R64_PATH`, `ENGINE2_GAF_PATH`, `ENGINE2_CATALOG_PATH`) if it
  is set, else the file under `Data/` if it is there, else a bundled subset. An environment variable wins even when it
  names a file that is not there, so a wrong setting still fails loudly.
- The bundled subsets are `engine2/data/fallback/r64_annotation_subset.csv`, `sgd_gaf_subset.gaf` and
  `verified_catalogue_subset.csv`: byte-for-byte copies of the test fixtures of the same names, so that nothing at
  runtime imports from `tests/`. A test fails if the two copies differ. Their bytes, rows, SHA-256, source and licence
  are recorded in `docs/DATA.md`.
- Every Engine 2 page now carries, while a subset is in use, a notice saying that the full annotation is not
  installed, which files are missing, that only the genes of the bundled subset get names, GO terms and
  catalogue entries while every other gene is shown as unresolved, that the page's counts are the subsets' own, and
  how to install the full files (the team's Zenodo record and `docs/DATA.md`). It never calls a subset the full
  annotation. The example file now reaches the ranked-genes page on a fresh clone, and a user's own upload works
  too: a gene outside the subset is labelled unresolved, not dropped.
- **Lab data's primer and isolate-sequence tool degrades instead of doing nothing.** Without the Ensembl reference
  (installed by `make reference`) the page already said so; it now also reads and checks the primer list and the
  mismatch limit, reports a mistake in them, lists the primers it read, and names the three checks it could not do.
  There is no subset fallback for the genome: these tools compare sequences with the genome itself, so a partial
  genome would give wrong answers rather than fewer answers.
- Checked for any other file missing from a fresh clone and found none: Engine 1 (`engine1/data/*.json`), Strain
  comparison (`strains/data/trivellin_phenotypes.csv`, `strain_comparison/*.csv`) and Lab data's fermentation-run,
  growth-curve and RT-qPCR tools (`labdata/data/smooth_spline_knot_counts.csv`) read only committed files.
  `tests/test_fresh_clone_no_missing_file_faults.py` runs every page and every tool of all four apps with no `Data/`
  folder and no installed reference, and fails on any 5xx.
- README ("Installation", "Usage", "Data and large files") and `docs/DATA.md` describe the fallback and what the full
  files add.

## Unreleased: ui-redesign branch (2026-10-20)

- Visual layer redesigned on the team wiki's palette: parchment and navy by day, night navy and cream by night
  (from the system setting), with the wiki's high-contrast overrides. All colours in one `:root` block.
- The shell header sits on the project band; the Engine 1 notice on the claim band. Sections open on heavy ink
  frame rules and tables are framed like printed tables. Flagged, refused and not-verified items are ink on a
  highlighter fill with a triangle mark.
- Checkboxes and radios are 24 px; glossary buttons are at least 24 px tall; chips that are glossary buttons keep
  their own type.
- Visual tests: 6 pixel references in place of 34; every page is checked at 360 and 1280 px in both themes for
  overflow, clipped text, 24 px targets, visible focus (3:1) and AA text contrast. The retired Engine 1 page is
  checked the same way in place of its pixel references.
- Tests changed on purpose: the palette contrast test reads both themes and the high-contrast variants; the
  standalone-app tests expect the new light ground.
- No wording, honesty statement or test-relied id changed.

## [Unreleased]

### 2026-10-20: Whole-site wording audit (ticket 18)

- Glossary entries and on-page explanations for the landing page, Engine 2 and Strain comparison (code key, baker's yeast, batch kinetics model, RT-qPCR, primers, padj direction). Three visual references regenerated.

### 2026-10-20: the catalogue is called the literature catalogue

- Engine 2's Layer 4 catalogue is no longer called "verified". Docs, page text (result page heading, results-table column, the "absent from the literature catalogue" notes), docstrings, tests and the fixture build script say "literature catalogue" and state that 12 of its 18 rows are primary (Chen 2025, Wang 2022) and 6 are secondary (Tsegaye 2024 review), marked NEEDS PRIMARY VERIFICATION. The note "Not independently verified" on secondary entries is kept. No filename, checksum or test intent changed; no visual reference regenerated.

### 2026-10-20: README, fonts, Zenodo package and review leftovers (ticket 17)

Added
- `scripts/build_zenodo_package.py`: builds an upload-ready folder of Engine 2's out-of-git files that the team's Zenodo draft does not list (the SGD annotation file and the literature catalogue), outside the repository, with a manifest, checksums, a licence note per file and a plain-language README. Nothing is uploaded and no token is asked for.
- `docs/DATA.md`, "Obtaining Engine 2's data files": each file with its size, SHA-256, source and licence, the comparison with the team's draft, and clean-clone instructions with the placeholder [TODO: Zenodo DOI].
- A test that the README has no template text, that its font list matches the fonts shipped (Fraunces, Source Serif 4 and IBM Plex Sans, not Inter), and that the data docs match the checksums the build script pins.

Changed
- The README no longer carries the iGEM template text: description, installation, usage, contributing, authors and licence are written for this project. The font list was wrong in one place (it named Inter) and now matches the three shipped fonts in every place.
- `tests/engine2/build_fixtures.py` fetches `sgd.gaf` from a pinned Gene Ontology release (release 2026-05-19, whose file decompresses to exactly the one used, both checksums checked) when it is not in the reference folder; rebuilding the fixtures this way reproduced the committed ones byte for byte.

### 2026-10-20: Primer and sequence check (ticket 16)

Added
- Lab data: "Check primers and isolate sequences". A lab supplies any gene list, any primer list and, optionally, its isolate's sequences (genes, genes with flanking DNA, or an assembly). Each primer is checked against its own gene and against every coding sequence of the pinned Ensembl reference (off-target sites, with the number of mismatches the lab chooses and no built-in value), with mismatches within five bases of the 3′ end reported separately. An isolate is aligned to the reference, its variants and their protein consequence listed, and the primers checked against its alleles. Sequence results never change a prediction.
- The alignment, variant calling, protein consequence, primer checking and gene finding ported from synova-v7, the team's browser prototype (`labdata/sequence/`, iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0), with its prototype's regression tests, including one for each bug its changelog records as fixed before handover (early stop lost to a longer frame; truncation inside a whole-gene contig; lost stop codon read as benign; a partial read read as a shortened gene; the 3′-end arithmetic in both orientations). New: the off-target scan against the whole reference and the handling of paralogues in an assembly (a related gene seen through its relative is not reported as a second gene).
- `make reference` downloads the pinned Ensembl Genomes Fungi release 63 coding sequences (about 4 MB) into `Data/reference/` and stops unless the SHA-256 matches; without it the page says the reference is not installed and how to install it. `make reference-check` runs the network-marked test that checks the full file's checksum.
- A committed real subset (37 Ensembl records: this team's panel and reference genes and the HXT, PDC, ADH and ALD paralogues) and the team's own primer list as fixtures, with the scripts that build them.
- Finding: the HXT7 forward primer has a perfect site in HXT6 as well, as the team's own note on that pair warned.

### 2026-10-20: RT-qPCR from raw Ct (ticket 15)

Added
- Lab data: "Work out fold changes from RT-qPCR". A lab uploads raw Ct values per sample, gene and technical replicate (with no-RT and no-template controls and optional efficiencies and systematic names) from a documented template, names its reference genes and calibrator, and gets fold changes by 2^-ΔΔCt (Livak and Schmittgen 2001), the efficiency-corrected ratio (Pfaffl 2001) and the geometric-mean normalisation (Vandesompele et al. 2002), each from its paper's formula (`labdata/qpcr.py`). Genes are user-defined; this team's panel and the reference genes ALG9, TAF10 and UBC6 (Teste et al. 2009) are an optional preset (`labdata/presets.py`).
- Uncertainty only where a cited paper gives a method: the replicate Ct spread as a share of the mean (Pfaffl Table 1) and the reference genes' M and V (Vandesompele); no uncertainty for a fold change. Quality flags (replicate spread, high Ct, control gap) stay off until the lab sets a limit; a missing reference gene and a control that amplifies are always flagged in full sentences.
- Engine 2: a comparison page, `/engine2/lab-genes`, that shows the lab's fold changes beside Engine 2's reference data for the same genes (SGD description, literature catalogue), joined on the systematic name through R64, in separate columns (`engine2/lab_genes.py`).
- Tests: the Pfaffl ratio against 10 of the 12 ratios printed in his Table 3 (within 0.1%); we could not reproduce the other two (TyrA and PyrB at 4.0 ng of reference gene, 0.34% and 0.48% off; arithmetic in `docs/SOURCES.md`), kept as a strict expected failure. Livak and Schmittgen's worked example could not be read in full text and is not reconstructed.

### 2026-10-20: Growth curves, growth ratio and the lab row (ticket 14)

Added
- Lab data: "Work out a growth ratio from growth curves". A lab uploads a plate (its strain and a reference strain grown together, optionally blank wells) from a documented template that records medium, plate format, temperature, instrument, signal type, blank correction and the reference strain. µmax is computed by the Trivellin et al. method (`labdata/growth.py`, ADR-0010); wells that did not grow are counted and left out; with a blank, µmax is shown both without and with subtraction, both labelled, and the no-subtraction value is the one for Trivellin's table. The page records the protocol beside Trivellin et al.'s and says "Different protocol" when any field differs.
- A link to Engine 1, offered only when the reference strain is CEN.PK113-7D, that simulates the lab's strain with the tag "From your data" kept inside a predicted result (`/engine1/strain-lab`).
- A lab row in Strain comparison ("Your lab's measurement"), labelled measured by your lab, left out of the average rank and robustness, with "Different protocol, not directly comparable" when the protocol differs (`strain_comparison/lab_row.py`, ADR-0012). The ranked-table section of the page is byte-identical with and without it (tested for one phenotype and two conditions).
- The held-out check of the µmax method on LBCM1001's first-cultivation plate, pre-registered in commit 030d10c: it passed (see ENGINEERING_v2.md cycle 22, step 14). A growth-rate-method line was added to the template, and blank wells combined with a declared prior subtraction are refused. Its real curves and published values are committed as fixtures with their licence.

### 2026-10-19: Lab data app with fermentation-run comparison (ticket 13)

Added
- A fourth app, Lab data, mounted at `/lab-data/` and in the navigation (`labdata/app.py`, `labdata/runs.py`). A lab downloads a documented fermentation run template, uploads a run, and sees its measured yeast, sugar, ethanol and glycerol beside Engine 1's simulation of the same conditions, with the difference at each time point and the mean size of the difference. Measured numbers are labelled "Measured, your lab" and the simulation "Predicted"; nothing is fitted.
- Full-sentence validation errors for a file that does not follow the template, and a message when the app runs on its own and has no simulation.
- `engine1/bridge.py`: the one function the shell hands to Lab data, so Lab data imports no engine (ADR-0011).
- Tests reuse the real van Aalst et al. 2023 batch data committed for ticket 11.

### 2026-10-19: Strain-condition simulation (ticket 12)

Added
- A section at the end of the Engine 1 page, "Simulate a measured strain": pick one of the 24 Trivellin et al. 2023 strains and one of 17 conditions (20 g/L glucose, and two levels each of acetic, formic, lactic and levulinic acid, furfural, HMF, vanillin and sodium chloride) and see a predicted batch whose maximum growth rate is the model's times the strain's growth ratio (`engine1/strain_condition.py`). The 12 other conditions are in the picker, greyed out, each listed with its reason (ethanol counted twice, higher glucose already modelled as substrate inhibition, a sugar the model does not have).
- Bands from drawing the strain's replicates (and CEN.PK113-7D's reference replicates) with the authors' own no-growth flag; the page shows how many replicates did not grow as k of n, counts the draws that picked one, and shows a strain that did not grow as "No growth", a measured result, not an error.
- Glossary entry "Growth ratio". Strain comparison is unchanged and never reads the simulation (tests).

### 2026-10-19: Engine validation against an independent batch (ticket 11)

Added
- A section on the Engine 1 page, "Compared with a real fermentation", with the result of a pre-registered comparison with van Aalst et al. 2023 (anaerobic batch of a CEN.PK-lineage reference strain on 20 g/L glucose; the paper supplies no model parameter). The model **failed all four tests**: ethanol made by 13.25 h was 2.4 g/L against 7.6 g/L measured (-69%, the pass limit was ±10%), and the sugar was used up after 23.7 h against 13.1 h measured (+82%, limit ±20%); neither measured value is inside the model's 5th to 95th percentile band. Kept as a strict expected failure (`tests/engine1/test_engine_validation.py`); no value was changed.
- The real measured data as a fixture, `tests/engine1/fixtures/vanaalst2023_ime324_batch.csv`, with its builder and provenance (CC BY 4.0).

Changed
- Engine 1's status is now "failed validation" on its page, the landing card, the README and the glossary, where it said "unvalidated".

### 2026-10-19: Date-waste consistency check (ticket 10)

Added
- A section on the Engine 1 page, "Compared with a published date-waste study", showing the result of a qualitative consistency check against Ahmad et al. 2021 (not validation). The check was pre-registered in the engineering log (cycle 22) before it ran. Result: failed at both harvests. At 36 h the model ranks 30 °C with 50% seed culture first (the paper's best is 25%); at 72 h 22 conditions tie. Kept as a strict expected failure (`tests/engine1/test_date_waste_consistency.py`); no value was changed. A pass on temperature would not have been independent evidence, because the ranking mostly restates the CEN.PK113-7D optimum-temperature input; the page says so.
- The recorded result, `engine1/date_waste_consistency.json`, which a test keeps equal to a fresh run.

Changed
- The notes on Ahmad et al. 2021 now record its pH 4 method, the disagreement between its abstract's 15% v/v and its Table 2 maximum of 11.4 mL per 100 mL, the lowest temperature read from its Fig. 1 (25 °C), and that the review's stoichiometry claim is not supported as stated.

### 2026-10-19: Conditions optimizer, and looser solver tolerances for the uncertainty draws (ticket 09)

Added
- A section on the Engine 1 page, "Find better conditions". The visitor picks one goal (the most ethanol at the end of the run, the most ethanol per hour, or the shortest time until the sugar is used up), a range to search for temperature, sugar at the start and yeast at the start, a fixed run length and the most sugar they accept left over. The answer is a ranking of the five best combinations found, each compared with the best, with uncertainty bands worked out for the top one only. Ported from synova-v7, the team's browser prototype (`engine1/optimizer.py`).
- When the goal barely varies (under 0.5% between the best and worst feasible combinations) the page says the model cannot tell the conditions apart and names no best. For the ethanol at the end of the run it adds one sentence on why. A best on the edge of a range is flagged, and for yeast the flag says nothing in the model makes yeast cost anything. A run that leaves more sugar than the limit is infeasible and is never recommended.
- A limit on each request, stated on the page: at most 184 batch runs and 60 s.
- Glossary entries for Search range, Flat objective and Infeasible run, and a rewritten Conditions optimizer entry.

Changed
- The Monte Carlo draws use solver tolerances of 1e-6 (relative) and 1e-8 (absolute), the ones the prototype used for its uncertainty runs; the as-run prediction, the optimizer's search and the port-fidelity check keep 1e-8 and 1e-10. A default run with bands takes 2.7 s instead of 5.7 s. A test shows every band edge at the default run moves by less than 0.05 g/L (and a depletion-time edge by less than 0.05 h), limits fixed before the shift was measured.
- The most sugar the optimizer accepts left over starts at 1 g/L, the same amount at or below which the page counts the sugar as used up, so a search with the starting values never recommends a batch that leaves sugar unused. It can be raised, or left blank for no limit.
- The glossary entry "Cited measurement range" was replaced by "Search range", because it described the retired engine's refusal behaviour.
- The Engine 1 page reference images were regenerated for the new section (see ENGINEERING_v2.md).

### 2026-10-19: Seeded uncertainty bands and a paired comparison of two batches (ticket 08)

Added
- Every prediction on the Engine 1 page carries 5th to 95th percentile bands (Figure 1 and a table behind it), from seeded draws of the values whose source prints a spread: a normal draw for a published standard deviation (µmax, Pmax,x, Yxs, Yps, and Tmin, Topt and Tmax with the standard deviations of Table 1 of Lip et al. 2020) and a uniform draw for a published range (Ks). The seed, the number of draws run and the number left out are shown. The defaults are seed 2026 and 100 draws; both can be set (20 to 200 draws, a number outside that is refused, never adjusted). The same seed and inputs give identical bands (`engine1/uncertainty.py`).
- A section, "How far the prediction could move", that lists every value drawn and every value held fixed because it has no published spread (seven, including the four modelling choices; a yield or death rate the user types is held fixed too), and says in plain words that the bands therefore understate the real uncertainty.
- An optional second batch (four fields, each blank meaning batch A's value). Both batches are worked out on the same draws and the page reports B minus A, draw by draw: the middle, its 5th to 95th percentile range and the number of draws where B is higher, not two overlapping bands. A depletion time is compared only in draws where both batches reached it.
- Glossary entries for Draw, Uncertainty band, Random seed, Held-fixed value and Paired comparison.

Changed
- The note under the result no longer says the line shows no range of uncertainty. It says the bands leave out every value with no published spread.
- The Engine 1 form reference images were regenerated for the new fields. No code was ported from synova-v7 in this step.

### 2026-10-19: Four modelling choices, a source search for each, and how much they change a run (ticket 07)

Added
- A bounded search of PubMed and Consensus (eleven searches) and two attempts to read full texts, for a primary source for Ki,S, nx, np and kd. It found none that gives any of them for CEN.PK113-7D or for this model's use, so all four stay modelling choices. The log, including the four PubMed searches that returned nothing, is `docs/research/engine1-modelling-choices-source-search.md`.
- The Engine 1 page lists the four in a section of their own, each with a plain explanation of what it does, why it is a choice and what the search found, and a prediction now shows a table of how much each one changes the time until the sugar is used up, the ethanol at the end and the yeast at the end. Each is moved on its own to 80% and to 120% of the value the run used (`engine1/sensitivity.py`).
- An optional yeast death rate field with no default. Blank keeps the model's zero, which has no 20% to move, so its row reads "not computed". A rate the user enters is used, tagged "Your setting", and its row is moved by 20% around that rate. A rate below zero is refused and a rate that is not a number is refused, each beside its field.
- "Open rule failures" in `docs/IGEM_REQUIREMENTS.md`, listing the four values (F1 to F4), and a "Sensitivity" entry in the glossary.

Changed
- nx and np moved from "source not reached" to "abstract only": the abstract of Ghose and Tyagi (1979) was read and reports a straight-line pattern for one other yeast strain (NRRL-Y-132). For np it is a straight line for ethanol production, which is a different quantity from the upkeep term np multiplies, so neither is treated as sourced and both carry a warning. The page counts changed to 9 full text, 5 abstract only, 0 source not reached and 1 no source, and 14 of 15 rows carry a warning.
- np is now named "How sharply ethanol slows the sugar used for upkeep", because it acts on the upkeep term, and not "slows production".
- The Engine 1 reference images for the form, the new modelling-choices section, the values and the limits were regenerated (lossless WebP). The sensitivity table appears only after a prediction and has no reference image.

### 2026-10-19: CEN.PK113-7D cardinal temperatures (ticket 06), and three changes made first

Changed (ticket 06)
- The temperature model now uses the cardinal temperatures fitted for CEN.PK113-7D, the strain behind the growth and yield values, in Table 1 of Lip et al. (2020): Tmin 3.08, Topt 30.03 and Tmax 41.21 °C, with the standard deviations the table gives (0.92, 0.85 and 0.81 °C, each from three independent fits) kept for the Monte Carlo draws of a later step. They replace the midpoints of the 13-strain ranges (4.5, 32 and 40 °C). At 40 °C the model now predicts slow growth where it predicted none, and growth at 35 °C is slower than before. The switch was decided before the date-waste consistency check was pre-registered.
- Every description of that fit now says it came from aerobic microtiter plates on 7.5 g/L glucose, not chemostats: the page, the glossary, the sourcing docs, the retired engine's notes and the design prototype. The retired engine's note that no single fitted triple exists was wrong (Table 1 gives one per strain) and is corrected. The page also says that Tmin and Tmax lie outside the 12 to 40 °C the plates covered.
- The Rosso relation is tested at the simulate seam: 1 at the optimum, and the batch unchanged at the temperature the growth rate was measured at.
- The retired Engine 1's reference images changed because its notes were corrected; they and the Engine 1 sections are regenerated as lossless WebP.

Changed first (before ticket 06)
- Repository size: the Engine 1 table is compact (name, short citation, value, unit, tag and every warning stay visible; the rest of each record opens under the row). Visual references for Engine 1 are four defined sections stored as lossless WebP, about 1/14 the size of the whole-page PNGs they replace. History was not rewritten.
- Verification wording: "Not yet verified by the team" replaces "checked by the AI assistant" everywhere; reading levels are full text, abstract only, source not reached and no source.
- The retired-engine paragraph now states the measured figure, 40 to 55% of the sugar not accounted for, in place of "almost all of the sugar".

### 2026-10-19: Engine 1 shows where each value came from and what it was measured under (ticket 05)

Added
- Every parameter record holds its source and the place in it, the yeast strain, air, culture mode, medium, pH and temperature it was measured under, a reading level (full text read, abstract only, source not reached, no source), its published spread where there is one, and a plain-words mismatch note where the conditions differ from the batch the model simulates. A record with a missing field is refused when the page loads.
- The Engine 1 page shows all of this beside each of the 15 values. The five values from Pagliardini et al. (2010) carry an "Aerated fed-batch" warning beside the number, with a sentence above the table saying why air matters. The table stacks on one line per cell below 1230 px wide.
- `docs/research/engine1-batch-model-parameter-sourcing.md`, the sourcing record for the new parameter set; new entries in `docs/SOURCES.md`; CONTEXT.md entries for Fed-batch, Measurement conditions and Verification level.

Changed
- The glycerol yield 0.013 g/g is now described as the whole-run yield, not a growth-phase value, and carries no published spread, because the paper's table prints one that cannot share its unit.
- The cardinal temperatures are now described as measured in aerobic microtiter plates on 7.5 g/L glucose, not in chemostats (the earlier text was wrong).
- The strain name and ISO dates keep their hyphens on the Engine 1 page (`typeset_keeping_identifiers`); other pages keep the old rule.
- CONTEXT.md, Lumped total sugar: now says the model's sugar variable is glucose and that treating other sugar as glucose is an unchecked assumption.
- Engine 1 reference images regenerated (page content changed); no other reference changed.

Fixed
- Maintenance cost, half-speed sugar level and the temperature ranges no longer carry claims taken from the earlier review without re-reading them; two sentences that no source supports were removed.

### 2026-10-19: Trivellin µmax method written and checked against the published values (ticket 04)

Added
- `labdata/umax.py`: the maximum specific growth rate as Trivellin et al. computed it (smoothing spline, smoothing parameter 0.7, fitted on log signal, steepest slope, no growth when r² is below 0.985), written in Python from R's `smooth.spline` and growthrates' published documentation. No GPL source was read or copied (ADR-0010).
- Raw first-cultivation curves of CEN.PK113-7D and Ethanol Red from the pinned Trivellin et al. commit (MIT; licence beside them), the plate legend and the published µmax, with a build script and a provenance record that the real-fixtures test now covers.
- A seam-4 test with the tolerance fixed beforehand (0.5% on the six 20 g/L glucose wells, every no-growth call on 174 wells).

Result
- Attempt 1 failed the pre-registered check: ours was 6.6% (CEN.PK113-7D) and 1.5% (Ethanol Red) above the published µmax on the six reference wells. That is kept as a strict expected failure.
- Attempt 2, a bounded diagnosis against the documented return values of R's `smooth.spline` (knot positions, and the trace range in the smoothing ratio), passes the unchanged check: the six wells are within 0.025%, all 160 growing wells within 0.061%, and all 174 no-growth calls match. The two rules are disclosed in ADR-0010.

### 2026-10-19: Licence of the Schurch et al. count data kept with the fixtures

Added
- The upstream MIT licence text of the Schurch et al. count data, copyright line unchanged, is kept at `tests/engine2/fixtures/LICENSE-Schurch`. `docs/DATA.md` states both licence readings and cites Schurch et al. (2016), Gierliński et al. (2015) and ENA PRJEB5348.

### 2026-10-19: Engine 1 predicts one batch (ticket 03)

Added
- Engine 1 runs one predicted batch fermentation: temperature, starting sugar and yeast and run length in; yeast, sugar,
  ethanol and glycerol over time out, labelled predicted and unvalidated. Ported from synova-v7, the team's browser
  prototype (iGEM Team Al-Nahrain-IRAQ 2026, Apache-2.0), solved with scipy's Radau method.
- A port-fidelity test: all 289 points of the prototype's 72 h reference output within 1e-5 g/L, mass accounting within 1e-6
  relative. This is port fidelity, not validation.
- Guards that refuse with a reason and never clip: the mass balance, the Gay-Lussac yield limit, and inputs that cannot
  describe a batch. Sugar at or below 1 g/L counts as depleted, a definition taken from the prototype.
- Shared components for every page: the three result labels, the four provenance tags, and term definitions reachable by
  hover, tap and keyboard, drawn from `docs/CONTEXT.md`.

Changed
- The Engine 1 holding page is replaced by the real page, which keeps the account of why the earlier engine was retired.
  The landing page's Engine 1 card and the references for the landing and Engine 1 pages were regenerated.

### 2026-10-19: Test fixtures are real data

Changed
- Every Engine 2 test fixture is now real data, or real data with one named defect. The invented fixtures
  (placeholder genes, made-up counts, a GAF file and a catalogue that said they were not real) are replaced by
  200 genes of real read counts from Schurch et al. (2016), real DESeq2 results computed from them, and real rows
  of R64, the SGD gene association file and the team's literature catalogue. See
  `docs/adr/0009-test-fixtures-are-small-real-subsets.md` and cycle 23 of the engineering log.
- The two example files offered on the Engine 2 page are copies of the real files, and the page now says what they
  are (an example drawn from a published experiment, not the project's own, with the results computed here).
  The two Engine 2 reference images were regenerated.
- Engine 2 tests were ported to real rows with their names and assertion strength kept. The expected result of the
  raw-counts analysis now comes from an independent pydeseq2 run recorded at build time, and the knocked-out gene
  SNF2 must fall. Two Strain comparison tests build their hint rows from a real row with one changed field.
- The README's AI-use disclosure names every Claude model found in the commit trailers (four, with date ranges)
  and says that model versions changed during the project. The Strain fixtures' provenance now states a licence.
  A docstring in `engine2/annotation.py` that still called the test fixtures synthetic was corrected; no behaviour changed.
- `make reproduce` pointed at a test path that moved when the retired Engine 1 went to `legacy/`, so it stopped with an error.
  It now runs the retired engine's date-waste check from `tests/legacy`, and the prose paths in `docs/SOURCES.md` and
  `docs/ARCHITECTURE.md` that described that engine's files as current were updated.

Added
- `tests/engine2/build_fixtures.py`, which writes every Engine 2 fixture from inputs pinned by SHA-256, and
  `tests/engine2/fixtures/PROVENANCE.json`, which records each file's class, source, licence and checksum.
- `tests/test_fixtures_are_real.py`, which fails the suite if a fixture is unregistered, if a checksum no longer
  matches, or if a marker of the old invented data returns.
- `tests/engine2/test_defect_fixtures_catch_faults.py`, which breaks the engine on purpose in three ways and checks that
  each fault shows on its defect fixture.
- `docs/DATA.md`, section "Test fixtures and example files (real data)", and ADR-0009.

Removed
- The ten invented Engine 2 fixture files and the two invented example files.

Attribution
- Data: Schurch et al. (2016) and Gierliński et al. (2015), counts from bartongroup/profDGE48 (MIT); R64 from
  Ensembl; SGD; Gene Ontology Consortium (CC BY 4.0). Nothing has been ported from synova-v7.

### 2026-10-19: Engine 1 retired, holding page in its place

Changed
- Engine 1 no longer serves the Ghose-Tyagi conditions engine. Its page is a holding page that makes
  no prediction, says why the earlier version was retired, and shows the retired engine's measured
  mass-accounting shortfall with its source. The replacement, a batch kinetics model to be ported
  from synova-v7 (the team's browser prototype), is not built yet. See `docs/adr/0008-replace-engine-1-with-the-batch-kinetics-model.md`.
- The landing page's Engine 1 card no longer draws a sparkline of the retired engine's output and says
  that no prediction is shown yet.
- Glossary (`docs/CONTEXT.md`): "Mechanistic yield model" is now **Batch kinetics model**, "Date-waste
  validation target" is now **Date-waste consistency check** (and its definition now lists only the
  conditions the published study itself reports), and **Relative ranking** and **Engine 1** are
  reworded. Added **Engine validation**, **Strain-condition simulation**, **Lab measurement** and
  **Modelling choice**.

Added
- `legacy/engine1/`: the retired engine's code, moved with its history, with its tests in
  `tests/legacy/`. No product code imports it (a test enforces this) and nothing in the shell mounts it.
- A characterisation test that re-derives the retired engine's mass accounting (45 to 60% of the
  consumed sugar's mass at 20 to 35 °C with 120 g/L sugar, 0.5 g/L yeast and 72 hours) and fails if
  the recorded finding stops matching it.
- `docs/adr/0008-replace-engine-1-with-the-batch-kinetics-model.md`, and cycle 22 of the engineering log.
- This changelog.

Removed
- The retired engine's pages from the website. Their visual and motion tests were kept: they run
  against a test-only stand-in mount, and their reference images were renamed with a `legacy-` prefix.

### Attribution
- Nothing has been ported from synova-v7 yet. Later entries list what each step ports.

## 2026-09-11 to 2026-10-09: before the Engine 1 rebuild (summary of earlier work)

This entry summarises the project's own work before the rebuild. Earlier history in the repository is
iGEM's yearly template releases. Details of each step are in `docs/ENGINEERING_v2.md`.

Added
- **Engine 2**, the measured-evidence gene-candidate tool: an input stage with explicit group
  confirmation and contrast selection, raw-count analysis with pydeseq2, and layers 0 to 4 (ranked
  significant genes, gene names and loci, Gene Ontology flags with their caveats, and a verified
  literature catalogue).
- **Engine 1**, the Ghose-Tyagi conditions engine with a grid sweep, run notes and a date-waste
  validation test. The test failed, the failure was recorded as a finding (cycles 19 and 20), and the
  engine was retired on 2026-10-19.
- **Strain comparison** of the 24 strains in Trivellin et al. (2023) across 29 conditions: average rank,
  robustness R, process profiles with sourced relevance hints, CSV export and shareable links, with a
  committed derived data table that `make reproduce` rebuilds from a pinned upstream commit.
- **The shell**: a landing page, shared navigation, evidence labels that keep measured and predicted
  evidence apart, and the design system with its motion rules.
- iGEM software requirements work: a Makefile, split pinned lockfiles for running and for development,
  the licence notice, mypy over the whole repository, and a requirements checklist.

Changed
- The user interface was redesigned from an approved prototype, with visual regression tests at two
  widths.
