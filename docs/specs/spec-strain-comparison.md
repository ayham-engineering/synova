## Problem Statement

SYNOVA's two engines tell a team which genes are worth investigating (Engine 2) and which fermentation conditions rank better than which (Engine 1). Neither says anything about which *S. cerevisiae* strain is a sensible starting point to engineer. A team choosing a chassis strain currently has nothing in the tool to go on.

A published, peer-reviewed dataset measures exactly the kind of evidence that choice needs: Trivellin et al. (2023) grew 24 strains under 29 stress conditions and measured growth and yield phenotypes in each. The dataset does not measure SYNOVA's own process, though. It was designed around lignocellulosic-hydrolysate stressors, at 30 °C, in aerobic microplates, on glucose up to 65 g/L. The tempting product is a "best strain for date-palm waste" verdict, which the data cannot support. The useful product lets a team compare strains on the conditions they choose, with the raw numbers visible and every limit of the dataset stated next to them.

## Solution

**Strain comparison**: a third application mounted in the shell, as a peer of Engine 1 and Engine 2 (ADR-0006). It reads a bundled, derived copy of the Trivellin dataset (ADR-0007).

The user chooses one phenotype and any subset of the 29 conditions. The tool returns every strain with:
- its per-condition values;
- a named, visible aggregate: the average rank across the selected conditions;
- the paper's robustness score R, recomputed over the selected conditions.

It is decision support, not a recommendation. No composite score hides its inputs, and no strain is declared "best".

A **process profile** sets which conditions carry relevance hints and which gap statement is shown. Hints are flags, not filters: every condition stays selectable under every profile. Every profile shows its validation status. The dataset's own limits are shown under every profile, because they are facts about the data, not about any process.

### Design principle

The tool does not merely mirror the current wet-lab process. It supports the range of processes the data can speak to, and uses the dataset as fully as the data allows:
- Where the wet lab has verified something, the tool says so.
- Where it hasn't, the tool still offers it, labelled as unvalidated.
- "Use the data as fully as possible" never extends to claims the data cannot support. That still means no gene→yield prediction, no composite of measured and predicted evidence, and no coupling to Engine 1 (ADR-0004).

## Process facts and their sources

| Fact | Source | Date |
|---|---|---|
| The current wet-lab medium is table sugar (sucrose): 240 g in 800 mL, ~300 g/L. It is autoclaved, and fermentation is sterile. | Wet-lab communication, Tasneem | 2026-10-06 |
| Superseding the volume above: the wet-lab recipe YPS30 is 300 g sucrose, 20 g tryptone and 10 g yeast extract made up to 1000 mL total (800 mL water added), with a 10% inoculum of *S. cerevisiae* in normal saline, so 300 g/L sucrose. | Wet-lab communication, Tasneem | 2026-10-08 |
| The 1000 mL total includes the 10% (100 mL) inoculum, so 300 g/L sucrose at the start of fermentation. | Wet-lab communication, Teeba Waddah (via Ayham) | 2026-10-08 |
| The current wet-lab process uses no dates. Date-waste fermentation is a planned extension and has not been tested. | Wet-lab communication, Tasneem | 2026-10-06 |
| The planned date-waste extension uses date flesh only (no pits or fibres, which need costly enzymatic treatment). It will be sterile, with the medium autoclaved. | Wet-lab communication | 2026-10-06 |

**SYNOVA's date-waste framing is a target application, not a tested condition.** The existing codebase and docs contain places that imply otherwise. They are inventoried under Further Notes and will be fixed in a separate ticket.

**Resolved (2026-10-08): 300 g/L.** The YPS30 recipe is 1000 mL total including the 10% (100 mL) inoculum (Teeba Waddah, 2026-10-08), so the sucrose is 300 g/L at the start of fermentation and the ~250 g/L alternative is withdrawn. See docs/DATA.md.

## User Stories

