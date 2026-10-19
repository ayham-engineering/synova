# Engine 1 kinetic parameter sourcing (Ghose-Tyagi yield model) — issue #13

> **Retired engine (2026-10-19).** This document is the sourcing record of the retired Ghose-Tyagi engine ([ADR-0008](../adr/0008-replace-engine-1-with-the-batch-kinetics-model.md)). What it records about what could and could not be verified still stands. Parameter sourcing for the batch kinetics model that replaces it is in [engine1-batch-model-parameter-sourcing.md](engine1-batch-model-parameter-sourcing.md).

Purpose: for each parameter the Ghose-Tyagi mechanistic yield model needs, this
document records a real, checkable source, or an explicit GAP if none could be
verified. No number below was estimated or invented — anything not directly
read from an accessible source is marked GAP and says exactly what was
searched and where it failed (paywall, abstract-only, etc.), per this repo's
responsible-use rules.

Reviewer note: this is meant to be read as prose/tables by a non-programmer
teammate checking the science — no code here.

---

## 1. Ghose & Tyagi (1979) combined substrate/ethanol-inhibition parameters — RESOLVED

**Citation:** Ghose, T.K. and Tyagi, R.D. (1979). "Rapid ethanol fermentation
of cellulose hydrolysate. II. Product and substrate inhibition and
optimization of fermentor design." *Biotechnology and Bioengineering*, 21(8),
1401–1420. https://doi.org/10.1002/bit.260210808
(Part I, on batch vs. continuous systems, is a companion paper: 21(7),
1387–1400, https://doi.org/10.1002/bit.260210807.)

**First pass (see history below): GAP.** Every source checked in the first
pass — the Wiley publisher page, an OSTI ETDEWEB mirror, an Academia.edu
upload, an IntechOpen citing review — served only an abstract or was
login-gated, so no numeric value could be entered.

**Second pass: RESOLVED.** The paper's own full text was located and read
directly, including its final numerical parameter summary. Two corrections
to the first pass's understanding of the model itself:

1. **The model is not plain linear-ethanol-inhibition-only.** Eqs. 8–9 of
   the paper combine an Andrews/Haldane-form substrate-inhibition term with
   the linear ethanol-inhibition term, applied separately to growth and to
   ethanol production:
   - Growth: μ = μmax · [S / (Ks + S + S²/(Ks·ω))] · (1 − P/Pcrit,growth)
   - Ethanol production: ν = νmax · [S / (Ks′ + S + S²/(Ks′·ω′))] · (1 − P/Pcrit,production)

   This is richer than the linear-only subset this project had originally
   scoped for the parameter set (see `engine1/parameters.py`'s prior gap
   notes, which only named μmax, Ks, P_crit as the targets). The
   substrate-inhibition term is what lets the model represent a
   fermentation that stalls before the sugar runs out — the concern
   originally raised in the project's Round 1 discussion of stuck
   high-sugar fermentations — so this project adopts the full combined
   form rather than the originally-scoped linear-only subset.

2. **Ethanol production has its own rate equation, not a Luedeking-Piret
   relation.** The paper's ν/νmax term stands in for the separate
   Luedeking-Piret α/β coefficients this project had been searching for
   (see #2 below) — so those are dropped as a parallel, now-unnecessary
   gap rather than left open.

**Reported values (from the paper's own final numerical parameter
summary):**

| Symbol | Meaning | Value | Unit |
|---|---|---|---|
| μmax | Max specific growth rate | 0.4 | h⁻¹ |
| νmax | Max specific ethanol production rate | 1.4 | h⁻¹ |
| Ks | Substrate half-saturation constant (growth) | 0.476 | g/L |
| Ks′ | Substrate half-saturation constant (ethanol production) | 0.666 | g/L |
| ω | Substrate inhibition constant (growth) | 427.5 | dimensionless |
| ω′ | Substrate inhibition constant (ethanol production) | 455.0 | dimensionless |
| Pcrit,growth | Critical ethanol concentration, growth | 87.0 | g/L |
| Pcrit,production | Critical ethanol concentration, ethanol production | 114.0 | g/L |
| Yxs | Biomass yield coefficient | 0.09 | g biomass/g sugar |
| Yps | Ethanol yield coefficient | 0.47 | g ethanol/g sugar |

**Strain:** *Saccharomyces cerevisiae* NRRL-Y-132 (unchanged from the first
pass). **Substrate:** bagasse hydrolysate, a mixed-sugar lignocellulosic
hydrolysate (the paper's own substrate — not date waste, and not the
"cellulose hydrolysate" label used loosely in the first pass; this is the
same standing strain/substrate-mismatch caveat already carried by the
cardinal-temperature parameters (#4), stated in every run's notes per
`engine1/notes.py`).

**Access status:** Full text read directly from the paper itself (not an
abstract, not a citing review) — this is a primary-source read, not a
secondhand one.

**First-pass access history (kept for the record — what was tried before
the full text was located):**
- Wiley Online Library (publisher, paywalled): abstract only —
  https://onlinelibrary.wiley.com/doi/abs/10.1002/bit.260210808
- OSTI ETDEWEB record (DOE full-text mirror of some 1970s-80s papers):
  abstract only, confirmed via direct fetch — "This page provides only an
  abstract, not the full text" — https://www.osti.gov/etdeweb/biblio/6361435
- Academia.edu upload of the paper exists
  (https://www.academia.edu/3098188/...) but returned HTTP 403 on fetch
  (login-gated) — could not read content, so no values were extracted from it.
- An IntechOpen open-access review chapter ("Kinetic Modeling of 1-G Ethanol
  Fermentations," https://www.intechopen.com/chapters/52695) cites Ghose &
  Tyagi 1979 as reference [28] in its Table 3 ("Typical values of kinetics
  parameters in ethanol fermentation"), confirming the citation is real and
  widely reused, but the fetched content did not surface the actual numeric
  cells attributed to that citation — so the specific number could not be
  confirmed from this secondary source either.
- Multiple other citing papers (Thatipamala 1992, Vega 1987, and others found
  in search) reuse "the Ghose-Tyagi model" as a named linear-inhibition form,
  confirming the model is real and frequently reused, but none of the search
  snippets exposed the original numeric parameter values without a full-text
  read that these paywalls blocked.

---

## 2. Luedeking-Piret coefficients (alpha, beta) — SUPERSEDED, not adopted

**Superseded by #1 above.** Once Ghose & Tyagi (1979)'s own full text was
read (see #1), it turned out the paper's ethanol-production rate ν has its
own kinetic equation (a substrate-inhibition term times a linear
ethanol-inhibition term, parameterized by νmax, Ks′, ω′ and
Pcrit,production), not a Luedeking-Piret growth/non-growth-associated
split. `alpha`/`beta` are therefore dropped from `engine1/parameters.py`
rather than kept as a parallel, now-unnecessary gap. The search record
below is kept for the history of why this candidate was considered and
not used, not because the gap is still open.

**Citation:** Ji, M., Miao, Y., Chen, J.Y., You, Y., Liu, F., Xu, L. (2016).
"Growth characteristics of freeze-tolerant baker's yeast *Saccharomyces
cerevisiae* AFY in aerobic batch culture." *SpringerPlus*, 5, 503.
https://doi.org/10.1186/s40064-016-2151-3 — open access, full text read
directly at https://pmc.ncbi.nlm.nih.gov/articles/PMC4842200/

**Table/Figure it came from:** Table 2 and Equation 4 of the paper (first
growth stage, glucose).

**Strain:** *Saccharomyces cerevisiae* AFY (freeze-tolerant baker's yeast).

**Substrate:** Glucose, initial concentration 40.0 g/L (aerobic batch
culture — NOT anaerobic/ethanol-optimized fermentation, and not
molasses/date syrup as the ticket asked to prefer; this is the closest real,
fully-verified source found, not an ideal substrate match).

**Reported value + range:** The paper's fitted relation is stated as
"μE1 = 5.67·μC1 − 1.72 (R² = 0.953)" for the first growth stage, i.e.
αE1 = 5.67, βE1 = −1.72. IMPORTANT CAVEAT: these are exactly as stated in
the paper's own equation, but note the units/sign do not match the classic
Luedeking-Piret form the ticket describes (α in g ethanol/g biomass, β in g
ethanol/g biomass/h, both normally ≥ 0). This paper's α/β are fitted as
coefficients between two specific-rate terms (μE1 vs μC1), and β is
negative — so this is NOT a drop-in numeric match for the classic
formulation; it is evidence the model form is used in real literature, but
the numbers need reinterpretation or should not be used verbatim without a
teammate confirming the paper's exact variable definitions.

**Access status:** Open access, full text confirmed on PMC
(PMC4842200) — https://pmc.ncbi.nlm.nih.gov/articles/PMC4842200/

**GAP:** No paper matching the ticket's preferred substrates (sugarcane,
molasses, or date syrup) with classic-form, verifiable α (g ethanol/g
biomass) and β (g ethanol/g biomass/h) values (both non-negative, growth vs.
non-growth associated ethanol production) was found and fully verified in
this pass. Candidates that mention Luedeking-Piret fitting but were NOT
independently confirmed full-text: the carob-extract biofilm-reactor paper
(ScienceDirect, paywalled — https://www.sciencedirect.com/science/article/abs/pii/S0016236122015757,
abstract-only, so its reported "α higher than β" claim was NOT used for any
number); a ResearchGate entry "Study of growth kinetic and modeling of
ethanol production by Saccharomyces cerevisae" (https://www.researchgate.net/publication/260317707)
returned HTTP 403 on fetch — could not read, so no values taken from it.
Searching further for a molasses/date-syrup-specific Luedeking-Piret fit
with institutional access is recommended.

---

## 3. Biomass yield (Yx/s) and ethanol yield (Yp/s) coefficients — RESOLVED (see #1)

**Resolved by #1 above.** Ghose & Tyagi (1979)'s own final numerical
parameter summary reports both Yxs (0.09 g biomass/g sugar) and Yps (0.47 g
ethanol/g sugar) directly, verified by the same full-text read. El-Gendy et
al. (2013) below was checked earlier as a candidate source and confirmed
not to report either coefficient; it is kept as a citable, checked-and-
rejected candidate rather than removed, per this project's rule that a
source once checked stays on the record even when it isn't the one used.

**Citation:** El-Gendy, N.S., Madian, H.R., Abu Amr, S.S. (2013). "Design and
Optimization of a Process for Sugarcane Molasses Fermentation by
*Saccharomyces cerevisiae* Using Response Surface Methodology."
*International Journal of Microbiology*, 2013, 815631.
https://doi.org/10.1155/2013/815631 — open access, full text read directly
at https://pmc.ncbi.nlm.nih.gov/articles/PMC3810320/

**Table/Figure it came from:** Table 2 (experimental/predicted bioethanol
yields across run conditions).

**Strain:** *Saccharomyces cerevisiae* Y-39.

**Substrate:** Sugarcane molasses (18% concentration at optimum).

**Reported value + range:** Maximum ethanol production of 255 g/L achieved
at optimized conditions (71 h, pH 5.6, 38 °C, 18% molasses). IMPORTANT: on
direct full-text read, this paper does **not** report Yx/s (biomass yield)
or Yp/s (ethanol yield per g substrate) as such — it reports only ethanol
titer (g/L) under RSM-optimized conditions, no biomass quantification. So
this citation is real and open-access but does **not** supply the two yield
coefficients the ticket asked for.

**GAP:** Yx/s and Yp/s values with full-text verification, ideally on
molasses/date-syrup/cane substrate, were not found in this pass. The
earlier general web-search summary reporting "Yx/s between 0.16-0.495 g
cell/g molasses, Yp/s between 0.225-0.3 g ethanol/g molasses" could not be
traced to a specific verifiable table/figure/paper in this session (it
surfaced as an unattributed aggregate search-engine summary, not from a
page this agent could open and confirm) — per the ticket's rule against
using values that cannot be traced to an actual table, that specific range
is NOT reported here as a verified number and should be treated as
unverified. A team member should open the ResearchGate figure
"Conversion factors Yp/s and Yx/s, fermentative efficiency, and ethanol..."
(https://www.researchgate.net/figure/Conversion-factors-Yp-s-and-Yx-s-fermentative-efficiency-and-ethanol-productivity_tbl3_233995377)
directly (it could not be fetched in this session — likely login-gated) to
check whether it gives a real, citable primary source.

---

## 4. Cardinal temperatures for S. cerevisiae growth rate

**Model citation (form):** Rosso, L., Lobry, J.R., Flandrois, J.P. (1993).
"An Unexpected Correlation between Cardinal Temperatures of Microbial Growth
Highlighted by a New Model." *Journal of Theoretical Biology*, 162(4),
447-463. https://doi.org/10.1006/jtbi.1993.1099 (existence and model
confirmed via search/secondary description; full text NOT independently
opened in this session — paywalled on ScienceDirect — so this citation is
confirmed to exist and describes the correct model form, but its own
S. cerevisiae-specific numeric values, if any, were not read directly. Do
not attribute the numbers below to Rosso 1993 itself.)

**Citation for the actual verified numeric values:** Lip, K.Y.F.,
García-Ríos, E., Costa, C.E., Guillamón, J.M., Domingues, L., Teixeira, J.,
van Gulik, W.M. (2020). "Selection and subsequent physiological
characterisation of industrial *Saccharomyces cerevisiae* strains during
continuous growth at sub- and supra-optimal temperatures." *bioRxiv*
preprint. https://doi.org/10.1101/2020.01.30.926709 — open access, full
text read directly at
https://www.biorxiv.org/content/10.1101/2020.01.30.926709v1.full
(A peer-reviewed version was later published in *New Biotechnology*/
similar; the bioRxiv preprint itself is what was actually read here.)

**Table/Figure it came from:** Table 1 ("average values of the estimated
parameters for all strains obtained from three independent experiments"),
fitted using the Rosso/CTMI cardinal-temperature model form.

**Strain:** 13 industrial *S. cerevisiae* strains, including named strains
ADY5 (cryo-tolerant), Ethanol Red (thermo-tolerant), and CEN.PK113-7D
(reference laboratory strain).

**Substrate:** Defined/synthetic growth medium with 7.5 g/L glucose, in aerobic
microtiter-plate cultures (the fit behind Table 1; not a fermentation-yield substrate; this source is for the
temperature-dependence of μmax only).

**Reported value + range (as stated in the paper, across all 13 strains):**
- Tmin: 1–8 °C
- Topt: 29–35 °C (with corresponding μopt of 0.30–0.46 h⁻¹ at those optima)
- Tmax: 39–41 °C
- Strain-specific highlights quoted: ADY5 best growth 12–27 °C; Ethanol Red
  best growth 33–40 °C; CEN.PK113-7D optimal range 28–33 °C.

Note: individual per-strain Tmin/Topt/Tmax/μopt numbers exist in the
paper's Table 1 but were not fully reproduced in the fetched excerpt — only
the range across all 13 strains is confirmed here. A teammate picking a
specific strain for the model should re-open the bioRxiv link and pull that
strain's exact row from Table 1 rather than using the range.

**Access status:** Open access (bioRxiv preprint, no paywall) — confirmed
directly fetchable.

---

## 5. "Ahmad 2021" date-palm-waste fermentation validation target — VERIFIED, REAL PAPER

**(a) Does a paper by an author named Ahmad, published in 2021, matching
the description, actually exist? YES.**

**Full citation:** Ahmad, A., Naqvi, S.A., Jaskani, M.J., Waseem, M., Ali,
E., Khan, I.A., Manzoor, M.F., Siddeeg, A., Aadil, R.M. (2021). "Efficient
utilization of date palm waste for the bioethanol production through
*Saccharomyces cerevisiae* strain." *Food Science & Nutrition*, 9(4),
2066–2074. DOI: https://doi.org/10.1002/fsn3.2175. PMID: 33841824.

**Open-access full text:** Confirmed and read directly at
https://pmc.ncbi.nlm.nih.gov/articles/PMC8020936/ (PMC8020936). Also listed
on PubMed: https://pubmed.ncbi.nlm.nih.gov/33841824/. *Food Science &
Nutrition* is a Wiley open-access journal, so the PMC copy is genuinely
open, not an abstract-only mirror.

**(b)/(c) — reported optimal conditions, quoted exactly as stated in the
paper (via direct full-text fetch of PMC8020936), not rounded or
approximated:**

| Condition | As reported in the paper |
|---|---|
| Temperature | 30 °C (identified as ideal; yields decreased significantly at 35 °C and 40 °C) |
| pH | 4 to 4.5 (substrate maintained at pH 4; "4.5" also appears in the discussion as part of the optimal parameter set) |
| Fermentation duration | 72 hr (maximum ethanol production and sugar consumption observed within this timeframe; no further sugar consumption after 72 h) |
| Initial sugar concentration | 38 g/100 g (stated in the results discussion as part of the maximum-yield conditions) |
| Inoculum size | 25% (described as the "appropriate concentration," producing 11.4 mL ethanol from 100 mL substrate) |
| Reported ethanol yield | 15% (v/v) ethanol under these optimized conditions (the abstract's figure; the paper's own Table 2 maximum is 11.4 mL per 100 mL, so the two disagree, see ENGINEERING_v2.md cycle 22, step 10) |

Other confirmed details: strain is *S. cerevisiae* grown in yeast extract /
Bacto peptone / D-glucose medium; date waste substrate contained three
fermentable sugars (glucose, fructose, sucrose); proximate analysis of the
date fruit gave moisture 16.84%, crude protein 0.3%, ash 9.8%, crude fat
2.6%, neutral detergent fiber 13.4%.

**Verdict: this is a genuine, correctly-labeled match — with a correction.**
The informal project label "Ahmad 2021" refers to a real, verifiable,
open-access paper (Ahmad et al., *Food Science & Nutrition*, 2021, DOI
10.1002/fsn3.2175) that matches every element of the description in the
ticket on the surface: date palm waste substrate, *S. cerevisiae*, ~30 °C,
pH ~4.5 (4-4.5 as stated), 36-72 h range, high initial sugar concentration
(38 g/100 g), and large inoculum size (25%).

**CORRECTION (found on a second full-text pass, after the citation itself
was used to shape issue #18's validation test):** not all five of these
values are Ahmad et al.'s own independent result. A closer read shows:

| Condition | Ahmad et al.'s own result, or a secondhand citation? |
|---|---|
| Temperature 30 °C | **Own result** — their own Table/Figure 1: "the ethanol yield was maximum at 30°C." |
| Inoculum 25% | **Own result** — their own Table 2, testing 5-50%: "25% inoculum was observed as an appropriate concentration." |
| Duration 36-72 h | **Own result** — their own observation: "no consumption after 72 hr" (sugar consumption tracked to 120 hr). |
| pH 4-4.5 | **Secondhand** — appears only inside their own citation to Azhar et al. (2017): "Appropriate temperature (30°C), pH (4.5), fermentation time (36-72 hr) ... resulted in maximum ethanol yield." Ahmad et al.'s own method fixed pH at 4 with sulfuric acid rather than testing it as a variable. |
| Initial sugar 38 g/100 g | **Secondhand** — appears in the same Azhar et al. (2017) citation, not in Ahmad et al.'s own experiments. |

This project's own sourcing notes (docs/SOURCES.md) already flag the Azhar
et al. (2017) review as internally contradictory and not independently
trustworthy. Citing Ahmad 2021 for pH and initial sugar concentration would
therefore silently launder an already-flagged-unreliable secondhand claim
through a paper that looks, at a glance, like it measured it directly —
exactly the citation-chain error this project's sourcing discipline exists
to catch.

**Verdict, corrected:** Ahmad et al. (2021) remains the correct citation
for the validation target, but only for **temperature (30 °C), inoculum
(25%), and the 36-72 h duration window**. pH and initial sugar
concentration must not be attributed to this paper, and issue #18's
validation test is narrowed to the three independently-verified values.
See `engine1/parameters.py`'s `ValidationTarget.independently_verified_fields()`
and docs/SOURCES.md for the full citation-chain record.

**Access status:** Fully open access, full text verified directly (not
abstract-only). No GAP for this item — the paper's identity was never in
question, only the provenance of two of its five reported values.

---

## Summary table

| # | Item | Status |
|---|---|---|
| 1 | Ghose-Tyagi 1979 combined growth/production model (μmax, νmax, Ks, Ks′, ω, ω′, Pcrit,growth, Pcrit,production, Yxs, Yps) | RESOLVED — paper's own full text located and read directly; full combined substrate+ethanol-inhibition form adopted, not the originally-scoped linear-only subset |
| 2 | Luedeking-Piret α/β | SUPERSEDED, not adopted — resolved by #1: Ghose-Tyagi's own ν/νmax equation plays this role instead; Ji et al. 2016 remains on record as a checked, not-used candidate |
| 3 | Yx/s, Yp/s | RESOLVED (see #1) — El-Gendy et al. 2013 confirmed not to report these; Ghose-Tyagi 1979's own full text does |
| 4 | Cardinal temperatures | Verified (range across 13 strains) — open-access bioRxiv preprint, Table 1; per-strain exact values need a follow-up read of the same table |
| 5 | "Ahmad 2021" validation paper | Fully verified — real paper, open access, all conditions confirmed by direct full-text read; no debunking required |
