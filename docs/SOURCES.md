# Source registry

A single running record of every external source (paper, dataset, tool,
model) used anywhere in the project, across Engine 1 and Engine 2. This
is the one place to check "where did this number come from" - it is kept
current as sources are added, not reconstructed at the end.

For each entry: the full citation, a DOI or permanent link, exactly what
was used from it, whether that use was independently verified against
the primary source's own table/figure or only taken secondhand from
another paper's citation of it, and any caveat or limitation discovered.

---

## Engine 2 sources

### Chen et al. 2025

**Citation:** Chen et al. (2025). *Biotechnology for Biofuels and
Bioproducts*, 18:50. DOI: [10.1186/s13068-025-02653-2](https://doi.org/10.1186/s13068-025-02653-2)

**Used for:** Primary-source entries in the literature gene catalogue
(`Data/literature_gene_catalog (2).csv`) for CRZ1, DAL80, GIS1, TOS8,
YAP1, MIG1, OPI1, UGA3 - Layer 4's literature-catalogue cross-reference.

**Verification:** Unverified. This repo does not record which table or
figure of the paper each of these eight entries was read from, and a
listing in `README.md` is not a check. Treat the entries as unverified
until each is traced to the paper's own Results table or figure.

**Caveat:** None recorded.

---

### Wang et al. 2022

**Citation:** Wang et al. (2022). *Biotechnology for Biofuels and
Bioproducts*, 15:11. DOI: [10.1186/s13068-022-02109-x](https://doi.org/10.1186/s13068-022-02109-x)

**Used for:** Primary-source entries in the literature gene catalogue for
ENA5, ASP3, YOL162W, YOR012W - Layer 4.

**Verification:** Primary.

**Caveat:** None recorded.

---

### ENA5 condition mislabeling (correction to a Wang 2022 catalogue entry)

**Not a source itself** - a correction made while building the
catalogue entry that cites Wang et al. 2022 (*Biotechnol Biofuels
Bioprod*, 15:11, DOI: [10.1186/s13068-022-02109-x](https://doi.org/10.1186/s13068-022-02109-x)),
recorded here because it changed how that source's numbers are cited.

**What happened:** The paper's abstract summarizes ENA5's effect
loosely as "101.67% and 27.31% higher than E-158 on YPD media and
industrial feedstocks." Read against the paper's own Results section,
this is imprecise on two counts: 101.67% is specifically the 1.5 M NaCl
condition, and 27.31% is versus **KF-7**, not versus E-158, on
molasses. The catalogue entry (`Data/literature_gene_catalog (2).csv`,
ENA5 row) was corrected to cite the Results section's precise
per-condition, per-comparison-strain numbers instead of the abstract's
loose summary, and the row's `quantified_effect` field now states the
discrepancy explicitly so a reviewer can see the correction was made
deliberately, not silently.

**Verification:** Primary - corrected directly against the paper's own
Results section (not the abstract), matching this project's standing
rule (`docs/specs/spec-engine1-conditions-optimizer.md`,
`CLAUDE.md`-adjacent sourcing discipline) that abstract-derived numbers
are never sufficient on their own.

**Caveat / lesson:** Never cite a paper's abstract for a specific
number - abstracts summarize and can misattribute a condition or
comparison strain, exactly as happened here. Always trace a number to
the actual table or figure in the Results section before entering it
anywhere in this project. This is the same lesson cycle 16 re-learned
for the Ahmad-2021-via-Azhar-2017 chain: a citation being real is not
the same as a specific value being that source's own, independently
obtained result.

---

### Tsegaye et al. 2024

**Citation:** Tsegaye et al. (2024). *Frontiers in Bioengineering and
Biotechnology*, 12:1466644. DOI: [10.3389/fbioe.2024.1466644](https://doi.org/10.3389/fbioe.2024.1466644)

**Used for:** A review, cited as the secondary source for six catalogue
entries - TRP1, MSN2, ARI1, PRO1, INO1, GPD2 - each of which the
catalogue marks as needing primary verification (see below).

**Verification:** Secondary - Tsegaye 2024 is itself a review reporting
other papers' results, not first-hand data for these six genes.

**Caveat:** Every gene sourced through this review is flagged in
`Data/literature_gene_catalog (2).csv`'s `source_type` column as
"NEEDS PRIMARY VERIFICATION" - the underlying papers below have not yet
been independently checked.

---

### Secondary citations inside the Tsegaye 2024 review (unverified)

These four papers are reported *by* Tsegaye 2024, not read directly by
this project. Each is marked `NEEDS PRIMARY VERIFICATION` in the
catalogue and must not be treated as independently confirmed until
someone reads the actual paper:

| Gene(s) | Reported via Tsegaye 2024 as | Verification |
|---|---|---|
| TRP1, MSN2 | Varize et al. 2022 - overexpression increased ethanol tolerance | Secondary, unverified |
| ARI1 | Divate et al. 2022 | Secondary, unverified |
| PRO1, INO1 | Wang et al. 2015 | Secondary, unverified |
| GPD2 | Tao et al. 2012 | Secondary, unverified |

**Caveat:** This is exactly the citation-chain shape that later produced
the Azhar-2017-via-Ahmad-2021 issue below - a review's citation is not
the same as a primary-source table, and this project's standing rule is
to never treat one as the other without an independent read.

---

### R64 genome annotation

**Citation/source:** *S. cerevisiae* reference genome annotation
(`Data/R64.csv`), sourced from SGD via Ensembl Fungi's R64 release.

**Used for:** Layer 1's accession-to-name translation and downstream gene
ID/name/description lookups throughout Engine 2.

**Verification:** Primary - a direct reference-data download, not a
paper's reported claim.

**Caveat:** The mitochondrial gene ID `NC_001224` is shared across
multiple genes in this file (`docs/DATA.md`); merging on ID alone can
duplicate rows. Engine 2's loader (`engine2/annotation.py`) is written to
account for this.

---

### SGD Gene Ontology annotation file (`sgd.gaf`)

**Citation/source:** Saccharomyces Genome Database / Gene Ontology
Consortium. Downloaded from https://www.yeastgenome.org/ on **2026-05-21**.

**Used for:** Layer 3's GO-term flag matching (ethanol metabolism, heat
response, hexose transport/metabolism, osmotic stress).

**Verification:** Primary - a direct annotation-file download.

**Caveat:** ~139k lines; cached rather than re-parsed per run. Ambiguous
synonym rows are skipped and negating qualifiers are excluded during
loading (`engine2/annotation.py`) - a gene's absence from a GO-term match
means "not annotated with this term in this file," not "confirmed absent
from the process."

---

## Strain comparison sources

### Trivellin et al. 2023 — Robustness_Trade-offs dataset (verified, used by Strain comparison)

**Citation:** Trivellin et al. 2023 (online 2023-10-30), Life Sci Alliance
7(1):e202302215; companion dataset. Repository:
[github.com/cectri/Robustness_Trade-offs](https://github.com/cectri/Robustness_Trade-offs)

**What it is:** A 24-strain, 29-condition yeast phenotype dataset
(ethanol yield, growth rate, robustness measures across conditions).

**Used for:** Strain comparison: the committed derived phenotype table
(`strains/data/trivellin_phenotypes.csv`, ADR-0007), the upstream-R
robustness test fixture (`tests/strains/fixtures/`), and the per-chemical
references in Supplementary Table S1 behind the lignocellulosic hints (see
"Strain comparison sources (#41)" below). Not used by Engine 1.

**Verification: verified, 4 of 4 checks pass.** The repo was cloned and
`processed_data/*_phenotype.csv` (2,088 rows across 24 strains) checked
directly against the paper's own reported values:
1. **Pass.** PE2 has the highest mean ethanol yield of all 24 strains,
   at 2.4-2.5x the all-strain average (raw and QC-filtered
   respectively) - matches the paper's "more than double the average."
2. **Pass, with an important nuance.** Raw `processed_data/*.csv` files
   contain physically impossible yields (up to 2.41 g/g). This is not a
   wrong column or wrong file - `scripts/Preprocessing.Rmd` in the same
   repo documents the exact QC filter the paper applies before analysis
   (`Yx<=0.61`, `Yp<=0.61`, `CDW<=39.65`, i.e. theoretical max 0.51 g/g
   + 0.1 margin), and the raw CSVs are deliberately pre-filter output of
   an earlier script. Applying that filter removes all out-of-range
   values.
3. **Pass.** Applying the documented QC filter takes 2,088 rows to
   exactly **2,059** - matching the paper's stated correlation-analysis
   count precisely. Separately, loading the raw files reproduces
   `Preprocessing.html`'s own printed `Rows: 2088 Columns: 13` exactly.
4. **Pass (reconciled 2026-10-08).** The paper's "~10,295 total
   phenotypic data points" is a cell count: 24 strains x 29 conditions x
   3 replicates = 2,088 wells x 5 phenotypes = 10,440 cells, less the 145
   cells of the 29 wells its preprocessing drops (`docs/DATA.md`, "Wells
   removed by the paper's preprocessing"; the #33 run of
   `Preprocessing.Rmd`: 10,440 in, 145 removed) = 10,295. Check 3's 2,059
   wells x 5 = 10,295. The committed table has 2,059 rows, so this holds
   on a cell basis. It does not hold as a non-null count: 10,070 of those
   10,295 cells are non-null, because preprocessing turns lag = 0 into NA
   for the 225 no-growth wells. The earlier count of 10,433 was the
   non-null count over the 2,088 unfiltered rows (10,440 cells less 7
   empty Yp cells, which are among the 145 removed), so it compared an
   unfiltered count with the paper's filtered one and is superseded.

**Trait units (checked 2026-10-20 against the paper's full text, PMC10618107):** CDW in g/liter, Yx and Yp in g/g, µmax in 1/h, lag in h (Figure S1 legend and Figures S6 to S10). Strain comparison's code key states these units.

**Caveat:** Dataset is usable for future strain-ranking work, but only
via `processed_data/*.csv` **after** applying the documented QC filter
(`Yx<=0.61`, `Yp<=0.61`, `CDW<=39.65`) - never use the unfiltered files
directly, since they contain values above the theoretical maximum. The
10,295 figure is a cell count (rows x 5, check 4 above); count non-null
values from the committed table, not rows x 5, when a value count is
quoted from this dataset. Strain comparison depends on this data (see Used for).

---

### Lignocellulosic hint sources (#41, read 2026-10-08)

Read to source the lignocellulosic hints in `strain_comparison/relevance_hints.csv`. Each quote is in that file's `rationale` column. These are the only hints the app now shows. The 46 hints of the removed Sucrose and Date flesh profiles have no source (our interpretation) and live, marked as such, in `docs/research/unverified-profile-hints.md` (#49). The wet-lab facts used in the sucrose gap statement (recipe YPS30, inoculum volume) come from the wet-lab contact Teeba Waddah (2026-10-06 and 2026-10-08); they are communications, not publications.

### Trivellin et al. 2023, Supplementary Table S1

**Citation:** Trivellin et al. 2023, Life Sci Alliance 7(1):e202302215, Table S1 (`inline-supplementary-material-1.xls`, from the article page). Reference list entries read from the paper's full text (Europe PMC, PMC10618107).

**Used for:** the per-chemical reference strings in the hints' `source` column (rows 3, 5, 7-12) and the two Trivellin sentences quoted in the profile notes (Materials and Methods, Performance measurement; Results). **Verified:** read directly. Table S1 gives author-year strings only, one per chemical.

### Works cited by Table S1, read in full text

- **Koppram et al. 2012**, Biotechnol Biofuels 5:32 (Europe PMC, PMC3408370): Table 1, composition of pretreated spruce hydrolysate. Supports furfural, acetic, formic, levulinic acid and arabinose.
- **van Dijk et al. 2019**, Bioresour Technol 292:121922 (Chalmers repository copy, version of record): section 2.2, composition of the steam-pretreated wheat straw hydrolysate. Supports HMF and xylose.
- **Kim 2018** (read as Kim D, Molecules 23:309; Europe PMC, PMC6017906): section 5.3, review statement that lactic acid is found in pretreated hydrolysates. Review, so secondary for the underlying measurements.
- **Favaro et al. 2013**, Biotechnol Biofuels 6:168 (Europe PMC, PMC4176503): read for the caveat that lactic acid is "not present in high amounts in lignocellulosic hydrolysates".

**Not read:** Palmqvist et al. 1998 (Appl Microbiol Biotechnol 50:545; no open full text found) and Cavka & Jönsson 2013 (Bioresour Technol 136:368; the publisher page refused automated access).

---

## Engine 1 sources

The entries in this section belong to the retired Ghose-Tyagi engine ([ADR-0008](adr/0008-replace-engine-1-with-the-batch-kinetics-model.md)). Sources for the batch kinetics model that replaces it are listed below under "Batch kinetics model sources", and each value's location, conditions and verification level are in [research/engine1-batch-model-parameter-sourcing.md](research/engine1-batch-model-parameter-sourcing.md).

## Batch kinetics model sources

Read on 2026-10-19 with AI assistance. Not yet verified by the team: no team member has yet re-checked these values against the papers. "Full text" means the passage giving the value was read in the paper's text on PubMed Central.

### Pagliardini et al. 2010
Pagliardini J et al. (2010), "Quantitative evaluation of yeast's requirement for glycerol formation in very high ethanol performance fed-batch process", *Microbial Cell Factories* 9:36. DOI [10.1186/1475-2859-9-36](https://doi.org/10.1186/1475-2859-9-36), PMID 20492645, PMC2887396. **Used for:** µmax, Pmax,x, Yxs, Yps, Ygs (Table 3, column WT). **Reading level:** full text. **Caveat:** measured in an aerated fed-batch with strain CEN.PK113-7D at pH 4 and 30 °C; Ygs is the whole-run yield and its printed spread is not usable. **Also used for:** the Engine 1 page's statement that glycerol takes "up to about 5%" of the carbon (retired-engine finding). Checked 2026-10-20 against the full text (PMC2887396): the abstract's Background says glycerol is "the major by-product accounting for up to 5% of the carbon in ethanolic fermentation", and the Introduction repeats it with a citation to earlier work, so it is the paper's background statement, not its own measurement.

### Boender et al. 2009
Boender LGM et al. (2009), "Quantitative physiology of *Saccharomyces cerevisiae* at near-zero specific growth rates", *Applied and Environmental Microbiology* 75:5607-5614. DOI [10.1128/AEM.00429-09](https://doi.org/10.1128/AEM.00429-09), PMID 19592533, PMC2737911. **Used for:** ms (0.50 mmol of glucose per g of biomass per hour, abstract and Results). **Reading level:** abstract only. The abstract was read directly and gives the value and the anaerobic glucose-limited chemostats; the strain (CEN.PK113-7D), medium, pH 5 and 30 °C come from the PubMed Central page as summarised by a fetch tool, were not read directly, and are marked so on the page. **Caveat:** anaerobic, glucose-limited, almost no growth.

### Zentou et al. 2021
Zentou H et al. (2021), "A new model of alcoholic fermentation under a byproduct inhibitory effect", *ACS Omega* 6:4137-4146. DOI [10.1021/acsomega.0c04025](https://doi.org/10.1021/acsomega.0c04025), PMID 33644536, PMC7906595. **Used for:** Ks (11.4 to 11.7 g/L). **Reading level:** full text. **Caveat:** dry yeast of unnamed strain, rich medium with added by-products, microaeration for two hours.

### Luong 1985
Luong JHT (1985), "Kinetics of ethanol inhibition in alcohol fermentation", *Biotechnology and Bioengineering* 27:280-285. DOI [10.1002/bit.260270311](https://doi.org/10.1002/bit.260270311), PMID 18553670. **Used for:** Pmax,p (115 g/L). **Reading level:** abstract only. **Caveat:** ATCC 4126, anaerobic batch; medium, pH and temperature not in the abstract.

### Thatipamala et al. 1992
Thatipamala R, Rohani S, Hill GA (1992), "Effects of high product and substrate inhibitions on the kinetics and biomass and product yields during ethanol batch fermentation", *Biotechnology and Bioengineering* 40:289-297. DOI [10.1002/bit.260400213](https://doi.org/10.1002/bit.260400213), PMID 18601115. **Used for:** informing Ki,S, which is the team's assumption (150 g/L) informed by the onset level the abstract reports (substrate inhibition occurs above 150 g/L). **Reading level:** abstract only. **Caveat:** an onset level, not a fitted constant; strain, medium, pH and temperature not in the abstract.

### Lip et al. 2020 (published version)
Lip KYF et al. (2020), *Biotechnology Reports* 26:e00462. DOI [10.1016/j.btre.2020.e00462](https://doi.org/10.1016/j.btre.2020.e00462), PMID 32477898, PMC7251540. **Used for:** Tmin 3.08 ± 0.92, Topt 30.03 ± 0.85 and Tmax 41.21 ± 0.81 °C, the CEN.PK113-7D row of Table 1 (standard deviations from three independent fits). **Reading level:** full text (Table 1 read from the article's XML on Europe PMC). **Caveat:** the fit is to growth in aerobic 24-well microtiter plates on 7.5 g/L glucose over 12 to 40 °C, not chemostats and not a high-sugar batch; Tmin and Tmax lie outside the temperatures measured; the curve form (Rosso et al. 1993) was not opened.

### Ghose & Tyagi (1979), for the batch kinetics model
**Used for:** the straight-line form behind nx and np (the value 1 is the team's choice, and the paper does not source it for this yeast). **Reading level:** abstract only. The abstract was read in a Consensus search result on 2026-10-19; PubMed returned nothing for it, and the publisher page refused access (HTTP 403). **Caveat:** strain NRRL-Y-132, conditions not in the abstract; for np the abstract's line is for ethanol production, not the upkeep term.

### Papagianni et al. 2007, Nagodawithana et al. 1976, Duc et al. 2017, Fan et al. 2014, Zhang et al. 2009, Cramer et al. 2002 (ticket 07 searches)
Read by abstract only on 2026-10-19 and **not used for any value**: each bears on Ki,S or kd without giving a value for this yeast. They are listed, with what each does and does not say, in [research/engine1-modelling-choices-source-search.md](research/engine1-modelling-choices-source-search.md).

### Ghose & Tyagi (1979)

**Citation:** Ghose, T.K. and Tyagi, R.D. (1979). "Rapid ethanol
fermentation of cellulose hydrolysate. II. Product and substrate
inhibition and optimization of fermentor design." *Biotechnology and
Bioengineering*, 21(8), 1401-1420. DOI: [10.1002/bit.260210808](https://doi.org/10.1002/bit.260210808)

**Used for:** `mu_max`, `v_max`, `Ks`, `Ks_prime`, `omega`,
`omega_prime`, `P_crit_growth`, `P_crit_production`, `Yxs` and `Yps` in
`legacy/engine1/parameters.py`.

**Verification:** Primary - the paper's own full text was located and
read directly (not an abstract, not a citing review), including its
final numerical parameter summary. See
`docs/research/engine1-kinetic-parameters-sourcing.md` #1.

**Caveat:** Strain (*S. cerevisiae* NRRL-Y-132) and substrate (bagasse
hydrolysate) both differ from this project's own strain (not yet
chosen) and substrate (see the [target application](CONTEXT.md)) - the
standing strain/substrate
mismatch stated in every run's notes (`legacy/engine1/notes.py`). The paper's
actual model combines Andrews/Haldane-form substrate inhibition with
linear ethanol inhibition, applied separately to growth and to ethanol
production - richer than the linear-ethanol-only subset this project
had originally scoped, and adopted here in full because the
substrate-inhibition term is what lets the model represent a stall
before the sugar is used up. This also **supersedes** the
Luedeking-Piret search below: the paper's own ethanol-production rate
equation (νmax, Ks′, ω′, P_crit_production) plays the role
`alpha`/`beta` were being sourced for, so those two parameters are
dropped from `legacy/engine1/parameters.py` rather than kept as an open gap.

---

### Ji et al. 2016 (Luedeking-Piret candidate - checked, superseded)

**Citation:** Ji, M., Miao, Y., Chen, J.Y., You, Y., Liu, F., Xu, L.
(2016). "Growth characteristics of freeze-tolerant baker's yeast
*Saccharomyces cerevisiae* AFY in aerobic batch culture." *SpringerPlus*,
5, 503. DOI: [10.1186/s40064-016-2151-3](https://doi.org/10.1186/s40064-016-2151-3) (PMC4842200)

**Used for:** Was a candidate source for `alpha`/`beta` in
`legacy/engine1/parameters.py` - never entered as the parameter value, and
`alpha`/`beta` have since been dropped entirely (see the Ghose & Tyagi
1979 entry above): Ghose-Tyagi's own combined model does not use a
Luedeking-Piret relation for ethanol production, so no substitute for
this candidate is needed.

**Verification:** Open access, full text read directly (Table 2, Eq. 4).

**Caveat:** Fitted on glucose under aerobic conditions (not
molasses/date syrup), and the fitted coefficients (5.67, -1.72) are
between two specific-rate terms rather than the classic non-negative
growth/non-growth-associated ethanol-production form - not a drop-in
numeric match, and moot now that `alpha`/`beta` are no longer part of
the parameter set.

---

### El-Gendy et al. 2013 (Yxs/Yps candidate - checked, superseded)

**Citation:** El-Gendy, N.S., Madian, H.R., Abu Amr, S.S. (2013).
"Design and Optimization of a Process for Sugarcane Molasses
Fermentation by *Saccharomyces cerevisiae* Using Response Surface
Methodology." *International Journal of Microbiology*, 2013, 815631.
DOI: [10.1155/2013/815631](https://doi.org/10.1155/2013/815631) (PMC3810320)

**Used for:** Was checked as a candidate source for `Yxs`/`Yps` in
`legacy/engine1/parameters.py`; superseded once Ghose & Tyagi (1979)'s own
full text was found to report both coefficients directly.

**Verification:** Open access, full text read directly.

**Caveat:** On full-text read, this paper reports only ethanol titer
under RSM-optimized conditions, not a biomass or substrate-normalized
yield coefficient - it was correctly not used for `Yxs`/`Yps`. A
commonly-repeated web figure (~0.16-0.495 / ~0.225-0.3) could not be
traced to any verifiable table and was never used either.

---

### Lip et al. 2020 (cardinal temperatures)

**Citation:** Lip, K.Y.F., Garcia-Rios, E., Costa, C.E., Guillamon,
J.M., Domingues, L., Teixeira, J., van Gulik, W.M. (2020). "Selection
and subsequent physiological characterisation of industrial
*Saccharomyces cerevisiae* strains during continuous growth at sub- and
supra-optimal temperatures." bioRxiv preprint. DOI: [10.1101/2020.01.30.926709](https://doi.org/10.1101/2020.01.30.926709)

**Used for:** `T_min`, `T_opt`, `T_max` in `legacy/engine1/parameters.py`.

**Verification:** Open access, full text read directly (Table 1).

**Caveat:** Table 1 gives each of the 13 strains' own fitted values (Results 3.1 gives the ranges across them), and its CEN.PK113-7D row is what the replacement Engine 1 uses (see below); the retired engine used the midpoints of the ranges. The model-form citation (Rosso, Lobry &
Flandrois 1993, *J. Theor. Biol.* 162(4):447-463, DOI
10.1006/jtbi.1993.1099) is confirmed to exist but was not independently
opened (paywalled); no numeric value is attributed to Rosso 1993 itself.

---

### Ahmad et al. 2021 (date-waste consistency check)

**Citation:** Ahmad, A., Naqvi, S.A., Jaskani, M.J., Waseem, M., Ali, E.,
Khan, I.A., Manzoor, M.F., Siddeeg, A., Aadil, R.M. (2021). "Efficient
utilization of date palm waste for the bioethanol production through
*Saccharomyces cerevisiae* strain." *Food Science & Nutrition*, 9(4),
2066-2074. DOI: [10.1002/fsn3.2175](https://doi.org/10.1002/fsn3.2175) (PMC8020936)

**Used for:** The date-waste consistency check, called the date-waste
validation target until 2026-10-19 (issue #13, tested in issue #18) -
`legacy/engine1/parameters.py`'s `DATE_WASTE_VALIDATION_TARGET`. It is a
qualitative consistency check, not validation (see [CONTEXT.md](CONTEXT.md)).

**Verification: mixed, field by field.** A second full-text pass (after
the citation was already used to scope issue #18) found this paper
reports five conditions, but only three are its own independent result:

| Field | Value | Verification |
|---|---|---|
| Temperature | 30 °C | **Primary** - the paper's own Table/Figure 1 |
| Inoculum size | 25% | **Primary** - the paper's own Table 2 (5-50% tested; maximum 11.4 mL ethanol per 100 mL substrate; the abstract's 15% v/v disagrees with that maximum) |
| Active fermentation window | 36-72 h | **Primary** - the paper's own observation (no sugar consumption after 72 h) |
| pH | 4-4.5 | **Secondhand** - appears only inside Ahmad et al.'s own citation to Azhar et al. (2017); Ahmad et al.'s own method fixed pH at 4 rather than testing it |
| Initial sugar concentration | 38 g/100 g | **Secondhand** - same Azhar et al. (2017) citation, not Ahmad et al.'s own experiment |

**Sweep levels (consistency check, 2026-10-19):** temperatures 30, 35 and 40 °C are in the text; 25 °C, the lowest, is read from the horizontal axis of Fig. 1 (not stated in the text). Fig. 1's printed value at 30 °C looks like 11.7, against 11.4 in Table 2 (a low-resolution image, so this is a reading and not a quote). The paper holds pH 4 in its method. It contains no stoichiometry statement; the review's stoichiometry claim about this paper is not supported as stated. Result: the new engine failed the check, see ENGINEERING_v2.md cycle 22, step 10.

**Caveat:** pH and initial sugar concentration must not be attributed to
Ahmad et al. 2021 as independently-verified values - see the Azhar et
al. 2017 entry below for why. Issue #18's validation test is narrowed to
the three primary fields only
(`ValidationTarget.independently_verified_fields()`). Full detail in
`docs/research/engine1-kinetic-parameters-sourcing.md` #5 and
`docs/ENGINEERING_v2.md` cycle 16.

---

### Azhar et al. 2017 (flagged unreliable, not independently used)

**Citation:** Azhar et al. (2017), as cited in Ahmad et al. 2021 (Food
Sci Nutr 9(4):2066-2074, doi:10.1002/fsn3.2175). The full reference is
in Ahmad et al.'s reference list and has not been copied here or read.

**Used for:** Nothing in this project directly - it is cited *within*
Ahmad et al. 2021 for the pH (4.5) and initial-sugar (38 g/100 g) figures
above, and this project does not use it as a standalone source.

**Verification:** Not read by this project. It was earlier described as
"an internally contradictory review (per this project's domain notes)";
no such note exists in this repo, so that description is withdrawn
(issue #44). It stays flagged for a simpler reason: this project has
never read it, so values reaching us only through Ahmad et al.'s
citation of it are secondhand and are not used.

**Caveat:** This entry exists specifically so nobody later re-derives
pH=4.5 or sugar=38g/100g "from Ahmad 2021" without seeing that the real
origin is this flagged, unverified review.

---

### van Aalst et al. 2023 (engine validation data)

**Citation:** van Aalst ACA, Jansen MLA, Mans R, Pronk JT (2023). "Quantification and mitigation of byproduct formation by low-glycerol-producing *Saccharomyces cerevisiae* strains containing Calvin-cycle enzymes." *Biotechnology for Biofuels and Bioproducts*. DOI: [10.1186/s13068-023-02329-9](https://doi.org/10.1186/s13068-023-02329-9) (PMC10176687). **Licence:** CC BY 4.0 (article and additional files).

**Used for:** engine validation only, never to set a parameter. Additional file 3 (13068_2023_2329_MOESM3_ESM.xlsx) holds the measured OD, dry weight, glucose, ethanol, glycerol and acetate of two independent duplicate anaerobic batch bioreactor cultures of the reference strain IME324 (CEN.PK lineage) on 20 g/L glucose, 30 °C, pH 5, defined medium with ergosterol and Tween 80. The numbers are published, so nothing was digitised from a figure. The chosen-source search, with every candidate and why it was rejected, is in ENGINEERING_v2.md cycle 22, step 11. **Verification:** the Additional file was read in full by the assistant (the sheets used); the main text was read in part (methods and abstract); the strain row of IME324 was not read. Not verified by the team.

### RT-qPCR methods (ticket 15)

- **Pfaffl 2001**, Nucleic Acids Research 29(9):e45, doi:10.1093/nar/29.9.e45 (PMC55695): read in full text on 2026-10-20. Used for the efficiency-corrected ratio (Equation 1: R = (E_target)^ΔCP_target / (E_ref)^ΔCP_ref, ΔCP the crossing point of the control minus the sample) and its Table 3 test values, and for the CV of replicate crossing points (Table 1, whose note says "The calculation of test precision and test variability is based on the CP variation from the CP mean value."). We could not reproduce two of the twelve printed Table 3 ratios, both at 4.0 ng of the reference gene Gst (the "low 20%" rows; E_Gst 1.99, ΔCP_Gst −0.127 from Table 2): TyrA, E 2.09, ΔCP +5.487, our 2.09^5.487 / 1.99^−0.127 = 62.316 against the printed 62.102 (printed 0.34% lower); PyrB, E 2.16, ΔCP −4.277, our 2.16^−4.277 / 1.99^−0.127 = 0.040504 against the printed 0.04031 (printed 0.48% lower). The test tolerance is 0.1%; the other ten agree within it. This rests on our reading of which Table 2 ΔCP belongs to each Table 3 row, so it is recorded as a ratio we could not reproduce, not as an error in the paper (`tests/labdata/test_qpcr.py`, strict expected failure).
- **Vandesompele et al. 2002**, Genome Biology 3(7):research0034, doi:10.1186/gb-2002-3-7-research0034 (PMC126239, open access): read in full text on 2026-10-20. Used for the geometric-mean normalisation factor, the gene-stability measure M (the average pairwise variation, the standard deviation of the log-transformed expression ratios) and V(n/n+1) for 3 ≤ n ≤ 9. Verbatim sentences used (Results): "For accurate averaging of the control genes, we propose to use the geometric mean instead of the arithmetic mean, as the former controls better for possible outlying values and abundance differences between the different genes." (under "Normalization factor calculation based on the geometric mean of multiple control genes"); "For every control gene we determined the pairwise variation with all other control genes as the standard deviation of the logarithmically transformed expression ratios, and defined the internal control gene-stability measure M as the average pairwise variation of a particular gene with all other control genes." (under "Gene-stability measure and ranking of selected housekeeping genes"). Its raw expression values (additional data file 1) could not be downloaded (the PMC file is behind a challenge page), so its Table 3 rankings are not reproduced.
- **Livak and Schmittgen 2001**, Methods 25:402-408, doi:10.1006/meth.2001.1262: behind a paywall, **not read in full text** (abstract and the citing literature only). The 2^-ΔΔCt formula is the standard statement of the method and is checked against Pfaffl's equation with both efficiencies 2; the 100%-efficiency assumption is stated and attributed to the method, but no sentence of the paper is quoted and its worked example is not reconstructed. Its error-propagation passage could not be quoted, so no uncertainty is shown for a 2^-ΔΔCt fold change.
- **Bustin et al. 2009 (MIQE)**, Clinical Chemistry 55(4):611-622, doi:10.1373/clinchem.2008.112797: behind a paywall, not read. It is cited only for the requirement, as the project's brief states it, that no-RT and no-template controls are recorded; no threshold is taken from it.
- **Teste et al. 2009**, BMC Molecular Biology 10:99, doi:10.1186/1471-2199-10-99 (PMC2776018, open access): used only for the names of the three yeast reference genes ALG9, TAF10 and UBC6 offered as a preset; the genes' systematic names are R64 names. Its abstract was read on 2026-10-20: with the algorithm geNorm, "ALG9, TAF10, TFC1 and UBC6 turned out to be genes whose expression remained stable, independent of the growth conditions and the strain backgrounds tested in this study". The rest of the full text was not read, and no team member has checked it.

### Ensembl reference coding sequences and the team's primer list (ticket 16)

- **Ensembl Genomes Fungi release 63**, `Saccharomyces_cerevisiae.R64-1-1.cds.all.fa.gz` (3,801,332 bytes, SHA-256 `159651a0141d5302c0541c33651fce5c067a47731eabc0955911a6fedd5d296d`), https://ftp.ensemblgenomes.ebi.ac.uk/pub/fungi/release-63/fasta/saccharomyces_cerevisiae/cds/. Used by Lab data's primer and sequence tools (installed by `make reference`, kept out of git) and, as a 37-record unmodified subset, by their tests. **Licence statement, read 2026-10-20:** Ensembl's disclaimer says it "imposes no restrictions on access to, or use of, the data provided" and that its data "are available without restriction"; it also says some data may carry third-party constraints and states no redistribution or attribution term. Ensembl is credited in the README. The checksum was reproduced by a fresh download on 2026-10-20; the licence reading is the assistant's and no team member has checked it.
- **The team's RT-qPCR primer list** (12 pairs), compiled by the team on 2026-10-06 in synova-v7, the team's browser prototype: published pairs each carry their paper and DOI (listed in `tests/labdata/fixtures/team_qpcr_primers.csv`); pairs marked designed_here were designed by the team and are untested. The sequences of published pairs were copied from the prototype and have not been re-read in the cited papers for this repository.

### Engine-validation candidates that were not used (read only as far as stated)

- Pagliardini et al. 2013, *Microb. Cell Fact.* 12:29 (PMC3639890): not used; the brief excludes Pagliardini sources. Seen as a Europe PMC record only.
- Dekker et al. 2019, *FEMS Yeast Res.* 19:foz060 (PMC6750169): not used; the Figure 1 legend, which was read, describes CO2 production profiles, not glucose and ethanol.
- Marc et al. 2013, *Microb. Cell Fact.* 12:83 (PMC3851978): not used; judged from its title only, which was not read further.

## Tools (not scientific claims, recorded for completeness)

### pydeseq2

**Used for:** Deterministic differential-expression statistics (fold
change, p-value, adjusted p-value) in Engine 2's raw-counts input path.
Not a machine-learning model; no AI-disclosure requirement applies.
See `README.md`.

### Claude Code (Anthropic)

**Used for:** Drafting parts of Engine 2's code/docs and all of Engine
1's parameter-sourcing research and code so far, reviewed by the team
before commit. See `README.md`'s AI use disclosure and
`.claude/RESPONSIBLE_AI_USE.md`.

---

## Checked and not found in this project

Two items mentioned in project conversation were checked against the
repo and its full git history and were not found committed anywhere.
The ENA5 and Trivellin items were confirmed real by the team and are
now recorded above (see "ENA5 condition mislabeling" under Wang et al.
2022, and "Trivellin et al. 2023 — Robustness_Trade-offs dataset" in the
Strain comparison sources section) - they existed only in conversation until
now, not because they were omitted by mistake. One item remains
unresolved:

- **"Monnin" dataset** - no reference anywhere in the repo's files or
  commit history, and not yet re-supplied. If this is a real source,
  it should be described the same way ENA5 and Trivellin were - what it
  is, its citation/link, and what was or wasn't verified - before it is
  recorded here.