1. As a team member choosing a chassis strain, I want to compare the 24 Trivellin strains on conditions I select, so that my choice rests on published measurements rather than reputation.
2. As a team member, I want to choose exactly one phenotype (µmax, lag, biomass yield, ethanol yield or cell dry weight), with none pre-selected, so that the comparison answers the question I am actually asking.
3. As a team member, I want each phenotype's "better" direction shown in its column header (lag ↓ better, all others ↑ better), so that I never misread a short lag as a poor result.
4. As a team member, I want to select any of the 29 conditions individually, including both doses of each chemical, so that the dose-response signal the dataset was built around is not collapsed away.
5. As a team member, I want the conditions grouped by chemical, so that 29 checkboxes stay readable.
6. As a team member, I want one column per selected condition showing mean ± SD over the 3 replicates, so that I can see the raw evidence behind every rank.
7. As a team member, I want strains ordered by a visible "average rank (k of N)" across my selected conditions, so that the aggregation is named and checkable rather than hidden.
8. As a team member, I want a strain that did not grow in a condition ranked last in that condition, so that the strains that failed hardest are not quietly rewarded.
9. As a team member, I want genuinely missing values shown as "no data" and left out of the rank, so that missing data is never mistaken for a result.
10. As a team member, I want a "Robustness R (over your N selected conditions)" column, labelled "closer to zero = more robust", so that I can tell the top performer from the most consistent one.
11. As a team member, I want R disabled with the note "Select 2 or more conditions to see robustness scores" when fewer than two conditions are selected, so that I am not shown a number that cannot be computed.
12. As a team member, I want R shown as "undefined (no growth in: …)" where the paper's formula is undefined, so that no convention is invented on my behalf.
13. As a team member, I want each strain's category (lab, industrial or culture-collection) shown in the results, so that genetic-tractability differences are visible at the point of decision.
14. As a team member, I want to pick a process profile (sucrose medium, date flesh, pretreated lignocellulosic waste, or none), so that relevance hints match the process I am planning.
15. As a team member, I want each profile's validation status shown on screen, so that no profile looks more verified than it is.
16. As a team member, I want hints to flag conditions rather than hide them, so that the profile never decides what I am allowed to look at.
17. As a team member, I want an always-visible disclosure panel stating the dataset's limits and the selected profile's gap statement, so that the caveats cannot be dismissed or scrolled past.
18. As a team member, I want to export the table as CSV with the citation, pinned commit, phenotype, conditions, profile and status, the R definition, and all gap statements as header rows, so that the caveats travel with the numbers into my own analysis.
19. As a team member, I want a shareable URL that encodes the phenotype, conditions, profile and process inputs, so that a teammate can reproduce my exact view.
20. As a reviewer, I want every result labelled "measured — Trivellin et al. 2023", with the citation and DOI linked, so that I can check any number against the source.
21. As a reviewer, I want a test proving that R over all 29 conditions reproduces the paper's values, so that I know our computation is the paper's computation.

## Implementation Decisions

### Data
- **Source:** Trivellin, Rugbjerg and Olsson, "Performance and robustness analysis reveals phenotypic trade-offs in yeast", *Life Science Alliance* 7(1) e202302215, 2023. DOI 10.26508/lsa.202302215, PMID 37903627. Repo: github.com/cectri/Robustness_Trade-offs, MIT licence.
- **Pinned upstream commit:** `923a2e872c216c058886bb0678197bf68632dd64` (HEAD on 2026-10-06).
- **Committed data table:** one row per strain × condition × replicate (24 × 29 × 3 = 2,088 upstream wells, minus the 29 the paper's preprocessing drops = 2,059 rows).
  - Columns: CDW, Yx, Yp, µmax, lag; strain category; condition metadata (chemical, dose, g/L, carbon background).
  - µmax2 is excluded: the paper doesn't report it as a phenotype.
  - The table contains only what the pinned commit plus the paper's preprocessing produce.
  - A build script in the repo regenerates it. The upstream LICENSE is committed beside it. README.md credits the dataset in its attributions.
  - This is a documented exception to the no-data-in-git rule (ADR-0007, docs/DATA.md).
- **Preprocessing:** follows `scripts/Preprocessing.Rmd` at the pinned commit:
  - lag = 0 becomes NA;
  - rows with Yx > 0.61, Yp > 0.61 or CDW > 39.65 g/L are dropped.
- **The filters remove whole wells, as in the paper.** `Preprocessing.Rmd` applies the Yx, Yp and CDW filters to the *wide* table, with one row per well. A failing well therefore loses all five phenotypes, not only the one that failed. We follow this exactly, so the R reproduction test compares like with like.
  - It drops **29 wells = 145 values**, matching the paper's "145 of 10,440". Of those 145 cells, 138 held a value; 7 were already NA.
  - Every dropped well is listed, with its reason and the phenotypes lost, in docs/DATA.md ("Wells removed by the paper's preprocessing"). This was checked on 2026-10-06 by replicating the filters in base R on the pinned commit's `processed_data/`.
  - The build test asserts exactly this list. Any drift is a finding.
- **No-growth flag:** an explicit `no_growth` field (µmax = 0), computed from the raw values before preprocessing, because preprocessing turns lag = 0 into NA. All **225** no-growth wells survive the yield and dry-weight filters, so none is lost.
  - The 7 wells dropped for missing Yp (HMF_6 and Van_2) are **not** no-growth wells: each has µmax > 0 and a tiny but non-zero cell dry weight, with Yx = 0. They are treated as the paper treats them, i.e. dropped. In the table they appear as missing replicates, not as no-growth results.
- **Lost replicates:** because whole wells are dropped, some strain × condition cells have fewer than 3 replicates. ETRED in Gal_2 loses all 3, so that cell is "no data". Seven other strain × condition cells lose 2 of 3. Every cell therefore shows its replicate count ("mean ± SD, n = k"). With n = 1 no SD is shown, and the cell is marked ochre with "n = 1: single replicate, no spread estimate". With n = 2 the SD is shown, but its tooltip says that an SD from two replicates is a very weak estimate of spread.
- **No-growth wells in a mean:** the mean follows the paper's preprocessed table. A no-growth well's 0 is included for CDW, Yx, Yp and µmax. Its lag is NA (the paper turns lag = 0 into NA), so a lag mean is "lag among the wells that grew", and every lag cell's tooltip says so. n is always the number of values in the mean. A partly no-growth cell keeps a "k replicate(s) no growth" flag beside its value. With one condition selected, the page reads "ranked last (no growth)" for a strain that did not grow (a real, tied result, per Q11′) and "not ranked (no data)" for a strain with no data.
- **Yp under the ethanol conditions is "no data":** in EtOH_45 and EtOH_90 the table stores Yp as 0.0. That is not a measurement: ethanol yield cannot be separated from the ethanol added to the medium. Strain comparison shows those cells as "no data" and leaves them out of the rank. The paper's own R code includes these zeros, so R has two modes (#37): `paper` (zeros in; reproduction test only) and `tool` (zeros out; page, JSON and CSV). See docs/DATA.md.
- **Hint mapping file:** kept separate from the data table, because hints are our interpretation and not upstream data. It is keyed by profile × condition, and each entry holds a hint, a rationale, a source and a status.

### Process profiles
| Profile | Validation status | Hints |
|---|---|---|
| Sucrose medium | Wet-lab process (Tasneem, 2026-10-06) | Glucose controls: "related sugar". Sucrose is hydrolysed to glucose and fructose; Trivellin tested 20–65 g/L glucose. Furans: "possibly relevant", since autoclaving sucrose can hydrolyse it and form some HMF, not measured by us. Weak acids, pentoses, galactose, mannose: "context only". |
| Date flesh (planned extension) | Planned, untested | Glucose controls: "related sugar". Furans: "possibly relevant", since autoclaving a fructose-rich medium can form HMF, not measured by us. Weak acids, pentoses, galactose, mannose: "context only". |
| Pretreated lignocellulosic waste (pits/fibres) | Literature-based, untested by us | Furans, weak acids, pentoses: "relevant". Each hint cites the per-row reference Trivellin et al. 2023, Life Sci Alliance 7(1):e202302215, give in Table S1 (e.g. Palmqvist et al. 1998). A hint is `sourced` only if we read a cited paper's own text or tables and quote the passage; otherwise it is "unsourced" and shows Trivellin's reference as "not verified by us". None is invented. |
| No profile | — | The plain dataset, with no hints. |

- Hints are flags, never filters: all 29 conditions stay selectable under every profile, the same rule as GO matching.
### Sugar input and computed gap statements
- **Inputs:** a sugar-type selector (sucrose, glucose, fructose) and a concentration in g/L. Neither is fixed to the wet-lab value. Both are optional, but they must be given together: a sugar without a concentration, or a concentration without a sugar, is rejected.
- **No pre-filled inputs:** a profile pre-fills no sugar type, sugar concentration or process temperature. They stay pure user inputs (#38). The sucrose profile's note gives the wet-lab medium and its open final volume, so the user can enter the concentration that applies.
- **Calculations:** the gap statements are computed from the inputs. Each is chemistry, not data, with the constants given in docs/DATA.md:
  1. **Hexose-equivalent concentration and ratio:** for sucrose, multiply by 1.053 (hydrolysis adds one water per sucrose, 360.32 / 342.30). The ratio is this hexose-equivalent concentration ÷ 65 g/L, the dataset's highest sugar. The basis is named on screen, e.g. "315.8 g/L hexose-equivalent (300 g/L sucrose × 1.053)", so nobody mistakes 4.9× for an error against their own raw-g/L calculation.
  2. **Theoretical maximum ethanol:** 0.511 g ethanol per g hexose × the hexose-equivalent concentration. It is compared with the dataset's highest ethanol condition, 90 g/L.
  3. **Ideal-solution osmolarity:** the sugar's molarity. For sucrose, both the unhydrolysed and the fully hydrolysed values (×2) are shown. It is compared with 80 g/L NaCl (2.74 osmol/L), with the note that NaCl is an ionic, mechanistically different stress. For sucrose, the fully hydrolysed value decides whether the osmotic clause reports a gap, because that is the higher osmolarity the cells can face.
- **The inputs change the disclosure only, never the rankings.** Rankings always come from the measured Trivellin conditions. The screen says: "Your concentration sets the gap statements; the strain data are fixed at the conditions Trivellin tested."
- **Template.** The three clauses (sugar, osmolarity, ethanol) are rendered as separate statements, with no lead sentence: a sentence claiming which stresses "dominate strain performance" would be a prediction the data cannot support. Example values are sucrose at 300 g/L:
  > This dataset tests sugar only up to 65 g/L ({ratio}× below your hexose-equivalent {hex} g/L), osmotic stress only as NaCl (an ionic, mechanistically different stress; 2.74 osmol/L vs your {osm} osmol/L), and ethanol only up to 90 g/L, below the {etoh} g/L theoretical maximum from full conversion of your sugar.
- **Where the template doesn't fit:** if a computed value does not exceed the dataset's limit (for example a low concentration), that clause says so instead of claiming a gap.
- Each profile also carries its own profile-specific notes, each with a source, held in `strain_comparison/profile_notes.csv` next to the hint mapping file. The lignocellulosic notes are written (#41); the sucrose and date-flesh notes are written (#40).
- **Static dataset limits, shown under every profile:**
  - all measurements at 30 °C only;
  - aerobic, shaken 96-well microplates on Delft medium (pH 5, 48 h);
  - glucose at 20–65 g/L;
  - fructose and sucrose not tested.

### Ranking
- **Per-condition rank:** strains are ranked on the mean of their 3 replicates, in the phenotype's fixed direction.
- **No growth:** ranks last in that condition, tied with other no-growth strains.
- **No data:** shown as "no data" and left out of the rank.
- **Average rank:** the mean of a strain's per-condition ranks over the k conditions where it has a result (no growth counts as a result). It is displayed as **"avg rank (k of N)"**.
- **Strains with k < N are flagged, not demoted.** They are sorted by average rank like every other strain, and carry an ochre "k of N" status label (Status semantics).
  - Demoting them would treat missing data as failure, which Q11′ ruled out.
  - The flag stops an average over fewer conditions from passing as comparable.
  - The common cases are structural and apply to every strain equally (Yp is not reported under the ethanol conditions). So demotion would usually move every strain at once, while still punishing the rare strain-specific gap.
- **One condition selected:** strains are sorted by that condition's mean.

### Robustness R
- **Formula:** follows `scripts/robusntess.Rmd` at the pinned commit. For each strain, phenotype and replicate:
  1. x̄ and σ are taken over the selected conditions, with `na.rm`.
  2. The Fano factor is −σ²/x̄.
  3. It is divided by m, the mean of x̄ over all strains for that phenotype.
  4. R is the mean over the 3 replicates, with `na.rm`.
- **Yp under ethanol:** the paper's code includes the table's Yp = 0.0 for EtOH_45 and EtOH_90. The tool leaves them out, so R agrees with the "no data" cells, and says so in the R cell. Tool mode computes m after dropping those values, so m differs from paper mode for Yp with ethanol selected. The reproduction test runs the paper mode. See docs/DATA.md.
- **Sign:** R is negative. Closer to zero means more robust. This is shown as published.
- **x̄ = 0:** this happens only when a strain grew in none of the selected conditions in that replicate. The paper's code then computes 0/0 = NaN, and `mean(…, na.rm=TRUE)` across replicates silently drops it. Over the full 29 conditions it never occurs. We follow the paper:
  - If all 3 replicates are undefined, R shows "undefined (no growth in: …)".
  - If some replicates are undefined, R is the mean of the remaining ones, as in the paper, and the cell states "(k of 3 replicates)".
  - Two further undefined cases are ours, not the paper's, and keep the same "undefined (…)" form: "undefined (no data in the selected conditions)" when the strain has no values at all (for example Yp over only the two ethanol conditions), and "undefined (fewer than 2 values per replicate)" when values exist but no replicate has a standard deviation.
- **Dependence on the selection:** R depends on the conditions selected and, through m, on the strains included. The column is labelled "Robustness R (over your N selected conditions)" and notes that the paper's values correspond to the full set of 29.
- R is never used for ranking.

### Interface
- A peer application in the shell (ADR-0006), named **Strain comparison**.
- **Evidence label:** "measured — Trivellin et al. 2023". There is no third label.
- **Required inputs:** a phenotype selector (none pre-selected) and the condition checklist (29 individual checkboxes grouped by chemical, each with its profile hint).
- **Profile selector:** each profile shows its validation status.
- **Results table, one row per strain:** name, category, per-condition mean ± SD, avg rank (k of N), R, and the citation link. There is no summary across conditions; R covers that.
- **Disclosure panel:** always visible and not dismissable. It shows the static dataset limits plus the selected profile's status and gap statement.
- **CSV export:** header rows for the citation and DOI, the pinned commit, the phenotype, the selected conditions with labels, the profile, its status and notes with their sources, the sugar type and concentration and the process temperature when given, the computed gap values and every gap statement, the R definition and sign convention (closer to zero = more robust, never used for ranking), the R mode and the Yp-ethanol note when it applies, the static limits, and each selected condition's hint with its status and source. Then the table rows: per cell mean, SD and n, status and flags as text; average rank "(k of N)"; R with "(k of 3 replicates)" or its undefined reason. No number appears without its caveat column. The CSV is generated per request, never written to disk or committed, and its values equal the JSON's exactly. Details are in docs/DATA.md.
- **Shareable URL:** the phenotype, conditions, profile, sugar type and concentration, and the process temperature go in query parameters. There is no server state. An unknown value, an unknown or repeated parameter, or a repeated condition is rejected with an explicit error, never dropped.
- **No coupling to Engine 1:** the strain choice is never fed into yeast-GEM or the conditions optimizer (ADR-0004).

## Testing Decisions

- **Build tests:**
  - all 225 no-growth wells are identifiable in the built table;
  - preprocessing drops exactly the 29 wells listed in docs/DATA.md (145 values);
  - ETRED × Gal_2 is "no data", and the seven 1-of-3 cells report n = 1.
- **Chemistry unit tests, against hand-worked values:**
  - glucose 200 g/L: ratio 3.08×, ethanol maximum 102.2 g/L, 1.110 osmol/L;
  - sucrose 300 g/L: hexose-equivalent 315.8 g/L, ratio 4.86×, ethanol maximum 161.4 g/L, 0.876 osmol/L unhydrolysed and 1.753 hydrolysed;
  - NaCl reference 80 g/L: 2.738 osmol/L;
  - fructose 65 g/L: ratio 1.00×, so the "exceeds" clause is replaced by its no-gap wording.
- **Input isolation test:** changing the sugar type or concentration changes no rank, mean or R value.
- **Reproduction test:** R over all 29 conditions reproduces the paper's per-strain, per-phenotype values. A mismatch is a finding to report, not something to tune away.
- **Ranking tests:**
  - direction per phenotype (lag ascending);
  - no growth ranks last;
  - "no data" is left out, and k is reported correctly;
  - the k < N flag appears.
- **R edge cases:** R is disabled with fewer than 2 conditions; "undefined" appears when all replicates have x̄ = 0; the partial-replicate count is shown.
- **Profiles:** all 29 conditions are selectable under every profile. Every profile renders its status. An unsourced hint renders as "unsourced"; if it holds a Trivellin Table S1 reference it also shows that reference as "not verified by us". A hint verified against the cited paper renders without the label.
- **Export and URL:** the CSV header rows are present and complete. The CSV values equal the JSON exactly. A URL round-trip reproduces the phenotype, conditions, profile, sugar type and concentration, and temperature. An unknown phenotype, condition, profile or sugar type in the URL, and an unknown or repeated parameter, is rejected explicitly, never silently dropped.

## Out of Scope

- Any gene→yield or strain→yield prediction.
- Any composite of the phenotypes, or of measured and predicted evidence.
- Feeding a strain choice into Engine 1.
- Fixing the date-waste framing elsewhere in the codebase. That is a separate ticket (see Further Notes).
- Strain metadata beyond what the published dataset contains.
- User-uploaded strain data.

## Further Notes

### Calculations behind the sucrose gap statement
See docs/DATA.md, "Strain comparison data: derived calculations".

### Inventory: places that imply date waste is tested or current
To be fixed in a separate ticket after /to-issues. The framing for that ticket: "sucrose model system; date waste is the target application". The Ahmad 2021 validation stays, reframed as a target-application check.
- engine2/layers.py:68-72 (user-facing), docs/ARCHITECTURE.md:98-113, docs/specs/spec-layers-0-4.md:41: the GO-term list is "curated for date-waste… since date-waste fermentation needs no pretreatment".
- docs/ARCHITECTURE.md:215: "Date-waste fermentation is high-sugar…", written as if it were the modelled process.
- docs/ARCHITECTURE.md:259, docs/specs/spec-engine1-conditions-optimizer.md:3, :11 and :114: the knobs "a date-waste process can realistically set", and the problem statement framed around date-waste fermentation.
- docs/SOURCES.md:230, docs/ENGINEERING_v2.md:266: "this project's… substrate (date waste)".
- docs/PROJECT_EXPLAINED.md:65 and :112. Line 112 also says a date-waste fermentation subjects yeast to "heat"; the team's process temperature is not recorded, so heat is named neither as present nor absent.
- docs/CONTEXT.md:26, docs/ARCHITECTURE.md:247, docs/specs/spec-engine1-conditions-optimizer.md:72, engine1/notes.py:42 (user-facing): "date sugars" given as the reason for lumped total sugar.
- docs/CONTEXT.md:28-29, docs/ARCHITECTURE.md:302, engine1/parameters.py:320, tests/engine1/test_date_waste_validation.py, docs/ENGINEERING_v2.md:324-354, docs/PROJECT_EXPLAINED.md:254: Ahmad 2021 called "the right substrate". It is the right substrate only for the target application.
- docs/adr/0004-optimizer-searches-conditions-only.md:14: a minor mention.
- docs/DATA.md: stale beyond this issue. It is a copy of an old CLAUDE.md, still says "Not a git repository" and "There is no application code", and describes the project as centred on MED15.
