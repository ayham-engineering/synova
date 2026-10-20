# SYNOVA — Engineering Cycle & Lessons Learned (continued)

This document continues the Design → Build → Test → Learn record from the
first nine cycles (data exploration and the initial Engine 2 pipeline
build), covering the work standardizing the pipeline across experiments
and deciding how to extend it.

---

## 10. Standardizing significance criteria across experiments (Experiment 4)

**Design.** Engine 2 had been validated on a single experiment (MED15)
using padj < 0.05 alone. To run it on a second, independent experiment
(exp6, a CRISPR-edited comparison) and compare results meaningfully, both
had to be filtered the same way.

**Build.** We adopted the criterion already used by a teammate's
independent DESeq2 re-run: padj < 0.05 **and** |log2FoldChange| > 1 (at
least a two-fold change), plus dropping genes with fewer than 10 total
reads across all samples. We re-applied this to both MED15 and exp6.

**Test.** Under the stricter criterion, MED15's significant gene count
dropped from 2,418 (padj-only) to 669, and its catalogue matches from 11
to 4. We verified this was the fold-change threshold at work, not a
matching failure: 17 of our 18 catalogue genes are present in the exp6
data, but only 2 pass the stricter filter. The one catalogue gene absent
from the data entirely, ASP3, is a four-copy gene cluster — reads cannot
be assigned to a single copy, so read-counting pipelines routinely drop
it. This is expected for a multi-copy gene, not a fault in our pipeline.

**Learn.** The stricter, dual-criterion filter is the correct standard —
it matches common practice and it is what let us directly compare across
experiments. The catalogue's small size (18 genes), not its ID matching,
is the limiting factor in match rate.

---

## 11. Validating direction and detecting a sign convention change

**Design.** MED15 was known to be deleted in the mutant strain. If the
pipeline and contrast direction were correct, MED15 itself should appear
as a strongly significant, negative fold-change gene in its own
experiment (lower in the mutant that lacks it).

**Build.** We looked up MED15 (also called GAL11) in the re-processed
MED15 results.

**Test.** MED15/GAL11 showed log2FoldChange = -6.58, padj about 7x10^-296
- an extremely strong, negative, and correctly signed result, confirming
the pipeline correctly detects the known perturbation. We also noticed
that several catalogue genes' signs (DAL80, MIG1, CRZ1) had flipped
relative to an earlier run. This was traced to the two DESeq2 runs using
opposite reference groups (contrast=["condition","MT","WT"] vs the
reverse) - not an error, but a reminder that fold-change sign is
meaningless without knowing which group is the reference.

**Learn.** Always verify direction against a known ground truth (a
deleted or edited gene) before interpreting sign, and always record which
group is the reference for every contrast used.

---

## 12. Cross-experiment convergence

**Design.** With two independently processed experiments (MED15 deletion,
exp6 CRISPR edit) under the same criteria, we could ask which genes
respond significantly in both - a form of internal replication that
needs no external data.

**Build.** We computed the overlap between the two significant-gene sets
and compared it to the overlap expected by chance, given the size of each
set and the number of genes testable in both.

**Test.** 83 genes were significant in both experiments, against 41.8
expected by chance - a 1.99x enrichment. This is a real, moderate signal,
not noise. Breaking the 83 down further: 52 (63%) changed in the same
direction in both experiments (a generic, shared stress-response
component), while 31 (37%) changed in opposite directions - including
ENA1, the only gene supported by both experiments *and* the literature
catalogue.

**Learn.** Convergence is a legitimate, data-generated form of evidence
distinct from literature matching, and it can decompose into "generic
stress response" versus "perturbation-specific response," which is
itself biologically informative. Before trusting the opposite-direction
result for ENA1 as real, we tested whether it indicated a contrast-
direction bug: if it were a bug, most of the 83 shared genes would
disagree in direction. Only 37% did, consistent with genuine
perturbation-specific biology rather than an error.

---

## 13. The literature catalogue is too small to be the primary evidence layer

**Design.** The catalogue was originally intended as Engine 2's central
prioritisation mechanism.

**Build/Test.** With only 18 genes against roughly 6,000 in the genome,
most candidates are marked "not in catalogue" - which means "not
checked," not "unstudied." The catalogue's composition was also the
accidental union of three papers we happened to read, not a
systematically searched set.

**Learn.** We restructured Engine 2 into layers rather than treating the
catalogue as the backbone (see ARCHITECTURE.md). The catalogue remains
valuable as a small, hand-verified, high-confidence layer, but broad
coverage now comes from SGD's Gene Ontology annotations, matched against
a deliberately chosen and cited set of GO terms (ethanol metabolism, heat
response, hexose transport/metabolism, osmotic stress) rather than a
fixed gene list. We explicitly rejected using an AI model to "reason"
about which genes are relevant from retrieved annotations - GO terms and
phenotype records do not encode an ethanol-effect measurement, and asking
a model to infer one would produce plausible-sounding but ungrounded
output. Any AI use in this layer is limited to summarising real,
retrieved annotation text, never judging relevance from nothing.

---

## 14. Positioning yeast-GEM: prediction belongs in Engine 1, not Engine 2

**Design.** We considered adding a genome-scale metabolic model
(yeast-GEM, a community-curated, continuously validated reconstruction of
S. cerevisiae metabolism) as a further Engine 2 layer.

**Test.** Every existing Engine 2 output traces to *measured* data - a
real DESeq2 result from a real experiment. A metabolic model's output is
a *simulation*: a predicted consequence of a gene knockout, computed from
stoichiometry, requiring no expression data at all.

**Learn.** Mixing measured and simulated evidence in one engine would
blur the measured-versus-predicted distinction this project has relied
on throughout. Yeast-GEM belongs in Engine 1 (prediction), as a
genotype-side counterpart to the mechanistic yield model's
conditions-side prediction. The two engines compose naturally: Engine 2
discovers candidate genes from real data; Engine 1's yeast-GEM layer can
then simulate the predicted metabolic consequence of editing a specific
candidate. See ARCHITECTURE.md for the three ways this will be used.

---

## 15. Sourcing Engine 1's kinetic parameters surfaced more gaps than numbers

**Design.** Issue #13 asked for the complete, cited parameter set behind
the Ghose-Tyagi yield model - every value read from a primary source's
full-text table, never an abstract, with the date-waste validation
target's citation verified rather than trusted from the informal "Ahmad
2021" label used in conversation.

**Build/Test.** A literature search (recorded in full in
`docs/research/engine1-kinetic-parameters-sourcing.md`) confirmed the
Ghose & Tyagi (1979) model form and citation are real, but every source
checked for the actual mu_max/Ks/P_crit numbers - the publisher, a DOE
full-text mirror, an Academia.edu upload, a citing review - served only
an abstract or was login-gated. The same held for a molasses/date-syrup
Luedeking-Piret fit and for Yx/s and Yp/s: real open-access papers on
adjacent substrates were found and read in full, but none reported the
needed coefficients in the form this project needs. Cardinal
temperatures were verified from an open-access preprint, but only as a
range across 13 industrial strains, not a single fitted triple. The
"Ahmad 2021" label, however, checked out completely: Ahmad et al. (2021),
*Food Science & Nutrition* 9(4):2066-2074, matches the informally-recalled
description on every point, open access, full text read directly.

**Learn.** `engine1/parameters.py` now holds ten Ghose-Tyagi/cardinal-
temperature parameters as inspectable data: three verified (the cardinal
temperatures, as a range) and seven explicit gaps, each naming exactly
what was searched and where it failed, per this project's rule against
filling a gap with a plausible-looking number. The validation target's
paper identity was confirmed correct at the time (see cycle 16 for a
correction found on a second read). The core kinetic constants
(mu_max, Ks, P_crit, alpha, beta, Yxs, Yps) remain unsourced pending
institutional journal access - the solver and optimizer this parameter
set will feed (later issues) cannot be built against invented numbers, so
that work stays blocked on someone with library access pulling the actual
tables.

---

## 16. Two of Ahmad 2021's five reported optimum values were Azhar 2017's, not its own

**Design.** Cycle 15 confirmed the "Ahmad 2021" validation-target label
named a real paper matching the date-waste optimum description on all
five conditions (temperature, pH, duration, initial sugar, inoculum) and
treated it as fully verified. Before issue #18's validation test could be
built on it, a second, closer full-text read was done specifically to
check whether each of the five values was Ahmad et al.'s own
experimental result, rather than only checking that the paper existed
and matched on the surface.

**Build/Test.** The second read found the paper independently tested and
reports its own optimum for only three of the five conditions:
temperature (30 °C, their own Table/Figure 1), inoculum size (25%, their
own Table 2 spanning 5-50%), and the 36-72 h active fermentation window
(their own sugar-consumption observation). The other two - pH (4-4.5)
and initial sugar concentration (38 g/100 g) - appear in the paper only
inside its own citation to Azhar et al. (2017): "Appropriate temperature
(30°C), pH (4.5), fermentation time (36-72 hr) ... sugar concentration
(38 g/100 g), and inoculum size (25%) resulted in maximum ethanol yield."
Ahmad et al.'s own method fixed pH at 4 with sulfuric acid rather than
testing it as a variable, and never independently measured sugar
concentration as an optimum either. Azhar et al. 2017 has never been read
by this project. (An earlier version of this entry said project notes
flagged it as internally contradictory; no such note exists in the repo,
and that was withdrawn on 2026-10-08, issue #44.) Citing Ahmad 2021 for pH
and sugar would have silently passed an unread secondhand claim through a
paper that looks, at a glance, like it measured it directly.

**Learn.** Verifying that a citation names a real, matching paper is not
the same as verifying that *every value attributed to it* is that
paper's own result - a citation can be genuine and still carry a
secondhand claim inside it. `engine1/parameters.py`'s
`ValidationTarget` now carries a per-field
`*_independently_verified` flag and an `independently_verified_fields()`
method; issue #18's validation test must be narrowed to the three
primary fields (temperature, inoculum, duration) and must not cite Ahmad
2021 for pH or initial sugar concentration. `docs/SOURCES.md` records
Azhar et al. 2017 as a flagged-unreliable source specifically so this
citation chain isn't silently re-walked later. This is the same
discipline that caught the catalogue's Tsegaye-2024-via-Varize/Divate/
Wang-2015/Tao-2012 chain (docs/SOURCES.md) - a review or a paper's own
citation of another paper is never a substitute for reading that other
paper directly.

---

## 17. Ghose & Tyagi's full text resolves seven of the ten kinetic gaps - and changes the model form

**Design.** Cycle 15 left `mu_max`, `Ks`, `P_crit`, `alpha`, `beta`,
`Yxs` and `Yps` as explicit gaps: the Ghose & Tyagi (1979) citation and
model form were confirmed real, but every source checked for the actual
numbers served only an abstract or was login-gated, and no verified
Luedeking-Piret or yield-coefficient source was found on an adjacent
substrate either. A later pass located and read the paper's own full
text directly, including its final numerical parameter summary - the
first primary-source read of this paper in the project, rather than a
secondhand citation or an abstract.

**Build/Test.** The full text turned out to describe a richer model than
the linear-ethanol-inhibition-only form this project had scoped: eqs.
8-9 combine an Andrews/Haldane substrate-inhibition term with linear
ethanol inhibition, applied separately to growth (mu_max, Ks, omega,
P_crit_growth) and to ethanol production (v_max, Ks_prime, omega_prime,
P_crit_production) - and the paper reports Yxs and Yps directly too, in
the same table. This meant two decisions rather than a plain fill-in:
whether to adopt the full combined form or continue with the originally-
scoped linear-only subset, and what to do with the now-superseded
Luedeking-Piret alpha/beta search, since Ghose-Tyagi's own ethanol-
production rate equation plays that role instead. The full combined form
was chosen (confirmed with the team) specifically because the
substrate-inhibition term is what lets the model represent a
fermentation stalling before the sugar is used up - the stuck-
fermentation concern raised in Round 1 that a linear-ethanol-only model
cannot express at all.

**Learn.** `engine1/parameters.py` now holds ten parameters as verified,
cited data rather than seven gaps plus three cardinal-temperature
ranges: eight fitted Ghose-Tyagi values (mu_max, v_max, Ks, Ks_prime,
omega, omega_prime, P_crit_growth, P_crit_production) plus Yxs and Yps,
all read from one primary source, alongside the three cardinal-
temperature parameters already verified in cycle 15. `alpha`/`beta` are
removed from the parameter set entirely rather than left as a
now-pointless open gap - Ji et al. (2016), the one candidate found for
them, is kept in `docs/SOURCES.md` as a checked-and-not-used record, the
same discipline cycle 16 established for a citation that turns out not
to be the right one. Every new parameter still carries the standing
strain/substrate-mismatch caveat (NRRL-Y-132 on bagasse hydrolysate,
neither this project's chosen strain nor its substrate; see the
[target application](CONTEXT.md)) -
resolving a numeric gap does not resolve the mismatch the parameter set
was always going to carry. `docs/research/engine1-kinetic-parameters-
sourcing.md` #1-#3 and `docs/SOURCES.md` are both updated to mark the
gap RESOLVED and SUPERSEDED respectively rather than rewritten in place,
so the record of what was searched before the full text was found is
not lost.

---

## 18. Verifying the Trivellin/Robustness_Trade-offs dataset before building strain ranking on it

**Design.** `docs/SOURCES.md` had flagged the Trivellin et al.
Robustness_Trade-offs dataset (24-strain, 29-condition yeast phenotype
data, companion to *Life Science Alliance* 2023 (online 2023-10-30; vol. 7(1), 2024 issue), e202302215) as a
candidate source for an Engine 1 strain-ranking feature, with four
checks identified but not yet run. Before building anything on it, the
repo (github.com/cectri/Robustness_Trade-offs) was cloned and its
`processed_data/*_phenotype.csv` files (2,088 rows, 24 strains) checked
directly against the paper's own reported values, rather than trusting
the dataset on the strength of the citation alone.

**Build/Test.** Three of four checks passed cleanly: PE2's mean ethanol
yield came out at 2.4-2.5x the all-strain average, matching the paper's
"more than double"; applying the QC filter documented in the repo's own
`scripts/Preprocessing.Rmd` (`Yx<=0.61`, `Yp<=0.61`, `CDW<=39.65` -
theoretical max 0.51 g/g plus a 0.1 margin) took the row count from
2,088 to exactly 2,059, matching the paper's stated correlation-analysis
count precisely; and loading the raw files reproduced the repo's own
pre-run `Preprocessing.html` output (`Rows: 2088 Columns: 13`) exactly.
The fourth check surfaced something that looked like a red flag before
it was explained: raw `processed_data/*.csv` contains ethanol yields up
to 2.41 g/g, well above the theoretical maximum. This was not a wrong
column or wrong file - it is deliberately pre-filter output of an
earlier script, and the same repo's `Preprocessing.Rmd` documents the
exact filter that removes these values before analysis. The one thing
that didn't resolve exactly was the paper's "~10,295 total phenotypic
data points" figure: melting the 5 core phenotypes over the 2,088-row
table gives 10,433, about 1.3% off, and the precise additional exclusion
rule the paper used was not identified.

**Learn.** A dataset surfacing implausible values on first inspection is
not automatically disqualifying - the repo's own preprocessing script
was the source of truth for what filter to apply, and checking it before
concluding "wrong column" avoided a false negative. `docs/SOURCES.md`'s
Trivellin entry is updated from "considered, not yet verified or used"
to "verified, 3 of 4 checks pass" with the QC filter now stated as a
hard requirement for any future use: `processed_data/*.csv` must never
be read unfiltered. The 10,295-vs-10,433 gap is left as an open minor
discrepancy rather than papered over, since it wasn't resolved to an
exact match. This dataset remains verified-but-not-yet-integrated -
nothing in this project depends on it yet, consistent with this
project's standing rule (established in cycles 16-17's sourcing
discipline) that verification is a precondition for use, not a
formality to complete after the fact.

Resolved 2026-10-08: see docs/SOURCES.md Trivellin check 4.

---

## 19. The Ghose-Tyagi parameter set does not recover the published date-waste optimum

**Design.** Issue #18 asked for a test checking the grid sweep's ranking
against the one independent published result for date-palm-waste
fermentation - Ahmad et al. (2021), narrowed by issue #13 to its three
independently-verified fields (temperature 30 C, inoculum 25%, 36-72 h
duration). The rule going in, stated on the issue itself, was that this
test must not be made to pass by tuning a kinetic parameter: a mismatch
is a finding to record, not a number to adjust.

**Build/Test.** `tests/engine1/test_date_waste_validation.py` sweeps
temperature (25-35 C, spanning the cited Topt range and the published
30 C) and inoculum (5-50%, the full enforced bound) at both ends of the
published 36-72 h window, holding sugar fixed since it is not an
independently-verified field of this target. The model's own top-ranked
condition does not land near the published optimum: over the full
cited cardinal-temperature range (1-41 C) the ranking peaks around 7-9 C
at maximum inoculum, not 30 C; even restricted to the cited Topt range
(29-35 C) alone, titer is nearly flat across the full 5-50% inoculum
span (differences under 0.02 g/L) rather than favouring 25%. The batch
model's final titer converges to a sugar-limited asymptote largely
independent of temperature (within Topt) and inoculum size given the
paper's own fermentation horizon - inoculum size mostly changes *how
fast* that asymptote is reached, not its value, so a titer-ranked search
cannot reproduce a published inoculum optimum this model has no
mechanism to express.

**Learn.** This is a real gap in the parameter set, not a test bug: the
Ghose-Tyagi parameters (bagasse hydrolysate, NRRL-Y-132) already carried
a standing strain/substrate-mismatch caveat against this project's own
substrate (cycles 15-17), and this is the first direct behavioural
evidence of that mismatch actually biting. This is a check on the
[target application](CONTEXT.md), not a test against the team's own
fermentation. The test is kept
in the suite marked `xfail(strict=True)` rather than deleted or loosened
to a tolerance wide enough to pass - `strict=True` means an unexpected
pass becomes a failure in its own right, so a future parameter change
that flips this test green is caught and must be justified by a primary
source, not read as quiet success. No parameter in `engine1/parameters.py`
was changed to chase this result.

---

## 20. Rebuilding Engine 1 on a temperature-dependent source: the reproduction gate fails (2026-10-08)

**Design.** Cycle 19 left the validation check failing. A diagnosis on
2026-10-08 found the cause is structural: in `engine1/kinetics.py`
temperature scales only the growth rate, the ethanol production rate has
no temperature term, and every gram of biomass costs 1/Yxs of sugar, so a
titer ranking favours the coldest temperature that still finishes. Varying
each of the 13 parameters and the seed-culture density by ±20% one at a
time never moved the top-ranked temperature off the coldest grid edge
(25 C) except when T_opt or T_max was squeezed down by 20%. The plan was
to rebuild Engine 1 on one reference strain whose parameters all come from
one batch study read in full, with a temperature-dependent production or
death term - gated: before any model code, simulate the paper's own
experiments from its printed values, and stop if a core value (initial
biomass, production-rate constant, yield) cannot be resolved from the
paper itself.

**Build/Test - source search** (time-boxed, read-only; full text only):

| Candidate | Why it was not used |
|---|---|
| Coleman, Fish & Block 2007, Appl Environ Microbiol 73(18):5875, doi:10.1128/AEM.00670-07 (PMC2074923) | Readable; best available. One strain (Premier Cuvee), batch, 11-35 C, 265-300 g/L sugar, temperature-dependent growth, sugar use and death (Table A2). But wine must, nitrogen-limited, inoculum not stated. Taken to the reproduction check. |
| Rivera et al. 2017, Biochem Eng J 119:42, doi:10.1016/j.bej.2016.12.002 (very-high-gravity sugarcane, temperature) | Full text not reachable this session (publisher paywall; repository copies blocked or missing). |
| Souza et al. 2018, Bioengineering 5:34 (PMC6027194) | Readable, but its Arrhenius parameters come from Nanba et al. 1987, which is abstract-only; no sugar balance. |
| Atala et al. 2001; Amillastre et al. 2012; Phisalaphong et al. 2006; an MDPI Mathematics 2025 paper | Abstract or citation only, or the publisher refused access; Amillastre is fed-batch. |

**Build/Test - reproduction check on Coleman 2007.** Equations 1-8 were
read from the paper's equation images and simulated with the Table A2
regressions (natural log; checked against the paper's own example,
mu_max of about 0.05 h^-1 at 11 C). Targets were seven runs read **by
eye** from the paper's 400-pixel Figs. 6 and 7 - a screening result, not a
digitisation; a WebPlotDigitizer digitisation with committed calibration
was planned for the full check and was not done because the gate failed
first. Criterion fixed before running: the class (reaches 4 g/L, or
plateaus above it) matches and the time to 4 g/L or the plateau is within
20%.

| Table A2 value | Printed | Finding | Verdict |
|---|---|---|---|
| ln k'_d, a1 | -1.08x10^-3 (outside its own 90% credible region, -1.94x10^-1 to -3.30x10^-2) | -1.08x10^-1 matches the text's "13 times" rise and 7/7 runs; printed value 0/7 | Resolved to -1.08x10^-1 |
| ln Y_X/N, a1 | -3.61 (credible region about -4x10^-3) | -3.61x10^-3 per mg N/L matches Fig. 4's "about two times"; reproduction also needed nitrogen use scaled x1000, a unit convention the paper does not state | Resolved, unit convention inferred |
| ln beta_max, a0 | -2.30 (outside its credible region, -3.22 to -2.74) | Printed value 0/7. -2.98 (credible-region midpoint) gives 7/7, -2.74 gives 1/7; the paper does not determine a value, and choosing one by fit would be calibration by us | **Unresolved** |
| Initial active biomass X_A(0) | not stated anywhere in the text | 0.05-0.1 g/L gives 7/7, 0.2 gives 6/7, 0.5 gives 2/7 (read from Fig. 7 at t = 0) | **Unresolved** |
| Y_E/S | ln = -0.598, i.e. 0.55 g/g | The paper's own Fig. 7 model curve uses about this (about 80 g/L ethanol from about 148 g/L sugar at 35 C), but it exceeds the 0.511 g/g stoichiometric maximum | Reproduces, physically impossible |

Two of the three core values are unresolved and the yield is impossible
as printed, so the gate fails: no rebuild. An email listing the four
table values and the missing initial biomass was sent to the
corresponding author on [DATE - to be filled].

A further mismatch: the paper quotes the wine-industry definition
"sluggish" = sugar use takes longer than 7 to 10 days (its ref. 5), yet its
own "normal" mid-temperature runs take longer than that (about 250 h to
4 g/L at 25 C, read from Fig. 6). That definition cannot be carried over
unexamined even within its own source.

The feedstock search for date-variety sugar presets also found no usable
table: Jbara et al. 2024 (Nabatia 12(2), five Iraqi varieties) gives
sugars with no unit, basis or split; Siddeeg et al. 2019 (J Food Sci
Technol, Sukkari) gives glucose, fructose and sucrose summing to 102.5
g/100 g dry weight against 78.32 g/100 g total carbohydrate in its own
Table 1; Ali and El-Anany 2025 (Front Nutr) is a review.

**Learn.** A model form being right is not enough: the paper's printed
numbers must reproduce the paper's own results before they are code. Two
table entries here are internally inconsistent, one cannot be recovered
at all, and the inoculum is never stated - each would have become a
silently wrong default had the model been typed straight from Table A2.
Engine 1 stays as built, with its validation failure and its three
unsourced modelling choices now stated on the page before any run
(issue #43). The rebuild is future work, gated the same way.

---

## 21. Pre-registration: temperature-dependent production and death terms (2026-10-09)

Superseded on 2026-10-18 before any run; replaced by the Engine 1 rebuild starting at cycle 22.

Written before any validation run. No model code has changed. The Ahmad
et al. (2021) check has not been re-run for this cycle.

**Source search (step 1, read-only).** Gate: (a) open access, (b) every
new parameter has a table value, (c) one reported fit or time course
reproduces within 10% from the source's own numbers (scratch script, not
the app). Full text only; publisher pages were read through Europe PMC,
Unpaywall and Crossref.

| Candidate | Open access | Data | Verdict |
|---|---|---|---|
| Phisalaphong, Srirattana & Tanthapanichakoon 2006, Biochem Eng J 28(1):36-43, doi:10.1016/j.bej.2005.08.039 | **No** (Unpaywall: closed; Elsevier TDM licence only) | S. cerevisiae M30, cane molasses, 30-42 C (30, 33, 35, 38, 42 C per the Souza 2018 citation). Arrhenius fits for growth, production and death rates (third-hand: activation energies only, no tables seen). | **Fails (a).** Tables not read; (b) and (c) untested. |
| Srirattana 2002 Chulalongkorn M.Eng thesis, doi:10.58837/chula.the.2002.1562 (same data as above) | Metadata public; file download needs a login | not read | **Fails (a)** as far as could be verified. |
| Souza et al. 2018, Bioengineering 5:34, PMC6027194 (CC BY) | Yes | Nanba-form model (growth `mu0`, non-growth production `beta0`, deactivation `k'`, `k''`), all four Arrhenius per Table 1 (A, E); simulated 20-40 C; inputs from Nanba et al. 1987 (HUT 7170, corn). | **Fails (b)/(c).** Equations 1-6 are images, not text; initial biomass and sugar for Table 3 are not stated; Table 3 gives ethanol 145.8 g/L at 20 C, ahead of what the stoichiometric yield allows from its inputs unless sugar is above ~285 g/L, which is not stated. Parameters are second-hand from Nanba 1987 (abstract only). Not run. |
| Coleman, Fish & Block 2007 (PMC2074923) | Yes | See cycle 20 | **Fails (c)** in cycle 20: two unresolved core values, one impossible yield. |
| Nolasco-Hipolito et al. 2023, J Appl Res Technol 21(5), doi:10.22201/icat.24486736e.2023.21.5.1997 (CC BY-NC-ND per page) | Yes | CSI-1, molasses 100 g/L, 30/33/35/37 C, time courses (Tables 2-6) | **Fails (b).** Data only, no kinetic parameters (Table 7 is fit indices); range 30-37 C. Usable later as a time-course comparison set, not a parameter source. |
| "Effects of pH and temperature on growth and glycerol production kinetics of two indigenous wine strains of S. cerevisiae from Turkey", PMC3768410 (CC BY-NC) | Yes | Table 2: glycerol Pm, Xm, Yp/s at 20-35 C | **Fails (b).** Glycerol, not ethanol. |
| Silva et al. 2024, Biotechnol Bioeng, doi:10.1002/bit.28771 (Pmax vs T and initial substrate) | "Bronze" (free to read, no licence) per Unpaywall | closest in purpose to our Pmax need | **Not verified.** PDF returned 403; tables not read. Bronze is not a reuse licence. |
| Rivera et al. 2006 Process Biochem 41:1682 (5 T, 28-40 C); Rivera et al. 2017 Biochem Eng J 119:42 | No / not reachable | | **Fails (a).** |
| MDPI Mathematics 13(9):1373 (2025) | Yes (MDPI) | 12-25 C, industrial strains | Page returned 403; range does not span 25-40 C in any case. Not read. |

**Result: no source passes the gate.** Nothing in this cycle may be turned
into code. Nothing was invented: no value above is a model default.

**Proposed model change (not yet adoptable).** Give the ethanol production
rate a temperature term and add a temperature- and ethanol-dependent
death term, both Arrhenius, in the Nanba / Phisalaphong structure, because
the cycle-20 diagnosis found production has no temperature term and
titer therefore ranks the coldest temperature highest. It becomes
adoptable only when a source passes the gate above. The cheapest routes to
one: (1) the full text of Phisalaphong 2006 or Silva 2024 through an
institutional or interlibrary-loan copy, with the licence checked;
(2) a reply from the Coleman 2007 corresponding author (cycle 20); (3) the
team's own wet-lab data at 3+ temperatures, which would be the only source
that is not second-hand.

**Pass criterion against Ahmad 2021 (fixed now).** As specified: the
top-ranked condition lies within +/-2.5 C of 30 C (27.5-32.5 C) and within
+/-5 points of 25% inoculum (20-30%), on the same sweep as the cycle 19
test (`tests/engine1/test_date_waste_validation.py`; titer ranking; sugar
held fixed). One addition, with its reason: a ranking whose titer is flat
across inoculum (spread under 1% of the maximum) counts as **fail** for the
inoculum clause, not pass. Cycle 19 found exactly this flatness, and a
flat ranking would otherwise pass or fail by tie-breaking order. The
criterion is not to be changed after seeing a run.

**Ahmad 2021 is not an independent test.** It was used to diagnose the
failure (cycles 19 and 20), so a model change motivated by it and then
scored against it can only show that the change removes the diagnosed
defect, not that the model predicts. In addition, what "25% inoculum"
means (v/v? of what volume?) is not defined in the paper's text as found
by search; this must be read from the full text before the run.

**Other validation data (leads, not verified; none read in full this
cycle).** (i) Nolasco-Hipolito 2023, Tables 2-6: 30/33/35/37 C time
courses for biomass, sugars and ethanol; read, but molasses and CSI-1, and
it is the only one confirmed open and numeric. (ii) A date-juice study in
the Ouargla repository (Ghares and Deglet Noor; reported optimum about 65 h,
2 g/L yeast, 32 C, pH 4.5): open status and the data tables unchecked.
(iii) Low-grade Iraqi dates, IJCPE 2019 (90 g/L sugar, 1% inoculum, 52 h,
pH 5): unchecked. (iv) Date palm sap, strain X19G2: open status unclear.
Leads (ii)-(iv) have a different inoculum definition from Ahmad and
need reading before any can be called independent.

**Learn.** Every route to a temperature-dependent ethanol kinetic set that
could be reached this session is either closed, image-only, or
incomplete. The rebuild stays gated; the gap is a data-access problem, not a
modelling one.

---

## 22. Rebuilding Engine 1 on the batch kinetics model (opened 2026-10-19)

**Design.** Cycles 19 and 20 left Engine 1 failing its only external check
for a structural reason, and the rebuild attempted in cycle 20 stopped at
its reproduction gate. The draft pre-registration in cycle 21 found no
source that passed its gate and was superseded before any run. An
independent review of the team's browser prototype (synova-v7) and of this
repository, carried out on 2026-10-18, found that the prototype already
holds what the old engine lacks: a mass-balance guard that refuses and never
clips, a refusal to name a best condition when the objective is flat, and
seeded uncertainty bands. The review also found weaknesses the rebuild must
not inherit, and its findings are treated as inputs that the team re-checks
against the primary source before relying on them. The decision, with its
alternatives, is recorded in
[ADR-0008](adr/0008-replace-engine-1-with-the-batch-kinetics-model.md).

This cycle covers the whole rebuild, and each step appends its own build,
test and learn record below. The first step retires the old engine and puts
an honest page in its place, so that nothing the project has shown to be
unreliable can reach a visitor while the replacement is built. Every check
against the outside world is written down, with its levels and pass
criterion, before it is run.

**Build/Test, step 1: retiring the old engine (2026-10-19).**

*The move.* The old engine's code moved from `engine1/` to `legacy/engine1/`
and its tests from `tests/engine1/` to `tests/legacy/engine1/`, with
`git mv` so the history follows. The shell no longer mounts it and a test
confirms that no product code imports it. A diff of every module against its
original, ignoring the package name, shows the move is pure: the only changes
are the import paths and two lines in the app that find the repository root,
which sits one directory higher than before. Nothing in the old engine was
edited to make a test pass.

*The replacement page.* `engine1/` is now a new package that serves one
page. The page makes no prediction, explains why the earlier version was
retired, and shows the retired engine's recorded mass-accounting shortfall.
The figures on the page are read from a recorded file, and a test re-derives
that file from the retired engine, so a number on the page cannot drift from
the measurement. The landing page's Engine 1 card lost its sparkline, which
had drawn the retired engine's output, and now says that no prediction is
shown yet.

*Tests.* The old engine's tests ran against the shell's HTTP surface, which no
longer serves it, so they now run against a test-only stand-in mount that
serves the retired app at the same path with the same static files. Their
requests and assertions are unchanged. All 83 of those tests moved (the old
engine's own tests and the shell test that drove its form, counted before the
move), and 81 pass while the same 2 strict expected failures remain. The old
page's visual and
motion tests moved to their own file against the same stand-in. Their six
reference images were renamed with a `legacy-` prefix and not regenerated,
and they still pass, which shows the retired page renders as it did inside
the shell. New tests cover the holding page (15), the characterisation of the
old engine's mass accounting (3), and the rule that no product code imports
the retired engine. Corrupting one recorded figure makes two of the three
characterisation tests fail, so they would catch drift. The full suite is
466 passed and 2 expected failures, against 443 and 2 before this step, and
mypy is clean over 86 files.

*Reference images.* Four references changed, each for a stated reason. The
landing page is 107 px shorter at 1280 px wide (1776 to 1669 px) and 90 px
shorter at 360 px (3468 to 3378 px), because the Engine 1 card lost its
figure and the three cards share one row height. Everything above the card
row is pixel-identical to the old reference, and the template diff touches
only the Engine 1 card. The part of the page below the card row differs by
about 1.6% of its pixels at 1280 px wide and 0.1% at 360 px wide. A
side-by-side look at that region showed the same text and rules about one
pixel apart, so the difference is most likely a sub-pixel position shift from
the card row's new height and not changed content, and no whole-pixel offset
makes the 1280 px image match exactly. The Engine 1 page has two new references at 1280 and 360 px
wide, because no page of that content existed before. Every other reference,
including Engine 2, Strain comparison and the error page, was left untouched
and passes.

*A defect found on the way.* The first version of the holding page scrolled
sideways by 200 px at 360 px wide, which the visual suite forbids. The cause
was a two-column list layout built for short labels, in which the long
sentence-length terms made the first column enormous. The page now uses plain
headings and paragraphs, and the overflow is gone.

*Cold-reader checks.* The page's visible text was given to a fresh agent that
had seen no code and was told to use no tools, and then again, after the
fixes, to a second fresh agent. The first pass, together with the author's own
read-through, found terms used without explanation (batch, glycerol,
kinetics, refuse, SYNOVA), a warning with no action, a cited yield whose
source was not named, "measured" used for a computed model output, no way to
tell what the cited study's conditions were, and a sentence that used a colon
where a connector belonged. All of these were fixed. The second
pass found that the mass and carbon figures were mixed in one explanation,
that the yield paragraph did not say it came from the same check, that 30 °C
from a single study could be read as proof, that "independent" was
unexplained, that a promise about unbuilt software was too firm, that "not
affected" could be read as "validated", and that the landing card spoke in
the present tense about predictions that do not exist. These were also fixed.
Three findings were not fixed in this step. The page does not define what
"predicted evidence" means, because the shared label component that will
carry that explanation is built in a later step. The pointers to the
engineering log remain, because judges can open it even though a visitor
cannot. And the landing page as a whole, which this step did not rewrite,
draws many findings of its own: SYNOVA and "dry-lab software" are never
explained, RNA-seq counts, DESeq2 results and "candidate gene" are
unexplained, the 2,059 row count is not explained against 24 strains by 29
conditions, the headline "Every number says where it came from" is not borne
out on the page itself, and the page never says what problem the project
addresses. These are open, and the whole-site check that closes this cycle
resolves or records each one.

*Historical records.* The earlier cycles, ADR-0004 and the older specs keep
the vocabulary they were written in, with dated notes pointing to the new
terms. Two glossary entries, Lumped total sugar and Cited measurement range,
describe the retired engine's design and have not yet been checked against
the new model. They are reviewed when its parameters are sourced.

**Learn, step 1: the old engine did not close its mass balance.** The review
reported that the old engine accounts for far less than the sugar it
consumes. The team reproduced that before relying on it, using the old
engine's own solver and defaults, with 120 g/L of sugar, 0.5 g/L of starting
yeast and 72 hours. These conditions are the team's choice for the check and
come from no paper. "Accounted for" means the yeast made, plus the ethanol,
plus the carbon dioxide made alongside that ethanol (0.955 g per g of
ethanol), as a share of the sugar consumed.

| Temperature (°C) | Finished | Ethanol (g/L) | Yeast made (g/L) | Ethanol yield (g/g) | Sugar's mass accounted for |
|---|---|---|---|---|---|
| 20 | yes | 34.36 | 4.22 | 0.286 | 59.5% |
| 25 | yes | 27.96 | 5.45 | 0.233 | 50.1% |
| 30 | yes | 24.45 | 6.12 | 0.204 | 44.9% |
| 35 | yes | 25.38 | 5.94 | 0.212 | 46.3% |
| 40 | no (49.2 g/L of sugar left) | 33.27 | 0.00 | 0.470 | 91.9% |

Where the fermentation finishes, the old engine accounts for 45 to 60% of
the sugar, and its ethanol yield of 0.20 to 0.29 g/g sits well below the 0.47
g/g it cites and the 0.511 g/g chemical maximum. The yields agree with the
review's to three decimal places and the accounted-for shares to the two
decimals the review gave, although the review integrated with tighter
tolerances than the engine's own defaults. At 40 °C growth stops, no yeast is made,
the batch stalls with sugar left over, and the yield equals the cited 0.47
g/g exactly, which shows the shortfall comes entirely from the growth term.

The mechanism is visible in the equations. The old engine charges 1/Yxs, about
11 g of sugar, for every gram of yeast made. At 30 °C the 6.12 g/L of new
yeast therefore consumes 68.0 g/L of sugar (57% of the 120 g/L), and the
remaining 52.0 g/L is charged to ethanol production. The yeast itself holds
only 6.12 g/L of that mass. The other 61.9 g/L of growth-associated sugar
appears as nothing, because in a real culture it is largely fermented to
ethanol, carbon dioxide and glycerol, while the old engine makes ethanol only
through its production term. A further 4.2 g/L is lost because the cited
yield of 0.47 g/g is below the 0.511 g/g maximum. The old engine has no state
for the missing mass and no check that would notice it, which is the check
the new engine adds first.

Two limits belong with the finding. Glycerol is not modelled by the old
engine, so it cannot be counted, but real fermentations make only a few
percent of their carbon into glycerol, far too little to explain a shortfall
of 40 to 55%. And these are outputs of a model under conditions the team
chose, not measurements of a real fermentation. The finding is recorded as
data in `engine1/retirement_findings.json`, generated by
`python -m legacy.measure_closure`, and a characterisation test fails if the
retired engine stops reproducing it. That test describes the old engine and
is never used to judge the new one.


**Build/Test, step 3: the batch kinetics tracer (2026-10-19).**

*The port.* The prototype's kinetics, parameters, temperature model and simulation were ported to `engine1/`, each file
headed "ported from synova-v7, the team's browser prototype" and crediting iGEM Team Al-Nahrain-IRAQ 2026. The values
stay in two data files with their sources.

*The solver.* `scipy.integrate.solve_ivp` with Radau (implicit, rtol 1e-8, atol 1e-10). The equations are stiff where the
uptake term switches from saturated to sugar-limited as the sugar runs out, which an implicit method handles without
tiny steps, and Radau is the method the reference output was made with. Radau meets the parity tolerances, so no other
method was tried.

*Port fidelity, not validation.* `tests/engine1/test_port_fidelity.py` compares seven series at all 289 points of the
prototype's 72 h reference (S0 100 g/L, X0 0.1 g/L) with a tolerance of 1e-5 absolute per point, and the mass accounting
(sugar that left against the uptake integral) with 1e-6 relative. The tolerances are the ones the test's header states, and
they have not been loosened. The reference is the team's own earlier model output, registered with its checksum in
`tests/engine1/fixtures/PROVENANCE.json`. Passing shows the copy is faithful and says nothing about whether the model
matches a real fermentation.

*Guards.* The simulate seam refuses, with full-sentence reasons, an ethanol yield above the Gay-Lussac limit (0.5114 g/g),
yields whose biomass, ethanol, glycerol and accompanying CO2 exceed 1 g per g of sugar, and inputs that cannot describe a
batch. Nothing is clipped or rescaled. One consequence is worth knowing: with any biomass yield above zero the mass-balance
guard binds before the Gay-Lussac limit, because ethanol plus its CO2 already use all the sugar at the limit. A refusal's
field is mapped to the form field, so the reason shows beside the input (an earlier version left it unattached, and four
page tests caught that).

*Shared components.* `components.py` holds the three result labels, four provenance tags and the glossary lookup, and
`shell/static/terms.js` shows a definition on hover, tap and keyboard focus. Definitions come from the first paragraph of
each term's entry in `docs/CONTEXT.md`, so they have one owner. The page tests drive them over HTTP.

*Cold-reader check.* The page's visible text went to a fresh agent that had seen no code. It listed, and we fixed: internal
names in definitions (a file name and "rule failure" in the modelling-choice definition, and the date-waste check in the
validation definition), "titre" and a spelling note, a source line that attached the wrong paper's DOI to the curve form,
a "check below" with no location, a bare "-" as a unit, the unexplained word "inoculum", and a wall of technical source
notes (shown now under "Technical note from the source"). It also listed things we did not change: the many
specialist terms inside those source notes (for example chemostat, retentostat, pFBA) are kept verbatim from the sources,
and the standalone-mode banner shows a server command. Outputs that follow from several kinds of input carry one tag for
each, which a reader may find heavy.

*Second cold-reader check.* The page as it stood after those fixes went to a second fresh agent. What it listed that was new, and what was done: a definition that said every value is cited while the table marks several as modelling choices (now says most are cited and the few that no source gives are marked); "kinetics" and "broth" unexplained (both reworded); "request" and "server" wording on the run-length limit (reworded, also in the refusal sentence); 21 table points against 289 checked points (the checking paragraph now says why); result tags read as if the result were measured (the table now says every number in it is predicted and a tag shows what it rests on); a sentence about the earlier version's temperature ranking that was hard to follow (rewritten); and a phrase calling date-palm waste the material the project is aimed at, which framed a general tool around one medium (removed). Not changed, because they sit outside this page's text: the standalone-mode banner with a server command, the unexplained SYNOVA name, and the footer's mention of Engine 2 and the strain comparison, which the whole-site check at the end of this cycle covers. The source notes' specialist words stay verbatim from the sources. The Engine 1 references were regenerated again for the new wording.

*Impeccable passes.* Impeccable was run as one polish-and-audit round on the changed page (desktop and phone together), not as four separate passes (shape, craft, polish, audit). It found the unaligned condition fields and the full-width yield field, both fixed; the form's grid, rules and the new `details` note were checked against DESIGN.md and the motion rules (no new animation). From ticket 04 on, each changed page gets shape, craft, polish and audit as separate passes, each listed in the ticket's report.

*Visual.* References for the landing page and the Engine 1 page were regenerated and no others. Landing: the Engine 1 card
text and link changed. Engine 1: the page is now the real form and result page. After the first look the four condition
fields were aligned (the yeast label was shortened so its input lines up) and the yield field was narrowed.

*Review.* A two-axis review found no hard standards violation. It found the shared labels and tags untested over HTTP for the two measured labels and the data tag, no test of hover, tap and keyboard, and no plain contrast of predicted and measured evidence on the page. A test-only app now renders all seven labels and tags and one term over HTTP, a browser test covers hover, tap, keyboard and Escape, and the page states the contrast.

*Suite.* Run in a clean Python 3.12 environment built with `make install`: 529 passed, 2 expected strict failures; mypy
clean over 100 files.

**Pre-registration, step 4: Trivellin et al.'s maximum specific growth rate (written 2026-10-19, before any fit was run on their curves).**

*Question.* Can the team reproduce, from Trivellin et al.'s own raw growth curves, the maximum specific growth rates (µmax) they published? Lab data will give a growth ratio "computed the way Trivellin et al. computed theirs", and that sentence is only true if it can be shown.

*Strains.* Ethanol Red (file `ETRED`) is one of the paper's 24 strains: the strain list in the Methods section (Trivellin, Rugbjerg and Olsson 2023, doi:10.26508/lsa.202302215) names it ("Ethanol Red, kindly provided by Société Industrielle Lesaffre"), and the pinned upstream commit holds 24 processed phenotype files, among them `ETRED_phenotype.csv`. CEN.PK113-7D is `CENPK7D`.

*Wells and tolerance (fixed now).* First cultivation, the three 20 g/L glucose wells (H1, H2, H3) of each of the two strains: six wells. The pass criterion for each is |ours − published| ≤ 0.5% of the published value. In addition, a no-growth call (a published µmax of exactly zero, set by the script when the fit's r² is below 0.985) must agree in both directions for every well of the two committed plates, 174 wells in all; the published tables hold 14 such wells (12 for CEN.PK113-7D, 2 for Ethanol Red). The six 20 g/L wells all grew, so the no-growth check on them alone would prove nothing, which is why it covers the whole plate. Agreement on the other 168 wells' µmax values is reported but is not a pass criterion. The result will be reported as it comes. If any criterion fails it is recorded as a finding with the numbers, the test is marked a strict expected failure, and the method is not adjusted to fit.

*What the authors did.* From their analysis script (`scripts/strain_phenotype_calc.Rmd`, MIT licence; the script is the only place the settings are written, because the paper's Methods say only that the green values "were used to calculate" µmax): time converted from minutes to hours; the nine empty wells H4 to H12 dropped; no blank subtraction; the raw green value passed to `growthrates::all_splines(value ~ timeh | group + condition + replicate, spar = 0.7)`; µmax taken from the results table; µmax set to zero where the table's r² is below 0.985. The second cultivation used spar = 0.5 and is out of scope here.

*Log-transformed fit, confirmed from the documentation.* The growthrates help pages for `all_splines` and `fit_spline` (package version 0.8.5) both say "spline fitting is always done with log-transformed data, assuming exponential growth at the time point of the maximum of its first derivative". The authors passed the raw value, so the logarithm is taken inside the function, and ours takes the natural logarithm too.

*Method, built from published documents only.* The documents used: the R `smooth.spline` help page (R 4.5.3): the penalised criterion, the relation λ = r · 256^(3·spar − 1) with r = tr(X′WX)/tr(Σ), Σ[i,j] = ∫B″ᵢB″ⱼ dt, weights scaled to trace n, x rescaled to [0, 1], and the statement that with fewer knots than points the result is a regression spline; the `fit_spline`, `all_splines` and package help pages of growthrates 0.8.5; and Trivellin's analysis script. The spline literature the help page cites (Chambers and Hastie 1992; Green and Silverman 1994; Hastie and Tibshirani 1990) is not reproduced: the help page states what is needed. No R source was opened or translated, and neither growthrates nor stats code was read. Choices the documents leave open, fixed now:

1. Knot count. The help page says only that all distinct x are used when there are 49 or fewer, and fewer for more, "evenly spaced in 1:n". It gives no formula. The count for each n is taken as a table of values that R's documented function `.nknots.smspl(n)` returns when called (a black-box call, not a reading of its source), kept as data. Indices are the nearest integers to `linspace(1, n, knots)`.
2. The maximum of the first derivative is the continuous maximum over the observed time range. (The growthrates page says it searches a grid of `optgrid` steps, 50 by default in `all_splines`, and does not say whether the search is refined afterwards. The 50-step grid reading will be run as a sensitivity.)
3. r² is 1 − SS_res/SS_tot of the spline's fitted values against the log-transformed data at the observed times. The growthrates page says only "coefficient of determination". The raw-scale reading will be run as a sensitivity.

*Second reference.* The growthrates package (version recorded below) is run offline on the same curves, in a throwaway R environment outside the repository, with the authors' call, as a second reference. Nothing R-based is committed and nothing R-based is a runtime dependency.

*Data licence.* The curves come from the pinned commit of github.com/cectri/Robustness_Trade-offs (923a2e8), MIT licence, copyright 2023 cectri, with the article under CC BY 4.0; the licence file is kept beside them. The repository states no separate data licence, and the MIT text refers to software and documentation, which is the same reading ADR-0007 already relies on for the processed table.

**Build/Test, step 4 result (2026-10-19): the pre-registered check failed on all six wells.**

*What was built.* `labdata/umax.py` fits the smoothing spline in Python from the documents listed in the pre-registration (ADR-0010 records them and states that no GPL source was read). The raw curves of the two strains, the plate legend and the published µmax are committed as fixtures with the MIT licence beside them (`tests/labdata/fixtures/`, about 130 KB, rebuilt by `python -m tests.labdata.build_fixtures`, each source file checked by SHA-256). The real-fixtures guard test now covers them. The seam-4 test applies the criteria exactly as fixed beforehand. The R reference was a throwaway conda-forge environment outside the repository (R 4.5.3, growthrates 0.8.5, installed from CRAN source), run offline; nothing R-based is committed. The system R lacked its development headers, so the conda environment was needed.

*Result against the pre-registered criteria.*

| Criterion | Result |
|---|---|
| No-growth calls agree on all 174 wells | **pass**: 174 of 174 (14 no growth, 160 growth) |
| Six 20 g/L glucose wells within 0.5% of the published µmax | **fail**: all six |

| Well | Published µmax (1/h) | growthrates 0.8.5 | Ours | Ours vs published | Ours, 50-point search |
|---|---|---|---|---|---|
| CEN.PK113-7D H1 | 0.1331 | 0.1331 | 0.1419 | +6.6% | 0.1418 |
| CEN.PK113-7D H2 | 0.1364 | 0.1364 | 0.1455 | +6.7% | 0.1455 |
| CEN.PK113-7D H3 | 0.1369 | 0.1369 | 0.1460 | +6.6% | 0.1460 |
| Ethanol Red H1 | 0.1438 | 0.1438 | 0.1460 | +1.5% | 0.1454 |
| Ethanol Red H2 | 0.1430 | 0.1430 | 0.1452 | +1.5% | 0.1451 |
| Ethanol Red H3 | 0.1312 | 0.1312 | 0.1331 | +1.5% | 0.1331 |

*Context, not pass criteria.* Over all 160 growing wells of the two plates our median difference from the published value is +1.7% and 157 wells are outside 0.5%. growthrates reproduces all 160 published values exactly and makes the same 14 no-growth calls, so the raw curves and the published numbers are consistent and the gap is in our spline. The pre-registered alternatives change little: a 50-point search for the maximum, and r² on the raw signal. Using every point as a knot is far worse (median +15%, and one no-growth call then disagrees). Our spline's r² is higher than growthrates' on these wells (0.9990 against 0.9979 for CEN.PK113-7D), which is what a spline that smooths a little less would show; that is an observation, not a diagnosis.

*Handling.* Per the pre-registration the six checks are a strict expected failure, recorded here as a finding, and the method was not adjusted to fit. No further variant was run to search for the cause, because that would be tuning against the target. The cause was not known at that point. A source that could settle it, the growthrates and `smooth.spline` code, is GPL, and the ticket forbids reading it for translation; whether to read it for diagnosis only is a decision for the team and is not taken here.

**Learn, step 4.**

1. The published numbers can be reproduced from the published curves: growthrates 0.8.5 gives all 160 growing wells to the last digit, so the dataset and the script are sound and the µmax column of the committed Trivellin table is what their method produces.
2. Documentation was enough to say what the method is (log signal, steepest slope of the spline, r² rule) and the no-growth rule transfers: every call matched. It was not enough to reproduce the number to 0.5%. Two details the help pages leave open, how knots are chosen when there are fewer than points and what exactly the penalty integral runs over, are the likeliest places for the difference, but they are hypotheses.
3. Until this is resolved, Lab data must not say its µmax is computed the way Trivellin et al. computed theirs; the ADR says so. (Superseded by attempt 2 below, which resolved it for the two reference strains.)
4. Reading the growthrates documentation changed one plan: `all_splines` searches 50 steps by default and `fit_spline` the number of time points, so the two functions are not interchangeable.
5. The upstream data has an error outside this ticket's scope. In the authors' processed tables, µmax2 (second cultivation) is identical in all 87 wells of CEN.PK113-7D and Ethanol Red, although their raw second-cultivation files differ (96 and 83 time points). It looks like one strain's values copied into the other's table. The committed Trivellin table excludes µmax2, so nothing here is affected. The authors have not been contacted.
6. The Ethanol Red curve file has a trailing space in its time column name and irregular time steps (7 to 35 minutes), and the CEN.PK113-7D record ends at about 43 h, not 48. The method handles irregular times.
7. No page changed in this ticket, so the shape, craft, polish and audit passes had nothing to run on.

**Pre-registration, step 4, attempt 2 (written 2026-10-19, before any change to the method).**

The team accepted attempt 1 as a recorded failure and decided on one bounded diagnosis. The source of `smooth.spline` and growthrates stays closed. The steps, in order:

1. Check the `right − 1e-15` curvature evaluation in the exact-maximum search for numeric fragility, and fix it if it is a bug.
2. In the throwaway R environment, call `smooth.spline(time_h, log(signal), spar = 0.7)` on the six 20 g/L glucose wells and read only its documented return values: `lambda`, `df`, `ratio`, `spar`, `fit$knot`, `fit$nk`, fitted values (`y`) and `x`. Also read whatever growthrates documents as the spline fit of `fit_spline`. Compare ours with these step by step (knot positions, ratio r, λ, effective degrees of freedom, fitted values). Fix only differences in how the spline is fitted. The target is to match the fit, never the published µmax, and the published values are not consulted while fixing.
3. Re-run the unchanged pre-registered check (0.5% on the six wells, all 174 no-growth calls) as attempt 2. Attempt 1's failure stays in this log and as a strict expected failure record.
4. If attempt 2 also fails, stop. The method ships labelled "differs from Trivellin et al.'s computation by about 1.5–7% on reference wells", and the growth ratio is stated to be affected too, because the error differs by strain (+6.6% CEN.PK113-7D, +1.5% Ethanol Red).

Also done in this step, independent of the outcome: the unused `all_knots` option is removed, the constant 256 is named, the fixture loader in the tests is shared, and the upstream µmax2 duplication is recorded in docs/DATA.md as an observation about the source data (the authors are not contacted).

**Build/Test, step 4, attempt 2 result (2026-10-19): the unchanged pre-registered check passes.**

*Step 1, the `right − 1e-15` curvature evaluation.* Not a bug. The exact maximum agreed with a 2,000,001-point brute-force search of the same spline to a relative 1e-11 on all six wells. It now evaluates just below the interval end with `nextafter`, which changes no number.

*Step 2, the comparison with R's documented outputs.* R's `smooth.spline(time, log(signal), spar = 0.7)` and growthrates' documented `fit` slot (which is a `smooth.spline` object and gives the same µmax and r² as the growthrates call) were read for the six wells: `lambda`, `ratio`, `df`, the knots in `fit$knot`, `nk` and the fitted values. No source was opened. Step by step:

| Quantity | Ours, attempt 1 | R | Finding |
|---|---|---|---|
| Number of basis functions | 61 and 63 | 61 and 63 | equal |
| Knot positions | rounded evenly spaced indices | truncated evenly spaced indices | **differed**; fixed. R's rule is reproduced for every n from 50 to 400 |
| Ratio r (CEN.PK113-7D) | 6.1e-7 (7.3e-7 after the knot fix) | 1.27e-6 | **differed**, 2.1 times too small and 1.7 times after the knot fix; see below |
| λ, df, fitted values | followed from r | | with R's own λ put in, our df matched to 2e-4 and our fitted log values to 2e-6, so basis, penalty and solution were right and only r was wrong |

R's returned `ratio` is the help page's quotient of traces only when the traces run over the basis functions from the third to the third from last. With that rule the ratio agrees with R's at n = 60, 87, 96, 150 and 300 to within a constant 0.25%, which is unexplained and leaves our λ 0.25% low. This rule was found by trying the subsets of basis functions that could be dropped from the sum and keeping the one that matched R's returned `ratio` at five sizes. The published µmax was not looked at while this was done. It is not on the help page and is an inference from returned values.

*Step 3, the unchanged check.* The criteria, wells and tolerance are those of the pre-registration.

| Criterion | Attempt 1 | Attempt 2 |
|---|---|---|
| Six 20 g/L glucose wells within 0.5% | fail, +6.6% and +1.5% | **pass**, all six +0.024% to +0.026% |
| 174 no-growth calls agree | pass | **pass**, 174 of 174 |

Context, not pass criteria: over all 160 growing wells the median difference is +0.024% and the largest 0.061%, with none outside 0.5%; r² differs from growthrates' by at most 1e-4. Of the pre-registered sensitivities, measuring r² on the raw signal changes nothing, and the 50-point search reading of `optgrid` leaves four wells outside 0.5% (largest difference 0.9%), so R's own maximum search is not a 50-point grid. Attempt 1's values are kept in the test file as a strict expected failure, so the record of the first result stays executable.

*Housekeeping done in this step.* The unused `all_knots` option was removed, the constant 256 is named, the two test files share one fixture loader, and the µmax2 duplication is recorded in docs/DATA.md as an observation about the source data.

**Learn, step 4, attempt 2.**

1. Attempt 1's miss was two details, not the method. The help pages state the penalised criterion and the spar to λ relation correctly. They leave the knot positions open (rounding versus truncation) and describe r in a way that R's returned `ratio` does not follow literally (the traces skip the end basis functions). Neither could be settled from the help page text; both were settled from R's documented return values.
2. This is a limit of "documentation only": the match needed the outputs of R's functions, not just their help pages. The method now carries two R-derived rules, the knot-count table and the trace range, and says so in ADR-0010. A new R version could change them.
3. Matching the intermediate values and not the target worked as a discipline: the published µmax was not consulted during the fix, and it then agreed to 0.06% on every growing well, which shows that µmax agrees. It does not show that every detail of the fit is right, since the trace rule was chosen to match R's returned ratio and 0.25% of r is still unexplained.
4. Unexplained: a constant 0.25% in r. It moves µmax by about 0.03%, well inside tolerance, but it means one detail of R's computation is still not understood.
5. Scope of the claim: two strains, first cultivation, curves of 87 and 96 points. Other instruments, longer curves (refused above 400 points) and the second cultivation (spar 0.5) are not tested.
6. The earlier planned wording for a failed method ("differs by 1.5 to 7%") is not needed and is not used.

**Step 4 follow-ups after attempt 2 was accepted (2026-10-19).** The trace-range rule is accepted as an empirical match to R's returned ratio values and is labelled that way in ADR-0010 and the module docstring; the unexplained 0.25% in r (about 0.03% in µmax) is recorded as a known gap and is not being chased. The stiff-spline test bound is back at 1e-3: the method now refuses a smoothing parameter outside -1 to 2, the range the `smooth.spline` help page gives as reliable, and the bound is tested at 1.5 inside it (at 2 the difference is 1.1e-3, which is numerical, and the help page warns about values beyond about 2). The app always uses 0.7.

**Held-out check, pre-registered here and run in ticket 14.** One further strain's first-cultivation plate from the same pinned commit is checked with the same criteria as above (the three 20 g/L glucose wells within 0.5% of the published µmax, and every no-growth call on the plate matching). The strain is chosen by a rule fixed now: of the 24 strain codes in the pinned commit's `processed_data/` file names, exclude CENPK7D and ETRED and take the first by plain ASCII sort. That is LBCM1001. Its plate and published values have not been opened. The result is reported whether it passes or fails, and a failure is recorded as a finding and not tuned away.

**Build/Test, step 5: parameter records with measurement conditions (2026-10-19).**

*What was read.* Each parameter's source was fetched and its passage read with AI assistance, not copied from the earlier review: Pagliardini et al. (2010) in full text (Methods, Table 3, Results); Zentou et al. (2021) in full text (Results); Lip et al. (2020) in full text (Methods 2.1 to 2.3, Results 3.1); Boender et al. (2009) by abstract, plus a PubMed Central page that a fetch tool summarised; Luong (1985) and Thatipamala et al. (1992) by abstract only (paywalled); Ghose and Tyagi (1979) and Rosso et al. (1993) could not be reached. The results, with locations and the conditions of every measurement, are in `docs/research/engine1-batch-model-parameter-sourcing.md`. The verification levels are 9 full text, 3 abstract only and 3 not verified across the 15 values (12 kinetic parameters and 3 cardinal temperatures).

*Corrections found by re-reading.* The earlier notes said the glycerol yield was a growth-phase value (the paper gives it for the whole run); said the cardinal temperatures were measured in chemostats (they came from aerobic microtiter plates); and carried cross-checks against Yeast-GEM and a "plausible envelope" for glycerol that could not be re-checked. Two sentences in the first draft of this ticket's own records (about when µmax occurs and which yield changes most with air) were found to be inference and were removed.

*Page.* Each value shows name and symbol, value, unit, source and the place in it, the published spread, the six conditions, the verification level and a warning where the conditions differ. The five fed-batch values carry an "Aerated fed-batch" label and the warning says the model simulates a closed batch with no air; the sentence above the table gives the one number the source offers on respiration (about 6 mmol of oxygen per gram of yeast made while the yeast grew), and says that nothing in the project gives the size of the effect. The incomplete-record guard refuses to load a record with an empty field.

*Impeccable passes, run separately.* Shape: a brief only, no code. It kept the shared results table and the stable IDs (DESIGN.md forbids bespoke tables), put each warning in the same cell as the number's name and never inside a collapsed note, and added a lead-in whose counts are computed from the rows. Craft: built the section and inspected it at 1280 and 360 px, in three renders. It found the table 174 px too wide for its region, the long air warning repeated in full in five rows, and a phone layout in which only the name and part of the value were visible; fixed with a short per-row warning plus one shared paragraph, tighter columns, and a stacked layout. Polish: found the two lead-in paragraphs running to full width and dense; split into three paragraphs capped at the 62-character measure. Audit: detector 2 findings, both pre-existing (a side-tab border at an older line and the pinned Fraunces face); contrast 8.4 to 10.8; focus ring on the scroll region present; between 701 and 1,220 px the table scrolled sideways inside its focusable region, fixed by stacking below 1,230 px. Not fixed and recorded: the stacked layout drops native table semantics in some browser and screen-reader pairs, and the "Technical note" summary is 19.6 px tall (the page's existing pattern).

*Cold-reader check, three runs.* The visible text, with hover definitions inline, went to a fresh agent each time. Run 1 listed, and we fixed: the strain name and the dates printed with typographic en dashes (they now keep their hyphens on this page), "Full text read" on a row part-read through a summarising tool (downgraded to abstract only, with the unread fields marked), the unexplained "Modelling choice" next to a source (now explained under the table), jargon in notes (chemostat, retentostat, Gompertz, the straight-line exponent, "gDW" in units, "optimistic"), one sentence that said "therefore" without support, the glossary's "few" for seven values that are choices, and a Ks value whose end of the range was not explained. Run 2 listed, and we fixed: the five fed-batch rows were not set apart from the other warnings (they now carry "Aerated fed-batch"), the yield box did not say the yield came from an aerated fed-batch, Pmax,x and Pmax,p come from different yeasts (now said), and the source cell for the temperatures. Run 3 confirmed the counts (15 rows, 5 fed-batch, 9 full text, 3 abstract only, 3 not verified), and found one real defect that we fixed: the DOI of Lip et al. was printed beside the Rosso citation. It also listed items we did not change, because they concern text this ticket did not write or were judged acceptable: the symbols Pmax,x and the like, which the row labels gloss in words; the retired-engine section (its unsupported "almost all of the sugar" sentence, the 0.47 g/g attributed to Ghose and Tyagi, the "cycles" of the log, the 1000 h run limit, the form's starting values); the tag "From a paper" on Ks although it takes the lower end of a range (disclosed in its note); and the cardinal-temperature glossary line that omits "aerobic plates". These are open for the whole-site check at the end of the rebuild.

*A regression caught.* A global change to the typography filter altered the retired Engine 1 ranking view, whose reference image is approved. Per the rule that an unchanged page that fails is a defect in code, the change was made opt-in (`typeset_keeping_identifiers`, used only by the new Engine 1 app) and the retired page's reference was not regenerated. Visual references: only `engine1-1280.png` (page height 5,127 to 11,636 px) and `engine1-360.png` (11,778 to 25,326 px) were regenerated, because the values section is new and about 6,500 px taller at desktop width; everything above the "values the model uses" band is unchanged in content.

**Learn, step 5.**

1. Re-reading found three errors in what the earlier review had recorded, and removed two of our own inferences. The ticket's rule, nothing copied without re-checking, was worth it.
2. Five of the twelve kinetic values rest on one paper measured with air and sugar added in portions. No source here says how far that is from a closed batch without air, so the page says it plainly and does not guess.
3. Only 9 of the 15 values could be checked against full text. Two sources were paywalled to abstract only, and one (Ghose and Tyagi) and the curve form (Rosso) could not be reached at all. Reading sources through a summarising tool is not the same as reading them, and the page and record now say which fields came that way.
4. A shared filter changed an approved page; the visual reference tests caught it before a person did.
5. Not yet verified by the team: the sources were read with AI assistance and no team member has yet re-checked the values against the papers. Every "Full text read" label on the page says what was read, not that a person confirmed it.

**Follow-ups after ticket 05 was accepted, made before ticket 06 (2026-10-19).**

*Repository size.* The repository limit is 50 MB and `.git` had grown from 20 MB to 33 MB in a few tickets. An audit of the history showed why: of 29.1 MiB packed, 26.9 MiB were PNG blobs, mostly whole-page reference images of the Engine 1 page (about 2.5 MB each, regenerated several times; every regeneration stays in history). Everything else, code, data, fonts and docs, was about 2.2 MiB. Three changes were made. (1) The Engine 1 parameter table is compact: name and symbol, the short citation, value and unit, the provenance tag and every warning label ("Aerated fed-batch" and "Check the conditions", with their sentences) stay visible; the six conditions, the place in the source, the reading level, the spread and the technical note open under each row. The short citation stays visible because DESIGN.md requires citations beside their numbers. (2) Lossless WebP replaces PNG for every reference that is regenerated from now on: the decoded pixels are identical (checked), the file is about a fifth the size, and old PNG references are read until they are regenerated. A lossless PNG optimiser gained nothing (Pillow's optimise made the files slightly larger). (3) The Engine 1 page is compared by four defined sections (hero, form, the top 1,500 px of the values band, and the limits) and not by its whole height, which dropped it from about 5 MB for both widths to about 0.37 MB. No history was rewritten. After the compact-table commit and `git gc`, `.git` was 30 MB (pack 29.12 MiB).

*Verification wording.* "Not yet verified by the team" now replaces "checked by the AI assistant" on the page, in the sourcing doc, the glossary, the sources list and this log; the page says in one sentence that the sources were read with AI assistance and no team member has re-checked them against the papers. Reading levels became full text, abstract only, source not reached (nx and np) and no source (kd), because they describe what was read. The README's AI-use disclosure was left as it was. No checklist for team checking was added.

*Retired-engine wording.* The unsupported sentence that "almost all of the sugar" ends up as yeast, ethanol and carbon dioxide was replaced by the recorded figure: in the old engine, between 40% and 55% of the sugar's mass was not accounted for at the check conditions, computed from the recorded file and not typed. The other open retired-engine items from the step 5 cold-reader list wait for ticket 18. The "Aerated fed-batch" label stays separate from "Check the conditions".

**Build/Test, step 6: CEN.PK113-7D cardinal temperatures (2026-10-19).**

*What was read.* Table 1 of Lip et al. (2020), "Estimated parameters with standard deviation from the CTMI fit for all the 13 strains", was read directly from the article's XML on Europe PMC (PMC7251540), not through a summarising tool. Its CEN.PK113-7D row is µopt 0.368 ± 0.018 per hour, Tmax 41.21 ± 0.81 °C, Tmin 3.08 ± 0.92 °C and Topt 30.03 ± 0.85 °C; the caption says "Standard deviations for each parameter were obtained from three independent non-linear fits". The location is recorded as "Table 1, row CEN.PK113-7D". Table 1 gives every strain's own triple, so the earlier statement, recorded in the retired engine's notes, that no single fitted triple exists was wrong. It is corrected. The ranges across the 13 strains are now taken from Table 1's rows (Tmin 1.45 to 7.78, Topt 29.17 to 35.26, Tmax 39.97 to 41.58) and not from the text's rounded ranges.

*The switch.* The working cardinal temperatures changed from the midpoints of the 13-strain ranges (4.5, 32 and 40 °C) to CEN.PK113-7D's own fit, because the growth and yield values are for the same strain. **This switch was decided on strain consistency on 2026-10-19, before the date-waste consistency check was pre-registered (ticket 10) and before any run of that check.** The standard deviations (0.92, 0.85 and 0.81 °C) are stored with the values for the Monte Carlo draws that the uncertainty-bands ticket will build. µopt is recorded but not used: the model's maximum growth rate comes from Pagliardini et al. (2010) and the temperature relation only scales it. As ratios of growth rate to the rate at 30 °C the switch changes: 12 °C from 0.131 to 0.225, 25 °C from 0.784 to 0.891, 35 °C from 0.937 to 0.843, and 40 °C from no growth to 0.239. The temperature below which and above which the page says the model predicts no growth moved from 4.5 and 40.0 °C to 3.1 and 41.2 °C.

*Findings.* (1) Tmin and Tmax lie outside the 12 to 40 °C the plates covered, so they come from the fitted curve and were not measured; the page now says so beside the limits and in the rows. (2) In the same paper's anaerobic sequential batch cultures of this strain (Table 2) growth was 0.051, 0.361 and 0.121 per hour at 12, 30 and 39 °C. The plate-fitted curve with the same row's µopt gives 0.083, 0.368 and 0.150 (our calculation, recorded in the warning and tested), so it runs above the measured anaerobic rate away from 30 °C. This is shown as a warning and was not used to adjust anything. (3) The fit is to growth in aerobic 24-well microtiter plates on 7.5 g/L glucose over 12 to 40 °C, with the early growth fitted by the modified Gompertz model and the rates by the cardinal temperature model with inflection point. It is described that way everywhere.

*Where the chemostat wording was corrected.* The page's table notes and limitation (ticket 05, in `engine1/data/kinetics.json` and `engine1/data/environment.json`), the CHANGELOG entry, the glossary line for cardinal temperatures, `docs/SOURCES.md`, the parameter-sourcing docs (new and retired), `docs/specs/spec-engine1-conditions-optimizer.md`, the design prototype `docs/design/prototype/Engine1.dc.html`, and the retired engine's code notes (`legacy/engine1/notes.py` and `legacy/engine1/parameters.py`: three substrate fields, one limitation sentence, and the "average across 13 strains" description of Table 1, which was also wrong). Because the retired page shows those notes, its ranking reference image changed and was regenerated as WebP; this is the ticket's own required change to that page. No other retired-page reference changed.

*Tests.* The Rosso relation is tested at the simulate seam: the factor is 1 at the optimum and 0 at and beyond the ends; at the temperature the growth rate was measured at, the batch is exactly the unscaled batch (the effective growth rate is unchanged); at the optimum the starting growth rate is the reference rate divided by the factor at the reference temperature; and temperature still changes only how fast a batch finishes. The Table 1 values, the standard deviations, the table ranges and the numbers in the warning are tested against the paper's figures, which are the paper's and not engine output. A new browser test opens every row detail at 360, 480 and 1280 px and requires it to fit its table region; it was shown to fail when the fix was removed.

*Impeccable passes, run separately.* Shape: a brief only. The change is content, not layout: the three temperature rows carry CEN.PK113-7D's values with their standard deviations and the tag "From a paper" (they were "Modelling choice"), and the temperature input's note names the strain and the plates. Craft: the page was rendered at 1280 and 360 px with a temperature row opened. It found three defects, all fixed: at phone width the opened detail ran past its cell because the 22 rem column minimum outranked the phone rule; "CEN.PK113-7D's" printed with an opening quote after the protected name (the typography filter now treats a quote straight after a protected token as an apostrophe); and the technical note sat tight against the last condition. An earlier mistake of mine was also caught by the existing 44 px test: a CSS replacement had removed unrelated rules between two blocks (the chart styles and the chip height rule); they were restored exactly and the diff now shows only the intended removals. Polish: the table note was reworded so no cardinal row is described as a midpoint, then reworded again after the cold readers (see below). Audit: the detector found the same 2 pre-existing issues as before (a side-tab border and the pinned Fraunces face); contrast on the new text is at least 6.06:1; the toggle is 44 px; the four-column table fits its region at 360, 700, 701, 800, 1024, 1280 and 1600 px; the scroll region has a focus ring. Recorded and not fixed: the phone layout drops native table semantics in some browser and screen-reader pairs.

*Cold-reader check, three runs on this ticket's text.* Run 1 listed, and we fixed: Tmin and Tmax shown as sharp cut-offs although they lie outside the measured 12 to 40 °C; the Tmax row sitting above the 13-strain range the text gave (the text rounds; Table 1's own range is 39.97 to 41.58); "different yeast" asserted for Ki,S, whose strain is not stated (now "not known to be the same"); the Luong 112 g/L figure called predicted in one note and observed in another; "assumptions with no warning" wrongly including Ki,S; and the Luong and earlier-review sources named without saying which review. Run 2 (after those fixes and with the anaerobic-batch comparison added) listed, and we fixed: "treat the cut-offs as approximate" understating that the limits are read from a curve and not measured; the 13-strain contrast with the single strain's standard deviation; the sentence tying "Modelling choice" to Ks, which is tagged "From a paper" (it now names Ki,S as the row that carries both, and says what Ks does); the list of rows without a warning missing kd; and "the conditions behind every value are in its row" although some read "not stated". The run after those fixes is the one the report cites; what it still lists is the jargon the hover definitions already explain (CTMI, Gompertz, retentostat), the retired-engine section, and statements that restate limits the page already gives. Not changed: the page's opening lines say "predicted batch fermentation" before the limits are read, because the unvalidated notice sits beside them.

*Visual references.* Regenerated, as lossless WebP: `engine1-form-1280/360`, `engine1-values-1280/360` and `engine1-limits-1280/360` (the temperature note, the temperature rows and the table text changed; the hero section is unchanged and was not regenerated; its reference was created in the compact-table commit), and `legacy-engine1-ranking-1280/360` (its notes changed; page height 7,605 to 7,670 px at 1280 and 14,772 to 14,796 px at 360). The new files together are 0.89 MB (886,248 bytes).

*Repository size after this ticket.* `.git` is 31 MB (pack 30.13 MiB) after `git gc`: PNG history 26.94 MiB (fixed), WebP 1.36 MiB, everything else 1.57 MiB. Projection to ticket 18 for the 12 tickets after this one: central case, 8 tickets regenerate the Engine 1 sections (about 0.45 MiB each), 6 regenerate one other page (about 0.2 MiB), the Lab data pages add about 0.4 MiB and other files add 0.15 MiB per ticket, giving about +7 MiB and **about 38 MB at ticket 18** (the 8 and the 6 are kinds of regeneration that one ticket can do together, so they are not a count of tickets; the per-ticket sizes are assumptions, deliberately above the measured 0.37 MB for a full Engine 1 regeneration). Worst case, every ticket regenerates all of Engine 1 and every other live page (about 1.0 MiB) plus 0.15 MiB of other files, giving about +14 MiB and **about 45 MB**, which touches the 45 MB line; the central case does not.

**Learn, step 6.**

1. The earlier review's "no single fitted triple is available" was a misreading, not a gap in the source: Table 1 had the strain's row all along. The midpoint choice was therefore an avoidable modelling choice, and it is gone.
2. Reading a table directly from the article XML was more reliable than reading it through a summarising tool, and gave the standard deviations and the exact ranges.
3. The fitted limits are not measured limits. A reader who sees "no growth below 3.1 °C" would assume a measurement; the page now says the plates stopped at 12 °C.
4. A shared edit can quietly remove unrelated rules: a replacement that spanned two blocks deleted four rules, and only an existing 44 px test noticed. Replace blocks by their own boundaries.
5. A small change to the retired engine's notes moved the one reference image that was already the heaviest in history, so even a wording correction has a storage cost; WebP reduced it from 3 MB to 0.6 MB.
6. Not yet verified by the team: the Table 1 values and their locations were read by the assistant and have not been re-checked by a team member.

**Pre-registration, step 10: the date-waste consistency check (written 2026-10-19, before the new engine has been run on it).**

*What this is.* A qualitative consistency check of the new engine's ranking of conditions against the only published date-waste study, Ahmad et al. 2021 (*Food Science & Nutrition* 9(4):2066-2074, DOI 10.1002/fsn3.2175, open access). It is not validation. Only the order of conditions is compared, never an ethanol number.

*What the paper supplies (read in full text on 2026-10-19).* Three results are the paper's own: a temperature of 30 °C, an inoculum of 25%, and a 36 to 72 h window. The inoculum levels come from its Table 2 (5, 10, 15, 20, 25, 30, 35, 40, 45 and 50%, besides a no-inoculum control, which is left out of the sweep because the model cannot start without yeast). The temperatures 30, 35 and 40 °C come from its text. The lowest tested temperature, 25 °C, is read from the horizontal axis of its Fig. 1 and is recorded as read from the figure, not from the text, which describes it only as "a lower temperature".

*Levels, fixed now.* Temperature 25 (from the figure), 30, 35 and 40 °C. Inoculum 5 to 50% in steps of 5. That is 40 conditions at each of two harvest times, 36 h and 72 h.

*Modelling choices declared now.* The paper's own sugar level is not an independent result (see cycle 16), so the sugar at the start is 200 g/L, and the seed culture's yeast density is 5 g/L, so that an inoculum of p% means p/100 × 5 g/L of yeast at the start (1.25 g/L at 25%). Both are choices of the team, from no paper. Everything else is the page's cited parameter set, unchanged, with the paper's own strain-specific temperature input (the CEN.PK113-7D cardinal temperatures switched in on step 6, before this check).

*What is compared.* Each of the 40 conditions is run once through the Engine 1 page's own route (a POST of the batch form with the run length set to the harvest time) and the ethanol at the end of the run is read from the page's time-course readout, in g/L to one decimal. The conditions are ranked by that number, highest first. The harvest times are analysed separately.

*Pass criterion, fixed now.* The check passes at a harvest time if the top-ranked condition has a temperature within ±2.5 °C of 30 °C and an inoculum within ±10 percentage points of 25%. If several conditions share the top displayed value, every one of them must meet both limits, since the model has then not singled one out. The check passes overall only if both the 36 h and the 72 h harvests pass. Each is reported separately. A flat objective, meaning that the highest and lowest ethanol over the 40 conditions differ by less than 0.5% of the highest (the optimizer's own rule), counts as a fail.

*On the tolerance.* The ±10 point inoculum tolerance is the one in the committed legacy test that ran against the retired engine. The superseded draft in cycle 21 proposed ±5. Both were fixed before any run of the new engine, and ±10 is the one used here.

*Stated before the run.* A pass on temperature is not independent evidence. The model scales growth speed by the Rosso relation, whose optimum is an input (about 30 °C for CEN.PK113-7D), so a ranking that puts 30 °C first mostly restates that input. Only the inoculum half and the flat-objective outcome can carry information, and the result repeats this whatever it is. Also, the model makes the final ethanol a cited yield times the sugar used, so at a harvest long enough for every condition to finish, many conditions may tie; that is the model's behaviour, and a tie at the top is scored by the rule above.

*Failure handling.* A failure is kept as a strict expected failure and recorded as a finding. No parameter, level or tolerance changes because of it.

**Build/Test, step 10: the date-waste consistency check (2026-10-19).** The check ran exactly as pre-registered, through the Engine 1 page's own route: 80 posts (40 conditions at each of 36 h and 72 h), each reading the ethanol at the end of the run from the page's time-course readout. It **failed at both harvests**. At 36 h the top condition is 30 °C with 50% seed culture, 85.6 g/L: the temperature is within 2.5 °C of 30 °C, but 50% is 25 points from 25%, outside the ±10 limit. At 72 h nearly every condition at 25, 30 and 35 °C finishes the sugar (85.8 to 86.0 g/L), and 22 conditions tie at 86.0 g/L (7 at 25 °C with 20 to 50% inoculum, 9 at 30 °C with 10 to 50%, and 6 at 35 °C with 25 to 50%), so the model does not single out a condition and the tied conditions include ones far from 25%. Neither harvest was flat. The ethanol across the 36 h sweep runs from 3.5 g/L (40 °C, 5%) to 85.6 g/L. The failure is kept as two strict expected failures (`tests/engine1/test_date_waste_consistency.py`), the result is recorded in `engine1/date_waste_consistency.json` (a test keeps it equal to a fresh run) and the Engine 1 page shows it, with the statement that a temperature pass would not have been independent evidence. No parameter, level or tolerance changed. The 40 °C row is slow at every inoculum because 40 °C is near the fitted maximum temperature of CEN.PK113-7D.

**Learn, step 10.**

1. The failure is mostly the shape of the model, as the pre-registration warned: final ethanol is a cited yield times the sugar used, so any harvest long enough to finish ties many conditions, and at a harvest short enough to separate them, more yeast is always faster, because nothing in the model makes yeast cost anything. The paper's optimum at 25% (7 to 11 mL ethanol per 100 mL falling to 1.65 at 50%) implies a cost to more seed culture that this model does not have.
2. Ahmad et al.'s method held pH 4 (Section 2.3), which this model does not represent.
3. Its abstract's 15% v/v disagrees with its own Table 2 maximum of 11.4 mL per 100 mL. That discrepancy is now written wherever 15% v/v appears in the repository (the sourcing notes, SOURCES.md, the Engine 1 page and the README).
4. The review's stoichiometry claim about that figure was checked against the full text and is not supported as stated: the paper makes no stoichiometry statement. It reached the instructions before it was checked.
5. Smaller inconsistencies seen on the way: Table 2 gives 1.04 mL for the no-inoculum control while the text says production was zero, and Fig. 1's label at 30 °C looks like 11.7 where Table 2 says 11.4 (a low-resolution image; a reading, not a quote). The lowest temperature, 25 °C, is read from Fig. 1's axis, because the text calls it only "a lower temperature".
6. Not verified by the team: the Table 2 values and the Fig. 1 reading were taken by the assistant and no team member has re-read them.

*Tests and sizes (step 10).* The full suite was 696 passed and 10 expected failures before the two visual references were regenerated, with mypy clean over 115 files; `.git` is 33 MB. Each sweep post used 20 uncertainty draws (the page's minimum), which affects run time only and not the as-run ethanol that is read; this was not in the pre-registration and is recorded here. The ethanol is read at the page's one-decimal precision, so the 72 h tie is partly a rounding effect, as pre-registered.

*Page, passes and references (step 10).* The Engine 1 page has a new section, "Compared with a published date-waste study", between "How this was checked" and "Why this replaces the earlier version". It opens with a plain summary, shows the two harvests in a table with a result and provenance tags, states the sweep's levels, modelling choices and pass rule in a note, and has the "what this means" and "what it cannot tell you" lines. Impeccable passes, run separately. Shape: a brief only: one result table and two lines, no chart, because only two verdicts exist. Craft: rendered at 1280 and 360 px; the first version's note was one dense paragraph of 170 words, so it was split in two. Polish: the column header "condition the model ranks first" collided with a test that asserts a flat objective never says "the model ranks first", so it now reads "Top condition in the model". Audit: no horizontal scroll at 360 px, and no new detector findings. Recorded, not fixed: the provenance tags on the ethanol column read "Your setting" and "Modelling choice", which describes the inputs, not the predicted output. *Cold-reader check, one run on the section's visible text.* Listed, and fixed: seed culture and inoculum used for one thing without saying so; the base of the percentage; where the 2.5 °C and 10-point limits and the 36 to 72 h window came from; why 40 °C never reaches the top; why conditions can tie; how a model is "given" a best temperature, and CEN.PK113-7D; "pooled sugar". Listed and not fixed: "validation" is only defined by contrast; "Engine 1" and "batch kinetics model" are defined elsewhere on the page. A second run was not made. *Visual references.* New: `engine1-datewaste-1280/360` (the new section). Regenerated: `engine1-limits-1280/360`: the text of the section is unchanged and the section sits a fraction of a pixel lower, because the new section above it adds height; the diff shows the same words offset by a sub-pixel amount (allowed on a changed page and logged). `.git` stays 33 MB.

**Pre-registration, step 11: engine validation (written 2026-10-19, before any simulation was compared with the chosen data).**

*Search log (2026-10-19, bounded).* Wanted: an anaerobic batch time course of *S. cerevisiae* on glucose, preferably CEN.PK113-7D, from a paper that supplies no model parameter (not Pagliardini, Boender, Luong, Zentou, Thatipamala or Lip), with the numbers published and not only drawn. Searched Europe PMC and the web with the strain name, "anaerobic batch", glucose and "supplementary data" (five queries). Candidates and why they were rejected or chosen: (1) Pagliardini et al. 2013 (*Microb. Cell Fact.* 12:29, PMC3639890, identified from the Europe PMC record), anaerobic batch time courses, rejected because the brief excludes Pagliardini sources and the model's own values come from the same group's 2010 paper, so independence was not assumed; (2) Dekker et al. 2019 (*FEMS Yeast Res.* 19:foz060, PMC6750169), rejected because its Figure 1, whose legend was read, shows CO2 production and not glucose and ethanol; (3) Marc et al. 2013 (*Microb. Cell Fact.* 12:83, PMC3851978), rejected on its title alone (the Crabtree effect with oleic acid as a second substrate, so not an anaerobic glucose batch); it was not read; (4) Ahmad et al. 2021, rejected because it reports end-point ethanol of a date-waste fermentation and no time course; (5) Elsevier and patent hits for "fed-batch" or other strains, rejected on their search snippets alone as not batch or not CEN.PK (not read); (6) Papers from the Delft group of 2016 to 2023 with batch figures only and no data file (for example the 2016 *Microb. Cell Fact.* paper on a NAD-dependent 6-phosphogluconate dehydrogenase, PMC5574463, whose batch figure is a drawing and whose data statement lists no data file), not chosen because a candidate with the numbers published exists. The search log is the assistant's own record of what it did and cannot be re-created from the repository; candidates 2 to 6 are judged from legends, titles and snippets as stated, not from full reading; (7) **van Aalst, Jansen, Mans and Pronk 2023** (*Biotechnol. Biofuels Bioprod.* 2023, DOI 10.1186/s13068-023-02329-9, CC BY 4.0), chosen. Its Additional file 3 holds the measured numbers (OD, dry weight, glucose, ethanol, glycerol and acetate by time) of two independent duplicate anaerobic batch bioreactor cultures of the reference strain IME324 on 20 g/L glucose, so nothing is digitised from a figure and no reading error arises. The paper is not cited as a source of any model parameter in the repository (searched). Limits of the choice, stated now: the strain is IME324; the paper's methods say its strains derive from the CEN.PK lineage and its text calls CEN.PK113-7D the "congenic reference strain", but IME324 is not CEN.PK113-7D itself and its own genotype row was not read; the culture is a defined medium (SM with ergosterol and Tween 80) at pH 5, 30 °C, stirred at 800 rpm and sparged with N2/CO2, where the model's parameters come from other measurements; and the author of this record has read the paper's chemostat yield table and Additional file 3's first rows before registering, but no simulation has been compared with them.

*What is simulated (declared modelling choices, from the paper's own methods and data).* Temperature 30 °C. Initial sugar: the mean of the two replicates' glucose at time 0, converted from mM to g/L with 180.16 g/mol. Initial yeast: the mean of the two replicates' dry weight at time 0. The model starts with no ethanol and no glycerol, so the ethanol the cultures already held at time 0 (carry-over from the preculture) is subtracted from every measured ethanol value before comparison, using 46.07 g/mol; the ethanol column used is the paper's "ethanol corrected" (corrected for evaporation, which the model lacks). Run length: the last sampling time that both replicates share, 13.25 h. The model's own values are the cited set, unchanged; the ethanol yield is the cited 0.43 g/g, not adjusted, and the page's seed and draw defaults (2026, 100) give the band. pH 5 and the medium are not in the model and are not represented.

*Pass criterion, fixed in the specification before any source was chosen (and unchanged).* All three must hold. (1) The model's ethanol made by 13.25 h is within ±10% of the measured ethanol made, the mean of the two replicates. (2) The model's time until sugar is at or below 1 g/L (a definition taken from the prototype, not a measurement) is within ±20% of the measured time, found by straight-line interpolation between the two samples either side of 1 g/L (5.55 mM) in each replicate and then averaged. (3) The measured ethanol at 13.25 h and the measured depletion time each lie inside the model's 5th to 95th percentile band, the ethanol band read at 13.25 h and the depletion band from the draws that reached depletion.

*Reported, not part of the criterion.* Biomass (dry weight), sugar, ethanol and glycerol at every sampled time for each replicate and their mean, with the model's value and the error at each; the whole trajectories are not criteria.

*Stated before the run.* The final-ethanol criterion tests the cited ethanol yield (0.43 g/g, measured in an aerated fed-batch by Pagliardini et al. 2010 and used as an input) against this paper's anaerobic batch; the depletion-time criterion tests the dynamics (growth rate, sugar inhibition and the temperature relation). The 1 g/L threshold is a definition from the prototype. The band understates the true uncertainty because values with no published spread are held fixed, so a band failure is possible and would be a finding. A failure is kept as a strict expected failure; no parameter, input rule or tolerance changes because of it. The engine's status is "unvalidated" until this check has run, "failed validation" if it fails and "passed one validation" (never "validated") if it passes.

**A plain statement about step 11's source.** The source was chosen after its first data rows and a yield table from its main text had been read. That is disclosed here and in the registration rather than hidden. The amendment below changed the run length only, and it was made after the model (not the comparison) had been run once.

*What the commit history shows (checked 2026-10-20).* The pre-registration was committed in `729b234` (2026-10-19 22:33) and already said that the paper's chemostat yield table and Additional file 3's first rows had been read before registering. The data file was first committed in `f136f6f` (23:00), after it. The 72 h run-length rule first appears in git in `f136f6f`, the same commit as the failing result, as a comment in the test; the amendment paragraph below was committed later, in `20263df` (23:01). So the history confirms the order of registration and data, but it cannot show that the 72 h rule was written before any model value was compared with a measured one: that rests on this record, not on git. Since 2026-10-20 the Engine 1 page says both: the comparison and its pass rule were written down before the model was run on the data, with the qualifications that the first rows of the data file had already been read and that the 72 h run length is first recorded in the same commit as the result.

**Amendment to the step 11 pre-registration (2026-10-19, dated before any model value was compared with a measured value, but after a first attempt showed that the model had not used up the sugar by 13.25 h).** The registration gave a run length of 13.25 h and no rule for a model that has not depleted by then. The rule is now: the run is 72 h; the ethanol is read from it at 13.25 h by straight-line interpolation; the depletion time and its band come from the same 72 h runs. No criterion, tolerance or input changed.

**Build/Test, step 11: engine validation (2026-10-19).** The source was chosen, and its numbers read, before the pre-registration was committed (the registration says so); its numbers were committed as a fixture (`tests/engine1/fixtures/vanaalst2023_ime324_batch.csv`) after the pre-registration commit, and no simulation was compared with them before that commit. The first run of the comparison found that the model had not used up the sugar within 13.25 h and so had no depletion time to compare. The run was therefore lengthened to 72 h with the ethanol read at 13.25 h; this reading of the rule was written into the test (as a comment) after that first look at "not depleted" and before any model value was compared with a measured one. Result: **failed all four tests.** Inputs: 20.29 g/L sugar and 0.038 g/L yeast at the start (the means of the two cultures), 30 °C. Ethanol made by 13.25 h: 2.36 g/L in the model against 7.60 g/L measured, a difference of -69.0% (limit ±10%), and the measured value lies outside the band of 1.87 to 3.04 g/L. Time until sugar is at or below 1 g/L: 23.72 h in the model against 13.07 h measured, a difference of +81.5% (limit ±20%), and the measured time lies outside the band of 21.80 to 25.83 h. Reported but not criteria: the model's biomass at 13.25 h is 0.535 g/L against 1.82 and 1.89 g/L measured; its sugar is 14.8 g/L against 0.76 and 0.06 g/L; its glycerol 0.07 g/L against 1.95 and 1.99 g/L. The model's biomass rises at an average of about 0.20 per hour over the run, where the measured cultures' rose at about 0.30 per hour. The failure is kept as a strict expected failure, the numbers are recorded in `engine1/engine_validation.json` (a test keeps it equal to a fresh run), and the Engine 1 page and the other pages that said "unvalidated" or "not yet compared" now say the model failed validation. No parameter, input rule or tolerance changed.

**Learn, step 11.**

1. The check does what it was designed to do: with a source that gives its numbers as a table, it is cheap and unambiguous, and it found a large disagreement the port-fidelity check could never have found.
2. The ethanol failure is partly timing (the model is slower, so less ethanol exists at 13.25 h) and partly maybe the cited yield, and the two cannot be separated from this comparison. The cited ethanol yield, 0.43 g/g, is above the 0.37 and 0.40 g/g of the two cultures (1.43 and 1.56 mol of ethanol made per mol of glucose used, from the first to the last sample), so a yield difference of up to 15% would remain even at the right speed. This is an observation and not a diagnosis; the pre-registration forbids changing a value because of it.
3. The depletion failure is a dynamics failure: the cited growth values, measured in other media and in an aerated fed-batch, give a slower growth than this anaerobic batch shows. The comparison does not say which value is responsible.
4. Limits that stay with the result: one paper, one lab, a CEN.PK-lineage strain (IME324, whose own genotype row was not read) and not CEN.PK113-7D, a defined medium with ergosterol and Tween 80, pH 5, which the model does not represent. The model's bands understate the real uncertainty, so the band failure is weaker evidence than the percentage failures, which do not depend on the bands.
5. The author of the pre-registration had read the paper's chemostat yield table and the first rows of the data before registering, so the criterion was not blind to the data; it is recorded so a reader can judge.
6. Not verified by the team: the choice of source, the conversion constants (180.16 and 46.07 g/mol; glycerol 92.09 g/mol in the reported trajectories) and the reading of the 'ethanol corrected' column were made by the assistant.

*Page, passes, references and checks (step 11).* The Engine 1 page has a new section, "Compared with a real fermentation", placed before the date-waste section, and its hero notice now reads "Failed validation" with the headline numbers (the notice was cut to fit 800 px high at 1280 px wide after the first version overflowed the existing "whole notice visible" test). The landing card, the glossary state line, the README and the "cannot tell" lists were reworded from "unvalidated" and "not yet compared" to "failed validation". Impeccable passes, run separately. Shape: a brief only: one result table (two quantities, four tests) plus the standard two lines. Craft: rendered at 1280 and 360 px; the notice overflowed 800 px (fixed by shortening it). Polish: the glossary's definition text had grown a dated status sentence that then appeared in every hover, so the status moved out of the definition; one table header showed a doubled entity. Audit: no horizontal scroll at 360 px, no new detector findings. *Cold-reader check, one run on the notice and the section.* Listed, and fixed: "four tests" not enumerated; why 13.25 h; whether 7.6 g/L already has the starting ethanol subtracted; what the band is; where the 10% and 20% limits come from. Listed and not fixed: "kinetics", "CEN.PK family" and "defined medium" are not defined beside the section; "port fidelity" is explained only under "How this was checked". (The reader also called "under a third" an error; 2.36 over 7.60 is 31%, so the page now says "under a third (31%)".) A second run was not made. *Visual references.* New: `engine1-validation-1280/360`. Regenerated because the hero's notice text changed: `engine1-hero-1280/360`. Regenerated for a sub-pixel or whole-pixel shift of unchanged content (the hero above is taller or shorter): `engine1-form-360`, `engine1-optimizer-1280/360`, `engine1-choices-360`, `engine1-values-360`, `engine1-limits-1280/360`, `engine1-datewaste-1280/360`; the form's diff at 1280 px showed the same words outlined at a small offset. `landing-1280` and `landing-360` were regenerated, now as WebP, because the Engine 1 card's sentence is longer (page height 1,669 to 1,718 px at 1280 and 3,378 to 3,434 px at 360). *Tests and sizes.* 704 passed and 11 expected failures, mypy clean over 117 files (an `openpyxl` stub exemption was added to `mypy.ini`; `openpyxl==3.1.5` is already pinned). `.git` 33 MB before the commit.

**Build/Test, step 12: strain-condition simulation (2026-10-19).** Engine 1 can now simulate one Trivellin strain under one of 17 conditions. The ratio is the mean µmax of the strain's replicates that grew divided by the mean µmax of CEN.PK113-7D's three replicates on 20 g/L glucose (0.133082, 0.136436 and 0.136946 1/h in the committed table); the model's µmax is multiplied by it and nothing else changes. Bands: each draw picks one of the strain's replicates and one of CEN.PK113-7D's reference replicates; a replicate the authors flagged as no growth gives a no-growth draw that is counted and left out; every other value is held at its cited value, so the bands show replicate spread and the page says so. The form's defaults are 30 °C, 20 g/L of sugar, 0.1 g/L of yeast, 72 h and 100 draws (the batch form's starting values, the user's to change). *Tests.* The ratio, the replicate set and the k of n count are checked against the table with pandas, independently of the code (5 strains by 8 conditions, plus the three-of-three and one-of-three cases, the three published reference values and the 17 and 12 split with each reason) before anything renders. The HTTP tests check the picker (17 enabled, 12 disabled), the predicted label, the four statements, "No growth" as a result with status 200, a disabled condition refused with its reason beside the field and status 400, the same seed giving the same page, that Strain comparison's page is byte-identical before and after a simulation, and that no module of Strain comparison names the simulation.

*Page, passes and checks (step 12).* The new section sits at the end of the Engine 1 page so that the sections above it do not move. Impeccable passes, run separately. Shape: a brief only: reuse the optimizer section's form pattern and tables; no new chart. Craft: rendered at 1280 and 360 px. Polish: the refusal message said "batch" for a simulation and now says "simulation". Audit: no horizontal scroll at 360 px, every input labelled with an error beside it; a disabled option cannot show a hover, so the reasons are in text under the form. Polish also split the section's long method note in two. After the code review the section also shows a table of the predicted time course (nine times, with the mean growth ratio), because the specification asks to see a time course; there is still no figure, because the existing figure is built around a single batch run, and the bands are given for the end values and the depletion time only.

**Learn, step 12.**

1. The table gives only a plate growth rate; the transfer to a tank is a modelling choice and is labelled as one.
2. Because the model failed its one validation comparison, this simulation inherits that failure. The page says so; the predicted order of strains by finish time is the order of their ratios and carries no more information than the ratios do.
3. Not verified by the team: the reasons for the 12 disabled conditions were written by the assistant from the spec.

*Cold-reader check, one run on the section with a result shown (step 12).* Listed, and fixed: the stray phrase "k of n shown above"; where 0.26 came from (now says it is the mean of the replicates' ratios); the denominator named only as "denominator"; "stressor" and furfural undefined; what "cited" referred to; "middle of the draws" undefined; why the time row counts fewer draws; why the mean-ratio value can lie outside the band. Listed and not fixed (a reviewer also asked for these): "batch kinetics model", "ethanol yield", "substrate inhibition", "random seed" and "draw" are defined by hover in earlier sections and only partly repeated here; "Trivellin et al. 2023" is named without a plain description; "CEN.PK113-7D" is not explained as the model's reference yeast. A second run was not made. *Visual references.* New: `engine1-strain-1280/360` (the new section, at the end of the page, so no other section moved). Full suite 759 passed and 11 expected failures before the final wording change, mypy clean over 121 files.

**Build/Test, step 13: the Lab data app and its fermentation-run comparison (2026-10-19).** Lab data is mounted at `/lab-data/` and in the navigation, as a separate app that imports no engine (ADR-0011). The shell attaches `engine1.bridge.simulate_course` to it, the one named transfer; run on its own the app says there is no simulation. The template is a CSV with `# key: value` lines for conditions and methods and a table of time and concentrations; `labdata/runs.py` defines and validates it with full-sentence errors (a missing line, a non-number, an unknown column, rows out of order, a negative concentration, a file that is not UTF-8 or over 1 MB). The comparison calls the simulation once with the lab's own conditions and reports model minus measured, and the relative difference, for every measured sample of each variable, and the mean size of the difference. If the lab says the culture already held ethanol at time 0, that is taken off the measured ethanol, because the model starts with none, and the page says so. Nothing is fitted. *Tests (seam 4, fermentation runs).* The comparison is unit-tested separately from engine validation, on the real van Aalst et al. 2023 data that step 11 committed and ran (reused only after that): the real second replicate stands in as the "model" for the real first replicate so that no invented number is needed, and the HTTP tests upload the first replicate and check the model column against Engine 1's own simulation of the same conditions. The template's blank form, nine breakages with their sentences, the import boundary (no import of an engine or another app anywhere in `labdata/`) and the standalone message are also tested.

*Page, passes and checks (step 13).* New page, `labdata/templates/index.html`: an opening summary of three sentences, the numbered steps, a table of what the template asks for, the upload form, the result with the recorded conditions and methods, one table per variable, and the "what this means" and "what it cannot tell you" lines. Impeccable passes, run separately. Shape: a brief only: reuse the shell layout, the results table and the evidence labels, no chart. Craft: rendered at 1280 and 360 px with a real run uploaded; the page scrolls no sideways at either width. Polish: the repeated provenance tag on every measured row is noisy but kept, because the rule is a tag on every number. Audit: the file input has a label, the error is announced (role alert) and sits beside the form. *Cold-reader check, one run on the page with a result.* Listed, and fixed: Engine 1 undefined on the page; what calibration is; what fitting means; where the model's values come from; dry weight, HPLC, anaerobic, batch and glycerol unexplained in the template table; the formula of the share column; that 13.25 h is the last time in the file; which table the mean difference belongs to; why the model is run once; the sentence that said the model is not a reference to judge measurements by (now softened). Listed and not fixed: "strain", "medium" and "pH" are only lightly glossed; the template's field names (such as culture_mode) are the file's own names. A second run was not made. *Visual references.* New: `lab-data-1280/360`. Regenerated because the navigation gained a "Lab data" link: `landing-360`, `error-1280/360`, `engine2-1280/360`, `strain-comparison-360` and, for the retired page's reference taken inside the shell, `legacy-engine1-360` and `legacy-engine1-refusal-360` (the last five changed from PNG to WebP, losslessly, which is smaller); each shows the same page with a fourth link in the header. The first attempt put the four links on two rows at 360 px, which moved every section of every page at that width; that was fixed in code (a smaller type size and tighter gaps below 400 px, with the row kept as high as before) and the Engine 1 section references and the other 360 px references then passed unchanged. `landing-1280` and `strain-comparison-1280` passed within the tolerance and were not regenerated.

**Learn, step 13.**

1. Mounting the app on the shell mutates the shared app object (the shell attaches the simulation), so a test of the standalone behaviour must unset it first; this is the cost of attaching rather than importing.
2. The measured column needs unit conversion on the lab's side; the template takes g/L only, which is documented, and no unit is guessed.
3. Not verified by the team: the template's field list and the wording of its guidance were written by the assistant.

**Held-out check result, step 14 (2026-10-20): passed.** The rule, pre-registered in commit 030d10c, fixed in step 4 named LBCM1001, the first of the 24 strain codes by ASCII sort after CENPK7D and ETRED, chosen before its plate or published values were opened. They were opened for the first time in this step, from the same pinned commit (the two upstream files' SHA-256 are now recorded beside the others), and the unchanged criteria were run once. The three 20 g/L glucose wells (H1 to H3) gave 0.124116, 0.132478 and 0.131100 1/h against the published 0.124079, 0.132439 and 0.131063 1/h, differences of +0.03% each (limit 0.5%). All 87 wells' no-growth calls match in both directions (20 no growth, 67 growth), and over the 67 growing wells the largest difference from the published value is 0.04%. The plate has 95 readings, which is inside the 60 to 300 points over which the knot and trace rules were checked. The method was not changed. Limits stated with the result: it is one further strain of the same lab, instrument and cultivation, so it supports the claim "agrees with the published values on three strains' first cultivation" and no more (ADR-0010 states the claim).

**Build/Test, step 14: growth-curve intake, the ratio and the lab row (2026-10-20).** After review, the template also records the lab's growth-rate method (for the record; this page always uses the Trivellin et al. method), blank wells combined with a declared prior subtraction are refused so a blank is never removed twice, and the Engine 1 transfer accepts only CEN.PK113-7D (any punctuation or case of that exact name; the table's code CENPK7D is no longer accepted). `labdata/growth.py` defines a documented template (protocol lines plus a time column and one column per well named `lab_N`, `reference_N` and optionally `blank_N`), validates it with full-sentence errors and computes µmax for every well with `labdata.umax`. The growth ratio is the mean µmax of the strain's wells that grew over the reference's. With a blank, µmax is computed twice, without subtraction (Trivellin's way, and the value for their table) and with the blank's mean taken off at each time; a blank that makes a signal zero or negative is reported for that well and never clipped. The protocol is compared field by field with Trivellin et al.'s (read from their Materials and Methods and their script: Delft medium, 96-well plates, 30 °C, a Growth Profiler 960, the green value, no blank subtraction) and any difference is named. The ratio feeds Engine 1 only when the reference is CEN.PK113-7D (a link on the page and `/engine1/strain-lab`); a lab row appears in Strain comparison in its own panel and is read by nothing in the comparison (ADR-0012). *Tests.* The ratio is checked against the ratio of the authors' published µmax of the same real wells (within 0.2%), for a plate with all wells growing, with one well not growing, and with none growing; the blank both ways against a direct fit of the subtracted signal (the authors had no blank wells, so a scaled copy of the no-growth wells stands in, named as such in the test); the refusals and sentences; the protocol check; the CEN.PK-only rule; the transfers to Engine 1 (predicted, tagged from your data) and Strain comparison (the ranked-table section byte-identical with and without the row (one phenotype, two conditions), the different-protocol flag, refusals of a damaged address).

*Page, passes and checks (step 14).* Two pages change: Lab data (a new section) and Strain comparison (the lab panel, which appears only when a lab row is handed over, so its page is otherwise identical); the Engine 1 strain section gains the lab card when one is handed over. Impeccable passes, run separately. Shape: a brief only: reuse the results table, the evidence labels and the optimizer's form pattern; no chart. Craft: rendered at 1280 and 360 px with a real plate uploaded and the two transfers followed; no sideways scroll on any of the three pages. Polish: the first Strain comparison panel read "Different protocol Different protocol, not directly comparable" (the label and the sentence repeated each other), so the label now carries the phrase; the label "temperature c" came from a field name and now reads "temperature". Audit: every input is labelled with its error beside it, the file input has a label, and the flag is a text label with a colour marker. *Cold-reader check, one run on the three parts' text.* Listed, and fixed: Trivellin et al. never introduced; spline, logarithm, r², the 0.7 and 0.985 settings, green value, Delft medium and blank unexplained; why a well can grow with and without a blank subtracted; "0 of 3 did not grow" wording; the tautology "reference strain CEN.PK113-7D is CEN.PK113-7D"; "average rank" and "robustness number" in the lab panel; why three strains were checked; a grammar slip in the Engine 1 card. Listed and not fixed: Ethanol Red and LBCM1001 are named without explanation; "strain-condition simulation", "random seed" and "number of draws" in the Engine 1 card are defined by hover elsewhere on that page; YPD is used only as an example; the mean in the example table cannot be checked from the two wells that were quoted to the reader (all wells appear on the real page). A second run was not made. *Visual references.* Regenerated for the Lab data page (`lab-data-1280/360`, which gained the growth section). The Strain comparison and Engine 1 pages are unchanged in their default state, and their references were not regenerated.

**Learn, step 14.**

1. The held-out check passing on the first strain not used in development is a better argument for the method than the two development strains were, but it is one strain.
2. Trivellin et al.'s protocol could be read in full from their open methods, so the "different protocol" flag compares against stated facts and not a guess. A lab that matches on every field is still told that matching does not guarantee the same behaviour.
3. A ratio between two strains on one plate does not remove the effect of the lab's medium and instrument on the strain's growth; it removes only what the two strains share.
4. Not verified by the team: the protocol facts were read by the assistant from the open methods; the template's field list is the assistant's.

**Build/Test, step 15: RT-qPCR from raw Ct (2026-10-20).** Lab data now takes the raw Ct values of any gene panel in a documented template (`sample_type, sample, gene, replicate, ct`, with `no_rt` and `no_template` controls, and optional efficiency and systematic-name lines), a list of reference genes and a calibrator, and works out fold changes by three methods, each from its paper's formula (`labdata/qpcr.py`). *What could and could not be read.* Pfaffl (2001) and Vandesompele et al. (2002) were read in full text. Livak and Schmittgen (2001) is behind a paywall and could not be read, so its worked example is not reconstructed, no sentence of it is quoted, and no uncertainty is shown for a 2^-ΔΔCt fold change; the formula is the standard statement of the method and is tested against Pfaffl's equation with both efficiencies 2. Vandesompele's raw values could not be downloaded, so its Table 3 rankings are not reproduced and M and V are tested against their definitions. MIQE (Bustin et al. 2009) is cited only for the requirement of the two controls. *Tests (seam 4).* The Pfaffl ratio is checked against the ratios printed in his Table 3: ten of the twelve agree within 0.1%. We could not reproduce the other two (TyrA and PyrB at 4.0 ng of reference gene: our 62.316 against the printed 62.102, 0.34%, and our 0.040504 against the printed 0.04031, 0.48%, on our reading of which Table 2 ΔCP goes with each row; arithmetic in `docs/SOURCES.md`), so they are kept as a strict expected failure; nothing in our code was changed for them. The whole pipeline reproduces Pfaffl's 58.625 from his Table 2 crossing points (58.6). The geometric mean, M (zero for two ideal genes, larger for a noisy one, equal to the mean pairwise standard deviation of the log2 ratios) and V (refused below three genes and without a further gene) are tested on cases whose answer follows from the definitions. *The join to Engine 2.* Engine 2 gained a comparison page, `/engine2/lab-genes`, that reads the fold changes from the address and shows them in separate columns beside its own reference data for the same genes (the R64 description and the literature catalogue), joined on the systematic name; it does not rank and does not compare with an RNA-seq upload. *Quality checks.* The replicate-spread, high-Ct and control-gap checks use only limits the lab types in (no cited source gives one) and stay off, with a statement, until then; a missing reference gene and a control that gave any Ct always flag, in full sentences saying what to do; a missing control is noted.

*Page, passes and checks (step 15).* New section on the Lab data page and a new Engine 2 page. Impeccable passes, run separately. Shape: a brief only: reuse the results table, evidence labels and the form pattern; no chart. Craft: rendered at 1280 and 360 px with a real run and the join followed; no sideways scroll on either page. Polish: the Engine 2 page said "1 genes" and its "what this means" lines had lost their style, both fixed; the Engine 2 layout's "Candidate genes" heading is Engine 2's own and was left. Audit: every input is labelled, the file input has a label, errors are announced beside the form, flags are text with a colour marker. *Cold-reader check, one run on both pages' text.* Listed, and fixed: geometric mean, relative quantity, ΔCt and ΔΔCt, why 2 means 100%, no-RT and no-template controls, systematic name, M and V, why only the first reference gene is used for two methods, why two columns can match, which efficiencies were used and where they came from (now a table), "calibrator" against "control" in one example, Engine 2 not introduced, SGD and "primary". Listed and not fixed: the catalogue text ("KF-7", "43C/150g/L") is quoted verbatim from the literature catalogue and not reworded; why a Ct limit or a control gap matters is not explained beyond the check's name; "M9" as a sample name comes from the test data. A second run was not made. *Visual references.* Regenerated for the Lab data page (`lab-data-1280/360`); the Engine 2 page's default state is unchanged and the new page has no reference.

**Learn, step 15.**

1. Two of the twelve ratios printed in a 2001 methods paper do not follow its own formula, which only a test against the printed numbers could show.
2. A paywall decides what can be claimed: the method used most widely (2^-ΔΔCt) is the one whose paper could not be read, so the page says what it assumes without a quotation and shows no error bar for it.
3. A qPCR fold change is a ratio of messages, and the page says it is not a yield.
4. Not verified by the team: the template's field list, the choice to compute the 2^-ΔΔCt fold against the first reference gene only, and the use of the Pfaffl CV as the replicate-variation display were made by the assistant.

**Build/Test, step 16: primer and sequence check (2026-10-20).** The prototype's sequence tools were ported to Python (`labdata/sequence/`) with its design kept: banded Gotoh alignment with affine gaps, variant calling that merges a gap run into one event, protein consequence with the prototype's categories, primer checking with the 3′-end arithmetic made explicit for both orientations, and gene finding by 16-base word votes. Its regression tests were ported and run on real data: every gene is a real Ensembl record, a mutant is a real gene with one named planted defect, and a flank is the real coding sequence of an unrelated gene, so none of the prototype's invented toy sequences remain. Added tests for each case the prototype's own changelog calls a bug fixed before handover: an early stop lost to a longer downstream frame (four genes), a truncation inside a whole-gene contig, a lost stop codon read as benign, a partial read read as a shortened gene (and a real internal deletion not read as partial), and the 3′-end distance for forward and reverse primers. *The reference.* `make reference` downloads Ensembl Genomes Fungi release 63 (3,801,332 bytes) and stops unless its SHA-256 is `159651a0…d296d`, the value the prototype recorded and a fresh download reproduced; without it the page says the reference is not installed and how to install it; a network-marked test verifies the checksum (run once: passed). *The off-target scan* (new) compares a primer with every coding sequence at once in both orientations, allowing the number of mismatches the lab chooses (no built-in value) and reporting each mismatch's distance from the 3′ end; it is tested against a base-by-base implementation written in the test file, for all 24 team primers, on real data. *Findings.* (1) The HXT7 forward primer has a perfect site in HXT6 and the reverse primer one with a single mismatch six bases from its 3′ end, which the team's own note on that pair had warned of; the page shows it. (2) With real paralogues in the gene list, the word search of the prototype reported ADH2 as a second gene found in an assembly that holds only ADH1, because the two share conserved stretches; the prototype's 13-gene panel had no paralogues and never met this. The better-matching gene now keeps the stretch and the other is listed as not reported. (3) The team's panel genes and the paralogue families are all contiguous (no intron), which the assembly search needs. *The subset.* 37 Ensembl records copied unmodified, with the build script stopping if a listed gene is missing or duplicated, and the full file's checksum recorded; HXT12 has no coding-sequence record in this release and is not in the subset.

*Page, passes and checks (step 16).* New section on the Lab data page. Impeccable passes, run separately. Shape: a brief only: reuse the results table, the form pattern and the labels; no chart. Craft: rendered at 1280 and 360 px with two primer pairs and a planted-stop isolate; no sideways scroll. Polish: the isolate heading sat tight against the table above it and now has its own section. Audit: every input is labelled, errors are announced, flags are text with a colour marker. The visual tests point the page at the committed subset so the reference line is the same on every machine. *Cold-reader check, one run on the section's text.* Listed, and fixed: PCR, off-target site and "false signal", the 3′ and 5′ ends, assembly, FASTA, isolate, reference, the SHA-256, coding sequence, promoter and untranslated region, the earlier prototype, what Clean and Check mean, what "base 503" counts from, "same" and "opposite" strand reading, amino-acid changes and mass, which gene a primer sentence refers to, why a gene list is optional, what "37" is, and a contradiction between "no cut-off" and the five-base flag. Listed and not fixed: the ADH1 and HXT7 primer sequences were abbreviated in the text the reader saw (they are in full on the page); the 99.7% identity and the gene length are not explained beside the figure. A second run was not made. *Visual references.* Regenerated for the Lab data page.

**Learn, step 16.**

1. A port is only as good as the data it is tested on: replacing the toy genes with real ones found nothing wrong in the prototype's code but showed that its gene finder was never tested with related genes.
2. A primer clean against its own gene is not clean against the genome: the team's own HXT7 pair is the example.
3. The five-base rule for a critical 3′ mismatch is the prototype's choice, and the page says it comes from no paper.
4. Not verified by the team: the choice of the 37 genes in the subset, the paralogue rule, and the input limits (10 to 60 bases per primer, 0 to 6 mismatches) were made by the assistant.

**Build/Test, step 17: README, fonts, Zenodo package and review leftovers (2026-10-20).** *README.* The iGEM template text was removed and the description, installation, usage, contributing, authors and licence sections were written for this project; the AI disclosure, attributions and datasets sections were kept. The font list differed between places: the README's tools list named Inter and Source Serif 4 while the shell ships Fraunces, Source Serif 4 and IBM Plex Sans (all SIL OFL 1.1, with their licences beside them, installed from the pinned `@fontsource-variable` packages); every place now names the shipped three, and a test checks the README, `DESIGN.md` and the font folder against each other. *Engine 2's data from a clean clone.* Three files are needed and are not in git: `R64.csv` (2,421,455 bytes), `sgd.gaf` (24,550,099 bytes) and `literature_gene_catalog (2).csv` (8,703 bytes), each listed with its SHA-256, source and licence in DATA.md. The ticket's text assumed the literature catalogue was already in the repository; it is not (only a subset fixture is), so it is listed with the other two. *The team's Zenodo draft.* Compared by file name from the ticket's description of it (the draft's files are not on this machine and no token was requested, so no checksum could be compared): `Metadata.zip` holds `ethanol_yield.csv` and `R64.csv`, so `R64.csv` is probably there; `sgd.gaf` and the catalogue are missing; the other three zips hold RNA-seq inputs that a clean clone does not need. The upload-ready folder (`~/synova-zenodo-engine2/`, built by `scripts/build_zenodo_package.py`) holds the two missing files with a manifest that also lists `R64.csv` as "compare with the draft first". *The fixture build.* It now downloads `sgd.gaf` from the Gene Ontology archive's release 2026-05-19, found by trying the archive's releases until one decompressed to the project's exact file (checksum `e70470bd…`); a fresh run with the file absent reproduced all 14 committed fixtures byte for byte. The archive refuses Python's default user agent, so the request names the project. `R64.csv` is a BioMart export with no versioned address, and the catalogue is the team's own file, so a clean clone still needs them from the deposit: this part is **not finished** and is stated so in DATA.md and the requirements document, with the placeholder [TODO: Zenodo DOI]. *Review findings.* The independent review of the prototype and this repository, read again for this ticket: fixed in earlier tickets (the mass-balance and Gay-Lussac guards; conditions recorded for every parameter; primers tested against the whole reference; the flat-objective refusal; the sensitivity view marking unsourced inputs; CEN.PK113-7D's own cardinal triple and the microtiter-plate provenance; the stoichiometry claim about Ahmad checked and not supported; the paper's pH 4 and its 15% v/v noted; the Engine 2 data files, in this ticket). Recorded, not fixed, with the reason: (1) the retired engine's `SUGAR_G_PER_100G_TO_G_PER_L = 10` reads a mass basis as a volume basis: the engine is retired, in `legacy/`, no longer served, and its code is kept unchanged as the record, so the unit error is noted here and not corrected; (2) a machine-checkable "representability" field on every output, with a test that no page combines evidence classes: the pages keep the classes apart by their labels and tests check the labels, but no automated check of a rendering path exists; building one is future work; (3) a duplicate instruction file, `Claude/CLAUDE.md`, from before the current `CLAUDE.md`: left as it is for the team to remove or keep.

**Learn, step 17.**

1. A template's sentences survive in a README because nobody searches for them; a test that looks for the template's phrases is cheap.
2. A file the team calls "the same" in two places may not be: the archived Gene Ontology release that matches the local annotation file byte for byte was found only by checking each archived release, not by its date.
3. Some inputs have no stable address (a BioMart export, the team's own file); the honest fix is a deposit, which needs a person.
4. Not verified by the team: the licence of the literature catalogue (left as [TODO]), the comparison with the Zenodo draft (by name only), and the README text.

---

## 23. The project broke its own no-synthetic-data rule in its tests (2026-10-19)

**Design.** The project's rule is that no data is synthetic, and that the rule covers test data. Engine 2's tests did not follow it. Its fixtures were invented from the first commits: genes called "Test gene one", made-up counts for 200 invented genes, a GAF file whose own header said "Synthetic fixture ... not the real SGD GAF", and a catalogue citing "Test et al. 2025 Test Journal" with a placeholder DOI. Nothing noticed the breach, because no test enforced the rule. Two early specs had also written the choice down as a design decision. The input-stage spec said "Fixtures are small synthetic files committed alongside the tests", and the layers spec said "Reference data is synthetic and committed with the tests". The two example files offered to visitors on the Engine 2 page were copies of those fixtures, labelled "a synthetic test file". The rebuild plan asked for an audit of every fixture in every app, and this cycle records it.

The method was to list every file under the test directories and every file offered to visitors, and every test module that builds its own data, and to class each item as **real**, **real with one named defect**, or **synthetic**. A fourth class, **not data**, covers inputs that are settings or strings and not observations: a sugar type and concentration typed into a calculator, a process temperature, a set of conditions picked in a form, a text string tested against a typography rule, or a hostile string whose purpose is to be shown as text. The target was that nothing remains in the synthetic class.

**The audit.**

| Item | Class before | What was done | Class now |
|---|---|---|---|
| `clean_standard_input_200x6.csv` (Engine 2; also a visitor example) | synthetic: 200 invented genes, invented counts | replaced by 200 genes of real read counts, three wild-type and three snf2-deletion replicates (Schurch et al. 2016) | real |
| `precomputed_ranked_genes_3x2.csv` (Engine 2; also a visitor example) | synthetic: five rows, invented values, a made-up identifier | replaced by real DESeq2 results computed from the real counts | real, derived |
| `wide_multicontrast_5x2.csv` | synthetic | replaced by real results for two contrasts that share a reference | real, derived |
| `no_recognisable_contrasts.csv` | synthetic | the real results table with its columns renamed | real with one defect |
| `duplicate_sample_ids_2x3.csv` | synthetic | real counts with one sample column renamed to duplicate another | real with one defect |
| `non_integer_counts_2x2.csv` | synthetic | real counts with one count written as a decimal | real with one defect |
| `legacy_group_hint_2x3.csv` | synthetic | real counts with the legacy group-hint row above the header | real with one defect |
| `r64_annotation.csv` | synthetic: invented descriptions and coordinates, and a gene symbol attached to the wrong identifier | real R64 rows for the 200 genes | real subset |
| `sgd_annotation.gaf` | synthetic (its own header said so) | real GAF rows for the six checked terms and for one ambiguous gene | real subset |
| `literature_catalog.csv` | synthetic: a placeholder paper, placeholder DOIs, and CRZ1 attached to the wrong identifier | four real rows of the team's literature catalogue, unchanged | real subset |
| `shell/static/examples/*.csv` (two files shown to visitors) | synthetic, labelled as such on the page | byte-for-byte copies of the two real files above; the page now says what they are | real |
| `tests/strains/fixtures/trivellin_robustness_upstream*.csv` | real: output of the upstream authors' own R scripts | unchanged; its provenance now states a class, a source and a licence | real |
| Engine 2 tests: 39 layer tests with inline gene rows | synthetic: invented genes, fold changes and p-values | every row is a real DESeq2 row looked up by gene; reference values are real rows | real |
| Engine 2 tests: raw-counts flow, precomputed flow, upload store | synthetic: invented sample names, genes and counts of rows | real sample names and genes; expected results from an independent pydeseq2 run | real |
| Engine 2 tests: escaping tests | invented placeholder gene and values around hostile strings | the hostile strings are kept (they are the point) and attached to a real row | real with one defect |
| Two tests posting an inline made-up upload (`G1,1.5,2`) | synthetic | the real counts with one decimal count | real with one defect |
| Strain comparison tests: two hand-typed hint rows (one with the status "made-up") | synthetic | a real hint row with one field changed, built at test time | real with one defect |
| Strain comparison tests: Trivellin table, robustness fixture, heatmap | real | unchanged | real |
| Strain comparison and shell tests: sugar type and concentration, process temperature, conditions chosen, typography strings, expected well lists from the paper's own preprocessing | not data | unchanged; the well lists are documented in `docs/DATA.md` | not data / real |
| Retired Engine 1 tests (`tests/legacy`, ten modules; itemised below) | not data: the engine's own cited parameters and grids a user would type | unchanged | not data |
| Visual reference images | screenshots, not data | regenerated only where a page changed | not data |

**Result.** In a fresh environment built by `make install` from the system Python 3.12.15, whose 159 installed packages match the pins exactly, `make test` gives 490 passed and 2 expected failures (the retired engine's recorded date-waste failure), and mypy is clean over 91 files. Before the fixture work, at the end of the previous step, the same suite gave 466 passed and 2 expected failures. `make reproduce` exits cleanly. Rebuilding the fixtures from their pinned sources reproduces every checksum exactly.

**The test modules, one by one.** The audit table groups tests by what they use. This table lists every module that builds or reads data, so nothing is hidden inside a group row. "Not data" means the module's inputs are settings a user would type, cited parameters, or strings tested against a rule, and none is an observation presented as one.

| Module | What it feeds the code | Class |
|---|---|---|
| `tests/engine2/test_layers_stub.py` | real DESeq2 rows looked up by gene; real R64, GAF and catalogue rows; three real-with-one-defect fixtures | real, real with one defect |
| `tests/engine2/test_defect_fixtures_catch_faults.py` | the same real rows and defect fixtures, with the engine broken on purpose | real, real with one defect |
| `tests/engine2/test_raw_counts_flow.py` | the real counts, and three real-with-one-defect uploads | real, real with one defect |
| `tests/engine2/test_precomputed_flow.py` | the real DESeq2 tables, one real-with-one-defect upload, one defect catalogue | real, real with one defect |
| `tests/engine2/test_rendering_escaping.py` | the real SNF2 row with a hostile string in one field | real with one defect |
| `tests/engine2/test_upload_store.py` | the real sample names | real |
| `tests/engine2/test_engine2_standalone.py`, `tests/shell/test_assets.py` | the two real example files | real |
| `tests/test_standalone_links.py`, `tests/visual/test_engine2_flow.py` | the real example files and the real counts with one decimal count | real, real with one defect |
| `tests/test_fixtures_are_real.py` | the fixture files and their provenance | real |
| `tests/strains/test_trivellin_table.py` | the committed Trivellin table; well lists from the authors' own preprocessing, documented in `docs/DATA.md` | real |
| `tests/strain_comparison/test_heatmap.py`, `test_robustness.py`, `test_strain_comparison_http.py` | the committed Trivellin table and the upstream robustness fixture | real |
| `tests/strain_comparison/test_gaps.py` | a sugar type, a concentration and a process temperature typed into a calculator | not data |
| `tests/strain_comparison/test_profiles.py`, `test_export.py` | the project's real hints file, with one field changed in two tests | real, real with one defect |
| `tests/shell/test_shell.py`, `tests/test_typography.py`, `tests/test_process_context.py` | pages, a typography string, and the retired engine's own parameters | not data |
| `tests/shell/test_engine1_page.py` | the recorded finding that the page shows, which a test re-derives from the retired engine | model output, recorded |
| `tests/legacy/engine1/test_engine1_parameters.py`, `test_date_waste_validation.py` | the retired engine's cited parameters and the one published study's three fields | real |
| `tests/legacy/engine1/test_app.py`, `test_grid_sweep.py`, `test_request_validation.py`, `test_presentation.py`, `test_engine1_form_via_shell.py`, `test_engine1_standalone.py` | grids of temperature, sugar and inoculum, which are settings a user would type, and the retired engine's own output | not data |
| `tests/legacy/engine1/test_mass_accounting_finding.py` | the retired engine's output and the recorded finding | model output, recorded |
| `tests/visual/*` | screenshots and pages | not data |

The only change to product code in this cycle outside the Engine 2 page is a docstring in `engine2/annotation.py` that still said the tests used synthetic fixtures. It changes no behaviour.

**Build/Test.** All the Engine 2 fixtures are now written by one script, `tests/engine2/build_fixtures.py`, from inputs pinned by SHA-256, with each file registered in `tests/engine2/fixtures/PROVENANCE.json` with its class, source, licence and checksum. The counts are from the repository `bartongroup/profDGE48`, whose licence is MIT, with the article under CC BY 4.0 and the raw reads public at the European Nucleotide Archive. The reference rows are from R64 (Ensembl, with SGD descriptions) and the SGD gene association file (Gene Ontology Consortium, CC BY 4.0). The licence of each was read at its source on 2026-10-19 and is quoted in `docs/DATA.md`, which also records a residual judgement about the count table (the MIT text refers to software and documentation), accepted by the team as low-risk on 2026-10-19. The decision to commit these small real subsets, an extension of the exception ADR-0007 made for the Trivellin table, is ADR-0009.

The genes were chosen for what the tests need, and the build script validates each choice against the real data and stops if a source ever stops supporting it. A test, `tests/test_fixtures_are_real.py`, fails the suite if a fixture is unregistered, if a checksum no longer matches, if a defect fixture does not name its real base file, or if a marker of the old invented data returns. It was checked by hand, on the day it was written, to fail on an added unregistered file, on a tampered checksum and on a planted old marker. That check was not kept as a test. Every Engine 2 test was ported with its name and the strength of its assertions kept, and where a test now compares the engine with a number, the number comes from an independent source: the raw-counts result is compared with a direct pydeseq2 run recorded at build time, and the knocked-out gene SNF2 must fall, which the data supply.

*The product page.* The example notes on the Engine 2 page, and the note shown on the results page after an example is used, said "a synthetic test file" and "placeholders, not real biology". They now say what the example is: an example, not the project's own experiment, drawn from a published experiment, with the 200 genes a selection from roughly 7,000. A fresh cold reader found one problem of accuracy in the first rewrite, which called the precomputed example "real results from published data" when the project computed those results itself from the published read counts. That was corrected, together with the unexplained terms it found (read counts, replicates, SGD, the catalogue) and a missing disclaimer on two of the three notes. Findings about the rest of that page, which this cycle did not rewrite, are recorded as open: Engine 1, Engine 2 and Strain comparison are never defined there, and RNA-seq, contrast, reference group, DESeq2, adjusted p-value and the other column names are unexplained. The two Engine 2 reference images were regenerated and no other: the page is 55 px taller at 1280 px wide (1212 to 1267) and 81 px taller at 360 px wide (1823 to 1904), identical above y = 898 and y = 1401 respectively, because the example note under the upload buttons is longer and wraps to more lines.

**Learn.**

1. Two specs chose synthetic fixtures on purpose, and the product labelled them honestly, so the breach was a decision that nobody revisited. A rule that no test enforces is forgotten, which is why this cycle adds the guard test as well as the new files.
2. Engine 2 behaves correctly on real data. The 39 layer tests passed on real genes with their logic unchanged, the raw-counts path reproduced an independently computed result exactly (the same 33 significant genes, with SNF2 shown as falling; the independent run gives it a log2 fold change of about −7.5), and no engine defect was found. That is a stronger statement than the old tests could make, because the old values had been chosen to fit.
3. The invented fixtures were wrong about real biology. They attached CRZ1 to the identifier YAL001C (CRZ1 is YNL027W) and EFB1 to YAL003C (the real identifier is YAL003W). A reader who trusted the fixtures would have learned false things. The real catalogue entry for the unnamed gene YOL162W is a knockout that "was not consistently improved", and that real result now appears in the integration test and the example.
4. Real data lacks several cases the old tests assumed. The real GAF has no NOT-qualified annotation of the six checked terms and no ambiguous row that carries one. The real R64 has no gene without coordinates, no real mitochondrial gene is significant, and none of the six secondary catalogue entries is significant. Each needed a fixture with one named defect. A defect fixture is only worth having if a broken engine behaves differently on it, so `tests/engine2/test_defect_fixtures_catch_faults.py` breaks the engine on purpose in three ways (an ambiguous row indexed under its first name, the NOT qualifier ignored, and every catalogue entry read as primary) and checks that each fault shows on its fixture. The same file's counterpart, `test_layers_stub.py`, checks the correct behaviour on the same fixtures.
5. A run in a clean environment found a defect that the earlier runs could not. `make reproduce` had stopped working when the retired Engine 1 moved to `legacy/`, because its last step still named the old test path, and pytest reported a usage error for the missing file. Earlier runs used an environment that was not built by `make install`, and `make reproduce` had not been run since the move. It now runs the retired engine's check from its new location and exits cleanly.
6. The fixtures are 200 genes, so they show that the engine is correct on real genes and say nothing about performance on a whole genome. The fixtures cannot be rebuilt without the project's local reference files, which are not yet on Zenodo, though the committed files and their checksums let anyone run the suite. The licence reading for the count table is a judgement, which the team accepted as low-risk on 2026-10-19. Defect fixtures are allowed by the rule as written, and each is recorded.

**Build/Test, step 7: modelling choices and their sensitivity (2026-10-19).**

*The search.* Ki,S, nx, np and kd, the four values the prototype labels as assumptions, were searched for a primary source with eleven searches (seven in PubMed, four in Consensus) and two attempts to fetch a publisher page, all on 2026-10-19 and all with AI assistance. The stopping rule was written down in the log: search each value in both, follow up only papers that bear on it directly, and stop when new searches return only papers already seen or papers about other organisms or quantities. Four of the seven PubMed searches returned zero results (the long queries required every word to match), and both page fetches were refused with HTTP 403. The log, with every search and what it returned, is `docs/research/engine1-modelling-choices-source-search.md`. No search found a paper whose reachable text gives any of the four for CEN.PK113-7D or for this model's use, so all four stay modelling choices and are listed as open rule failures F1 to F4 in `docs/IGEM_REQUIREMENTS.md`. Only abstracts were read: the values that the papers' tables may hold are unknown, not absent, and the log says that a reader with access to Luong (1985), Ghose and Tyagi (1979) and Papagianni et al. (2007) could settle nx, np and Ki,S quickly.

*Records changed, and one judgement for the team.* The abstract of Ghose and Tyagi (1979), read in a Consensus result, reports a straight line for growth and for ethanol production in strain NRRL-Y-132. That moved nx and np from "source not reached" to "abstract only" and added the strain and the conditions the abstract does not state. We did not treat nx = 1 as sourced, because the strain differs, the abstract gives no conditions, and the abstract of Luong (1985) writes the same relation with an exponent for another strain without giving its value. For np the abstract's line is for ethanol production, which is a different quantity from the upkeep term that np multiplies in this model, so it does not bear on np's value at all. The nx decision is a judgement the team can overturn. If it does, nx would be tagged "From a paper" at abstract-only level with its mismatch note. The page counts moved from 9 full text, 3 abstract only, 2 source not reached and 1 no source to 9, 5, 0 and 1, and the rows with a warning from 12 to 14 of 15.

*Sensitivity.* `engine1/sensitivity.py` moves each of the four values on its own to 80% and to 120% of the value the run uses, with everything else held, solves the batch again at the user's conditions and reports three outputs: the time until the sugar is used up, the ethanol at the end and the yeast at the end. It follows the one-at-a-time pattern of the prototype's cost sensitivity, which moves each input by a fraction and shows no swing for an input at zero; the prototype uses 30% and this uses 20%, the figure the team chose for this ticket. At the page's default run (30 °C, 100 g/L sugar, 0.1 g/L yeast, 72 h) the time until the sugar is used up is 26.2 h; Ki,S moved down and up gives 28.0 and 25.0 h, nx gives 25.4 and 27.1 h, and np gives 26.2 and 26.2 h. The ethanol at the end (43.0 g/L) and the yeast at the end (9.1 g/L) do not move at one decimal for any of them. Ethanol cannot move in a batch that finishes, because the model ties it to the sugar used and the cited yield, so the table cannot show whether a choice changes the amount of ethanol, and says so. The yeast at the end is a little below the yeast yield times the sugar because part of the sugar goes to upkeep. That np has no visible effect at these conditions is an observation and is not explained; the 20% is a comparison size and not a published uncertainty, and the page says both.

*kd.* The death-rate field has no default. Blank keeps zero, and the kd row reads "not computed" with the reason in a sentence, because 20% of zero is zero. A rate the user enters is used for the whole run, tagged "Your setting" in the values table and the sensitivity row and announced above the result, and its row is moved by 20% around that rate. A rate of exactly 0 is accepted and still not computed, with its own sentence. A negative rate and a value that is not a number are refused beside the field and never adjusted.

*Tests.* `tests/engine1/test_sensitivity.py` (11 tests) checks each row against a direct run of the simulate seam with the one value changed, the direction the equations fix for nx, the kd cases, and a run where the sugar is not used up. Nine new tests on the HTTP seam check the section, the table, kd with and without a value, a negative and a non-numeric rate, and the run where no depletion time exists. The existing record and page tests were updated for the new levels and counts, and none was loosened. At the end, in a fresh environment built by `make install` from the system Python 3.12.15 (outside the repository), `make test` gave 623 passed and 8 expected failures (the retired engine's date-waste check and the other documented strict failures), with the browser tests running, and mypy is clean over 110 files. `make reproduce` exits cleanly.

*Impeccable passes, run separately.* Shape: a brief only. The session could not take answers, so the assumptions were stated: Operate mode; a section always shown before the values table and a table shown after a prediction; the shared results table and the provenance tags and nothing bespoke; nothing collapsed; the build came before the brief, so the check against DESIGN.md was retrospective. Craft: rendered at 1280 and 360 px. It found a sentence beginning with a capitalised parameter name, nine rows that repeated the full parameter name (now the full name once and "Ki,S, continued" after), "not computed" under "As run" for kd, tight spacing between the lead and the note, and an empty "Where it comes from" cell in the stacked layout (now "Same as the row above"). The first 360 px capture was blank, which was the scroll-reveal animation and not a layout fault. Polish: the copy was re-read for sense and found one factual error of mine, the description of nx, which said a bigger exponent keeps growth high for longer; the equation says the opposite, so it was rewritten to match it (the test of direction at the seam agrees). The label "production" for np was also wrong and was renamed "the sugar used for upkeep". Audit: the detector found the same 2 pre-existing issues (a side-tab border and the pinned Fraunces face); no horizontal scroll at 360 or 1280 px; both new tables sit in a focusable, labelled scroll region; the new input is 44 px tall and shows a 2 px focus outline; the chips are 44 px and the inline term triggers are 20 px, the page's existing pattern. My contrast script reported 1.7:1 for the file path in a code chip, which was a false positive (the chip's own translucent fill was not composited); the cream on the blue is well above 4.5:1. Recorded and not fixed: the stacked phone layout drops native table semantics in some browser and screen-reader pairs.

*Cold-reader check, three runs.* Each run got the visible text of the changed regions with the hover definitions inline, from a fresh agent with no tools and no code. Run 1 listed, and we fixed: np described three different ways; "closed batch" never explained; "the table of effects below" pointing at nothing; the long definition of "modelling choice"; the claim "no source gives" stated more broadly than the search supports; "third strain" for Luong; the placement of nx's straight line; and "spread". Run 2 listed, and we fixed: "the two rows that do not move" (it is six); the Ki,S label contradicting its explanation; "no change" read as "no effect"; the missing yield values; "1/h" unexplained; "open rule failure" without the rule; the unstated number of searches; and the unclear column headers (they said "Choice 20% lower"; they now say "moved down" and "moved up" so the figure comes from one place). Run 3 listed, and we fixed: the yeast at the end explained as set by sugar and yield alone (it also depends on upkeep, which is why 9.1 and not 9.4), "used up" not defined, the databases not named, the strain not described, "finished" not defined and an ambiguous "difference". It also listed items we did not change: the text of the "Aerated fed-batch" and "Check the conditions" labels and of "Ks" in the closing note (written in ticket 05, open for the whole-site check); "Assumed is not a source" and the pop-up's reference to a requirements document; the tag "Modelling choice" saying no source gives a value although a paper is cited for three of them (the page explains this in the closing note, and the tag's text is shared with other pages); and whether "level" and "constant" for Ki,S are clear to a lay reader. A fourth run was not made.

*Code review.* Two reviewers ran in parallel on the uncommitted change. On the spec axis they found: the search log counted Thatipamala (1992) among the papers its searches found, although it came from ticket 05 (corrected); "four abstracts" where five were listed (corrected); "thirteen searches in two databases" for eleven searches and two fetches (corrected); a rationale on np that the log did not support, "set equal to nx so that the model has one straight-line shape", which was removed; and a typed rate of 0 that gave the generic reason (it now has its own). On the standards axis they found hard-coded "20%" in two labels and a style sheet, which the page now takes from the one constant or avoids; a repeated read of the config; a colon and an announcing phrase in the new text; one very long paragraph (now two); and a duplicated style rule. All were fixed. They also listed structural smells that we did not change, as judgement calls: `SensitivityRow` carries four optional fields that travel together, the view rows are string-keyed dictionaries, `view.py` now holds the prose of the choices, and adding a fifth choice would touch several places. The numbers in the sensitivity module were checked and found correct.

*Visual references.* The Engine 1 page changed, so its sections were regenerated once, as lossless WebP, in a single run at the end. Form: the death-rate field made it taller (998 to 1358 px at 1280 wide, 1873 to 2340 px at 360). Choices: new, for the new section (1182 px at 1280, the first 1500 px at 360). Values: the first 1500 px differ in the counts sentence ("5 in its abstract only, 0 cite a paper that could not be reached") and in the np label and the warnings on nx and np. Limits: **the text of this section did not change**. Its reference failed because content above it moved it by a fraction of a pixel, which shifted its text by one row of pixels (0.33% of pixels at 1280, 8.4% at 360). I first tried to fix this in the capture code by rounding the clip to whole pixels, which broke the unchanged hero reference at 360 px, so that change was reverted. Limits was regenerated as the page changed. The hero was not regenerated and passes. The sensitivity table appears only after a prediction, so no reference covers it.

*Repository size after this ticket.* `.git` is 31 MB (`du -sh`), with the pack at 30.60 MiB after `git gc`, against 30.13 MiB after ticket 06: this ticket added 0.47 MiB. The new and regenerated reference images are 0.38 MiB in all (the new choices section 0.14 MiB, the form 0.10 MiB, the values 0.13 MiB and the limits 0.06 MiB, each at both widths), and the rest is text. The PNG history of 26.94 MiB is fixed. Projection to ticket 18, 11 tickets from here: central case, about +0.6 MiB for each ticket that changes the Engine 1 page and 0.2 MiB for each that does not, with the Lab data pages adding about 0.4 MiB, giving about **37 MB**. Worst case, every ticket regenerates every Engine 1 section and another page (about 1.2 MiB), giving about **44 MB**, which is under the 45 MB line the team set and above the 40 MB line at which work stops and the team is told.

**Learn, step 7.**

1. The search found nothing that gives any of the four values, and the useful result is the log, which says what was looked for and where the gaps are. The four are now rule failures that a reader with access to three papers could close.
2. A search that returns zero results is not evidence of absence. Four of the PubMed queries failed because they were too long, and the log says so and does not count them as findings.
3. My own description of nx was backwards. It was caught by re-reading the equation during polish, and a test at the seam now fixes the direction. The cold readers could not have caught it, because they do not know the equation.
4. The sensitivity table shows that two of its three outputs cannot move in this model, which is a finding about the model's structure: it ties ethanol and yeast to the sugar, so the table cannot show whether any choice changes the amount of ethanol.
5. A change in content above a section shifts the section by a fraction of a pixel and fails its reference even though its text is identical. This is likely to recur at every ticket that changes the Engine 1 page above the limits section.
6. Not yet verified by the team: every abstract in the log was read by the assistant, and no team member has re-read them.

**Build/Test, step 8: uncertainty bands and a paired comparison (2026-10-19).**

*What was built.* `engine1/uncertainty.py` draws the parameters whose source prints a spread: a normal draw centred on the cited value for a standard deviation (µmax 0.35 ± 0.02 1/h, Pmax,x 87 ± 3 g/L, Yxs 0.093 ± 0.006, Yps 0.43 ± 0.005, and the three cardinal temperatures with the standard deviations of Table 1 of Lip et al. 2020, 0.92, 0.85 and 0.81 °C) and a uniform draw across a published range (Ks, 11.4 to 11.7 g/L). Seven values have no published spread and are held fixed in every draw: Ki,S, nx, ms, Pmax,p, np, Ygs and kd. A yield or death rate the user types is held fixed as well. Each parameter has its own random stream, built from the seed and the parameter's fixed place in one list, so the same seed reproduces exactly and holding one more value fixed does not move the draws of the others. The batch is solved once per draw through the existing simulate seam, and the band is the 5th to 95th percentile at each time. A draw the model refuses (yields past the Gay-Lussac limit, cardinal temperatures out of order) is counted and left out, never clipped, so the bands are conditional on the draws that ran; a time until the sugar is used up is summarised only over the draws where it was reached. The default is seed 2026 and 100 draws; 20 to 200 are allowed because fewer cannot give a stable 5th and 95th percentile and more would slow the tool for everyone else (a technical limit, like the run-length limit). A draw is a full Radau solve (about 0.07 s), so a run takes about 7 s and a paired run about 14 s. The second batch has four optional boxes where a blank means batch A's value; both batches are solved on the same draws and the page reports B minus A draw by draw: the middle, its 5th to 95th percentile and the number of draws where B is higher. A draw either batch refuses is left out of both.

*A result, at the default run (30 °C, 100 g/L sugar, 0.1 g/L yeast, 72 h, seed 2026, 100 draws, none refused).* Time until the sugar is used up: 26.2 h as run, 23.9 to 28.4 h (middle 26.4). Ethanol at the end: 43.0 g/L as run, 42.1 to 43.9. Yeast at the end: 9.1 g/L as run, 8.0 to 10.0. With batch B at 150 g/L sugar, B minus A is +21.5 g/L ethanol (+21.1 to +22.0), +8.7 h to deplete (+7.6 to +9.6) and +4.4 g/L yeast (+3.9 to +4.9), higher in all 100 draws. The ethanol difference is almost exactly the extra 50 g/L of sugar times the yield, which is what the model ties it to; the narrow range says only that the varied values barely change that, and the page says the held-fixed values, which include the four modelling choices, are not varied. The as-run number is not the middle of the band because the cited Ks is the low end of its published range and the draws spread across all of it.

*Tests.* `tests/engine1/test_uncertainty.py` (18 tests, at the simulate seam): the plan names exactly the drawn and the held-fixed values, with a normal draw for each standard deviation and a uniform draw for the range, cardinal temperatures included; 20 000 draws have the published mean and spread; the same seed gives identical draws, curves and metrics, and another seed does not; every held-fixed value is equal in every draw, and a typed yield moves from drawn to held; each draw equals a direct run of the model with that draw's numbers; the band is the 5th and 95th percentile; draws the model refuses are counted and none is clipped; the paired difference equals B minus A computed from direct runs of each draw; two identical scenarios differ by exactly zero in every draw (independent draws would not); the paired range is narrower than subtracting two separate bands; a draw refused in one batch is dropped from both; a depletion time is compared only where both reached it. On the HTTP seam, 10 new tests (14 cases) in `tests/shell/test_engine1_page.py` check the bands, the seed and the draws on the page, the same seed giving the same table, the held-fixed and drawn lists (7 and 8 rows), a typed yield moving to the held-fixed list, the comparison table against `compare`, two identical batches giving zero, a second batch refused beside its own field, and five out-of-range or non-numeric seeds and draw counts refused and not adjusted.

*Suite.* In a fresh environment built by `make install` from the system Python 3.12 (outside the repository), `make test` gave 655 passed and 8 expected failures (the retired engine's date-waste check and the other documented strict failures), with the browser tests running, and mypy is clean over 112 files. `make reproduce` exits cleanly.

*Impeccable passes, run separately.* Shape: a brief only, assumptions stated (Operate mode; a statement panel that is never collapsed; the shared results table; the bands in each line's own colour at low opacity, so no new colour; optional fields; defaults of seed 2026 and 100 draws), and it was written before the template. Craft: rendered at 1280 and 360 px. It found the Figure 1 caption too long once the full statement sat in it (now one sentence that points to the section), a summary that said "5% to 95%" and then "5th to 95th" (now once), a summary pressed against its table (spacing added), and a first capture of the figure taken mid-animation, which was the replay and not a fault. Polish: the second-batch and band-settings fields read as the same four boxes as batch A, which the audit then confirmed as a real defect (below); the band table header now says "5th to 95th percentile". Audit: the detector found the same 2 existing issues (the side-tab border and the pinned Fraunces face) and none from this change; no horizontal scroll at 360 or 1280 px; every new input has a label and an error beside it. It found one real defect: the second batch's boxes were headed "Temperature", "Sugar at the start" and so on, indistinguishable from batch A's, so they now end "batch B". Recorded and not fixed: the figure's band and line colours rely on the line style and the table for identification (the band is decoration beside a data table); the stacked 360 px table layout is the page's existing pattern.

*Cold-reader check, two runs.* Run 1 listed, and we fixed: "draws" and "normal distribution" and "standard deviation" unexplained; "5th to 95th percentile" not tied to the band; the paired comparison's reasoning too abstract; what makes a draw "refused" not said; the default seed not stated and "starts" unclear; "As run" against "Middle of the draws" not explained, and a difference of +8.9 that is not the difference of the two as-run numbers; "Draws with a value" and "Draws where B is higher" unexplained; the claim that the batch-B difference holds "whatever the uncertain values turn out to be"; edges quoted to 0.1 from 20 draws; "not read" for Rosso unexplained; no statement that the model had not been compared with a real fermentation near the figure; and which of the held-fixed values are modelling choices. Run 2 (after the fixes) listed, and we fixed: "5 draws in 100" not matching the draw count (now "about 5%"), the percentile not defined as a value that 5% fall below, "of those with a difference", and a lead sentence with no "predicted". Run 2 also listed items we did not change, all in text written in earlier tickets or shared with other pages: "Engine 1" not defined, "series", "readout" and "Replay" in the Figure 1 caption, the symbols (µmax, Ks, Pmax,x and the rest) and why nx or Ki,S matter, "batch kinetics model" in the depletion-threshold definition, the paper and conditions not repeated beside each value in this section (they are in the values table and this section points to it), the pair "Your setting" and "From a paper" on result rows (the existing outputs table's pattern: a tag shows what a number rests on), the 5th and 95th band figures rounded to one decimal so that a narrow biomass band at the start reads "0.1 to 0.1", and the number of significant figures on cited values. A third run was not made.

*Code review.* Two reviewers ran in parallel on the uncommitted change. Spec axis: the bands and the depletion-time range are conditional on the draws that ran and on the sugar being used up, which the page did not say (now said); a docstring contradicted itself on what was ported (fixed); the changelog sentence on regenerated references was true only once they were (they are now). Standards axis: no hard violation; fixed the Ks note's hard-coded 11.4 (read from the record), an unqualified claim that ethanol barely moves (reworded: it moves only as far as the yield's spread, and that is the model's structure, not evidence), duplicated as-run dictionaries (one helper), a misleading name (`params_b_course` is a time course), and raw CSS sizes. Not changed, as judgement calls: the repeated skeleton of `run_ensemble` and `compare`, string-valued reasons on held-fixed values, a tagged-union smell in `Spread`, and the percentile words ("5th", "95th") written in text next to the constants that set them.

*Visual references.* Only the Engine 1 page changed, regenerated once at the end as lossless WebP. Form: new fields for the second batch and the band settings, 1358 to 2270 px tall at 1280 wide and 2340 to 4301 px at 360. Choices, values and limits: text unchanged; each failed because the taller form above shifted it by a fraction of a pixel, so each was regenerated, same size as before (1182, 1500 and 643 px at 1280; 1500, 1500 and 1121 px at 360), per the sub-pixel rule. The hero passed and was not regenerated. The result sections appear only after a prediction, so no reference covers them.

*Repository size after this ticket.* `.git` is 32 MB (`du -sh`), with the pack at 31.10 MiB after `git gc`, against 30.60 MiB after ticket 07: this ticket added 0.50 MiB, of which the eight regenerated reference images are about 0.45 MiB (the form grew most, to 0.15 MiB at both widths together) and the rest is text. The PNG history of 26.94 MiB is fixed. Projection to ticket 18, ten tickets from here: central case, about +0.5 MiB for each ticket that changes the Engine 1 page (four more) and 0.2 MiB for each that does not (six), plus about 0.4 MiB for the Lab data pages, giving about **35 MB**. Worst case, every ticket regenerates every Engine 1 section and another page (about 1.2 MiB), giving about **43 MB**, which is under the 45 MB line the team set and above the 40 MB line at which work stops and the team is told.

**Learn, step 8.**

1. The bands are only as wide as the published spreads allow, and seven values have none. The most useful thing the page does is list them next to the bands, because a narrow ethanol band is a property of the model's structure and not a sign of a good prediction.
2. A paired comparison is not a nicety. Two identical batches differ by exactly zero in every draw only because they saw the same draws, and that is the test that proves it.
3. Cost sets the design: at 0.07 s a draw, the defaults and limits are a decision about waiting time, and the page says so.
4. Every cold-reader run finds that new text inherits old unexplained terms. The ones left are listed so the whole-site check in ticket 18 can take them.
5. Not yet verified by the team: the spreads were read from the records written with AI assistance in tickets 05 and 06, and no team member has re-read them against the papers.

**Build/Test, step 9: conditions optimizer, and looser solver tolerances for the draws (2026-10-19).**

*Speed first.* The default run with bands took 5.67 s, almost all of it the 100 draws solved at the tight tolerances (relative 1e-8, absolute 1e-10). The prototype used 1e-6 and 1e-8 for its uncertainty runs, and `engine1/simulate.py` now has `DRAW_RTOL` and `DRAW_ATOL` with those values, used only by `engine1/uncertainty.py`. The as-run prediction, the optimizer's search, the sensitivity table and the port-fidelity check keep `RTOL` and `ATOL`. The acceptance limits were written into `tests/engine1/test_uncertainty.py` before the shift was measured: no band edge of any curve (biomass, sugar, ethanol, glycerol, at every time point, 5th, middle and 95th percentile) may move by 0.05 g/L or more, and no depletion-time edge by 0.05 h or more, for the default run (30 °C, 100 g/L, 0.1 g/L, 72 h, seed 2026, 100 draws), loose draws against tight draws. 0.05 g/L is about a tenth of a percent of the smallest ethanol value on the bands; 0.05 h is three minutes of a batch of about a day. Measured shifts: biomass 8.0e-7, sugar 8.6e-6, ethanol 4.0e-6, glycerol 1.1e-7 g/L; depletion time 1.2e-7 h; final ethanol 1.6e-11 g/L; final biomass 2.8e-10 g/L. These are four to five orders of magnitude inside the limits, so the limits were not tuned to pass. Timing on the same machine: the 100 draws alone 5.67 s before and 2.23 s after; the whole default run (prediction, bands and sensitivity) 5.67 s before and about 2.6 s after. Two existing tests compared a draw with a direct run at the tight tolerances and failed for that reason alone; they now compare at the draws' tolerances, and a new test checks the as-run prediction is unchanged.

*What was built.* `engine1/optimizer.py`, ported from the prototype's `optimize.ts`: a grid over temperature, initial sugar and inoculum (inoculum on a log scale), then a pattern-search refine from the best grid point, with objectives final ethanol, ethanol per hour and time until the sugar is used up (negated so larger is always better). Every point is one as-run simulation with the cited values; the bands are worked out afterwards for the top result only, by the existing ensemble. A run leaving more sugar than the user's limit is infeasible, and so is a run with no value for the goal (a time for a batch that never depletes). If the best and worst feasible runs tried differ by less than 0.5% of the larger magnitude, the answer is flat: no best is named, the page says the model cannot tell the conditions apart, and for the ethanol goal one sentence says why (the ethanol follows from the sugar used and the cited yield). A best within 0.1% of the end of a range, measured on the log scale for yeast, is flagged, and for yeast at its top end the flag adds that nothing in the model makes yeast cost anything. The answer is the refined best plus the best four other grid points, each with its difference from the best, so it reads as a relative ranking. The page section "Find better conditions" has its own form (goal, three ranges, run length, most sugar left over, seed and draws for the bands) and posts to `/optimize`. What was left out of the prototype: the economic and yield objectives, and the one-at-a-time slices. What was changed: the time-to-depletion goal, a grid of 6 by 6 by 4 in place of 9 by 9 by 6, and a short ranking in place of one answer.

*Bounding a request.* A solve costs 10 to 65 ms at the tight tolerances, and the prototype's 9 by 9 by 6 grid plus a 40-round refine would have taken about 45 s. The search is therefore capped at 144 grid runs plus at most 40 refine runs, 184 in all, so the same request always gives the same answer, and one clock of 60 s covers the search and the bands together; a request that passes it is stopped and the page says so, with no partial answer. Both limits are stated on the page. Measured with the default ranges and 100 draws: 6.8 s for the ethanol goal, 8.0 s for ethanol per hour, 7.9 s for time until depletion, each 184 runs.

*Results that were not what the brief expected.* The brief said ethanol titre would usually be flat. With the starting ranges (sugar 50 to 300 g/L) it is not: the ethanol follows from the sugar used, so a range of sugar spans a large range of ethanol, and the best sits at a stall-limited sugar level (with the starting ranges and no limit the best is 287.5 g/L of sugar giving 93.8 g/L of ethanol while 69 g/L of sugar is left unused; with a limit of 1 g/L left over it is 206.2 g/L of sugar giving 88.3 g/L). It is flat when the sugar is held about the same and a limit keeps only batches that finish: a sugar range of 100 to 100.1 g/L with a limit of 1 g/L, tested on the HTTP seam, is flat, and a range of 150 to 300 g/L with the same limit was flat at 0.29% on a three-point grid because only the 150 g/L level finished. The page says why in one sentence when the ethanol goal is flat and says nothing about it otherwise. The flat answer is a normal page (status 200) with a "Flat" label, not a refusal of an input (status 400), because no input was wrong; this is a decision the reader may overturn. With the starting ranges the best yeast and, for time to depletion, the lowest sugar sit on their range edges and are flagged.

*Defects found on the way.* (1) The first search used 97 points per run, and the page's as-run value uses 241, so the same conditions showed a time until depletion of 4.3 h in the ranking and 4.1 h in the bands table: the coarser sample made the interpolated depletion time wrong by up to 0.2 h. The search now uses the page's number of points, and a test checks the two values agree. (2) A refine loop with no round limit never ended when a range had no width (its stopping size was zero); a search over a single point, which a test already covered, hung the suite. A variable with no width no longer holds the refine open.

*Tests.* `tests/engine1/test_optimizer.py` (14 tests: the simulation cap, same request same answer, the ranking leads with the best, time to depletion and non-candidates, the residual limit and that it changes which conditions win, flatness, one admissible point not called flat, edge flags, log-scale position, the clock) and the HTTP seam in `tests/shell/test_engine1_page.py` (the form and its limits on the page, a ranked answer with units, a flat answer with the explanation and no best, edge flags and the inoculum line, an interior best with no flag, the residual limit, no feasible run, eight refused inputs beside their fields, the clock, and the ranking value equal to the bands' as-run value). Full suite without the browser tests: 630 passed, 8 expected failures (the documented strict failures of the retired engine); browser tests: 63 passed; mypy: no issues in 114 files. Run in a clean Python 3.12 environment built with `make install VENV=/tmp/venv09 PYTHON=/usr/bin/python3.12`.

*Impeccable passes, run separately on the changed page.* Shape: the form posts to `#optimizer-result` so the page lands on the answer; seed and draws were grouped into one fieldset like the existing bands settings. Craft (screenshots at 1280 and 360 px, looked at by the assistant only): the range fieldsets repeated each variable's name as a large legend and again as large labels, and the columns misaligned; the labels became "Lowest to search" and "Highest to search", and spacing rules were added; no horizontal overflow at 360 px, tables scroll in the shared region. Polish: column heading capitalised; copy tightened. Audit: every input has a label, no duplicate ids, heading order h2, h3, h4, anchor lands on the result; the detector reported two findings, a side border in an older rule and the display typeface, neither in this change.

*Cold-reader check, two runs.* Run 1 (a fresh agent that had not seen the code) listed, and we fixed: the same time shown as 4.3 h and 4.1 h (the defect above); "0.0" in the comparison column unexplained; the "both tags on every row" confusion; infeasibility defined only by the sugar limit; the threshold for "used up" absent from the ranked table; "at most 5.0 g/L" reading like a result; the refine step unexplained; 184 and the extra runs unexplained; the flat measure ("0.5% of what"); a "what this means" line that claimed a first row in the flat state; "cheaper or easier combination" contradicting the absence of a cost; "does not say how sure" against the bands; the sugar note about log steps shown under sugar. Run 2 listed the same kind of gaps again and we fixed: the grid shown as axes with the arithmetic of the 184; the run length missing from the result; "flat" and "infeasible" not linked to their definitions; how the five rows are chosen; where the cited values were measured; the claim "so the search itself is quick". Left open for the whole-site check in ticket 18, because they concern text this ticket did not write or are definitions of page-wide terms: the "Predicted" badge, "batch kinetics model" and "cited" without a reference list in this section, "the team" without a name, hover-only terms, what "yeast" means (dry weight) in the bands table, the strain and sugar kind behind the cited values, where the 60 s, 1000 h, 20 to 200 draws and default seed come from (technical limits and defaults, said so on the page for some), and that a time of a few hours is a model prediction and not a plausible real batch.

*Code review.* Two reviewers ran in parallel on the uncommitted change. Spec axis, fixed: the 60 s clock covered only the search and not the bands (now one clock for both, with a test); the flat spread was read over the grid only (now over every feasible run tried); the edge test used the linear range for yeast, which the search spaces on a log scale (now on the log scale); the ranking filled with refine neighbours (now the refined best plus other grid points); the refine's literal round limit. Standards axis, fixed: a private function of the uncertainty module called from the view (now public `check_request`), the repeated cap and two unnamed tolerances (now `MAX_SIMULATIONS`, `IMPROVEMENT_EPSILON`, `EDGE_FRACTION`), and a clumsy field-renaming conditional. Left as judgement calls: the objective is branched on in several places (adding an objective touches them), `optimizer_view` is long, and conditions travel as three fields. The reviewer also noted that the flat answer is not a refusal in the strict sense, which is the decision above. The spec reviewer noted scope beyond the ticket, all kept: the seed and draws boxes (needed for the bands), counting solver failures as infeasible runs and reporting them, and the glossary changes. The standards reviewer found no hard violation.

*Glossary.* Conditions optimizer was rewritten, Search range, Flat objective and Infeasible run were added, and Cited measurement range was removed. That entry described the retired engine's design (refusing a request outside a cited range, which this optimizer does not do) and an earlier note in this log said it awaited review against the new model; it is replaced by Search range, which says the starting temperature range is the measured plate range and the other ranges are the team's choice. The old prototype file `docs/design/prototype/Engine1.dc.html` still uses the phrase; it is a historical reference and was not changed.

*Visual references.* Only the Engine 1 page changed. A new section reference, "optimizer" (the new band, up to 1500 px), was added at both widths. The choices, values and limits sections failed with identical text (compared with the page at the previous commit, section by section) because the new band above them moved them by a fraction of a pixel, and were regenerated on that basis; the hero and the form passed and were not touched. All are lossless WebP, 8 files, about 0.44 MB. All 63 browser tests pass afterwards.

*Correction after acceptance (2026-10-19).* The form's starting limit on the sugar left over was 5 g/L, a number the team chose, while the page already counts sugar at or below 1 g/L as used up (the depletion threshold, a definition taken from the prototype). A search that starts with 5 g/L can recommend a batch that leaves sugar unused. The starting limit is now the depletion threshold itself (`DEPLETION_THRESHOLD_G_L`, 1 g/L), the page says so beside the box, and a test checks that a search with the starting values never ranks a batch leaving more than 1 g/L, for each of the three goals. A user can raise it, or leave the box blank for no limit. Flat stays a normal result with the "Flat" label. With the starting values the best for ethanol is 206.2 g/L of sugar (0.99 g/L left over), for ethanol per hour 106.2 g/L and for time until depletion 50 g/L (the lowest sugar searched, flagged), each with yeast at its top end, also flagged. The committed code (1683eb6) was re-run before this change in a separate worktree: mypy no issues in 114 files, 630 passed and 8 expected failures without the browser tests, 63 browser tests passed. After the change, in the same clean environment: mypy no issues in 114 files, 634 passed and 8 expected failures without the browser tests (four new tests), 63 browser tests passed. Timing note: the machine was about twice as slow in this session's later hours (the default run took 5.7 s where it took 2.6 s earlier, with the same code, and other programs were running), so absolute times in this entry depend on load; the ratio of the draws at the loose and the tight tolerances measured again was 2.5 (4.7 s against 11.9 s for 100 draws), the same as the first measurement (2.2 s against 5.7 s). The optimizer reference image at 1280 px changed because the box's starting value and its note changed (at 360 px the changed text lies below the 1500 px the reference compares). The choices, values and limits sections failed again with their text unchanged, because the longer note above them moved them by a fraction of a pixel, and were regenerated on that basis; the hero and the form passed and were not touched.

*Repository size after this ticket.* `.git` is 32 MB (`du -sh`), with the pack at 31.39 MiB after `git gc`, against 31.10 MiB after ticket 08: this ticket added 0.29 MiB, of which the eight reference images (two new, six regenerated, 0.44 MB as files) are most. The limit is 50 MB and the stop line is 40 MB. Projected to ticket 18, with nine tickets left at 0.3 to 0.5 MiB each (the Lab data pages add references of their own), the pack would be about 34 to 38 MiB; no history was rewritten.

**Learn, step 9.**

1. A fixed limit written before measuring is worth having: the loosened tolerances moved the bands by less than a hundred-thousandth of the limit, which is a result and not a pass.
2. Two samplings of the same batch gave two answers for the same number. The search and the page must read a run the same way, or a ranking and a table on one page disagree, and only a reader with no knowledge of the code noticed.
3. The brief's expectation (titre usually flat) was a hypothesis, and the model says otherwise unless the sugar is held about the same. The page says what it found, not what was expected.
4. A refine that never ends on a zero-width range was caught only because an earlier test happened to use one. Loops need an explicit end.
5. Not yet verified by the team: the cited values the search runs on were read with AI assistance in tickets 05 and 06 and no team member has re-checked them against the papers; the ranking holds only as far as they and the model do.

---

## Cycle 22, step 18: whole-site audit

*Build.* The glossary gained entries for the terms the landing page and Engine 2 use (SYNOVA, RNA-seq, contrast, sample role, candidate gene, phenotype table and others). The landing page, Engine 2 lead and Strain comparison now explain their words on the page: a code key for the conditions, strains and traits; baker's yeast named; the batch kinetics model, RT-qPCR and primers explained; padj read in the right direction.

*Test.* A fresh reader given only the page text listed what was still unclear; the items above were fixed and the three changed pages' visual references were regenerated once. Full suite: 926 passed, 1 skipped (network), 13 strict xfails. mypy: no issues in 156 files. `make reproduce` passes. A browser sweep at 1280 and 360 px found no horizontal overflow, no unlabelled input, one heading level 1 per page and no skipped heading levels.

*Learn.* Not resolved: the Engine 2 example note's gene counts have no source (marked for the team), the Strain comparison trait units are not given in the data file we hold, and the four unsourced Engine 1 values stay flagged. The whole-branch /code-review was not run; each ticket was reviewed on its own. `.git` is 37 MB.

## Cycle 22, step 19: whole-branch review (2026-10-20)

*Expected failures.* The suite has 13 expected failures, all strict (an unexpected pass fails the suite). Each is a recorded finding; nothing was tuned to remove it.

| Test | Cases | Reason | Recorded |
|---|---|---|---|
| `tests/legacy/engine1/test_date_waste_validation.py::test_conditions_near_the_published_date_waste_optimum_rank_at_the_top` | 2 (36 h, 72 h) | The retired engine's optimum does not land near Ahmad et al. (2021)'s published 30 °C / 25% optimum. | section 19 |
| `tests/engine1/test_date_waste_consistency.py::test_top_ranked_condition_is_near_the_published_date_waste_optimum` | 2 (36 h, 72 h) | The pre-registered date-waste consistency check failed. | section 22, step 10 |
| `tests/engine1/test_engine_validation.py::test_engine_validation_against_the_independent_anaerobic_batch` | 1 | The pre-registered validation against van Aalst et al. (2023) failed: ethanol and depletion time far from measured. | section 22, step 11 |
| `tests/labdata/test_trivellin_umax.py::test_attempt_1_values_were_not_within_half_a_percent_of_the_published_value` | 6 (CENPK7D and ETRED, wells H1 to H3) | The first version of the µmax method was 1.5% to 6.6% above the published values. | section 22, µmax build |
| `tests/labdata/test_qpcr.py::test_two_printed_ratios_of_the_paper_do_not_follow_its_own_formula` | 2 (TyrA, PyrB at 4.0 ng of Gst) | We could not reproduce two printed Pfaffl (2001) Table 3 ratios: 0.34% and 0.48% off. | section 22, step 15; `docs/SOURCES.md` |

*Fixed in review.* The Engine 1 page and landing card now say the engine failed its pre-registered validation. The "31%" on the Engine 1 page is computed from the recorded result, not typed in. The Engine 2 example notes give the gene count from the published count table (7,126 genes, counted by `tests/engine2/build_fixtures.py`, `genes_tested` in `PROVENANCE.json`) in place of "roughly 7,000". The Strain comparison code key gives the trait units, which were checked against the paper's full text (`docs/SOURCES.md`). The Pfaffl finding is worded as two ratios we could not reproduce, with the arithmetic in `docs/SOURCES.md` and on the Lab data page. The team's open decisions from the review are in the local tracker.

*Test.* Full suite: 926 passed, 1 skipped (network), 13 strict xfails. mypy: no issues in 151 source files. `make reproduce` passes. The 21 visual references whose sections changed (Engine 1 lead, validation and sections below them; landing; Engine 2 at 360 px; Strain comparison; Lab data) were regenerated once.

*Pre-freeze rounds (2026-10-20).* The flat-objective limit of 0.5% is labelled on the page and in the code as a team choice with no published source. The glycerol figure was checked against Pagliardini et al. (2010) and is attributed on the page as reported as background there. The README gives the git commands for the per-model commit counts, not fixed numbers. The validation summary on the Engine 1 page now states its two qualifications (the first rows of the data file had been read, and the 72 h run length is first recorded in the same commit as the result). ADR-0013 sets the rule for committed data files, and CLAUDE.md's constraint was amended to match. *References.* The validation section's two references were regenerated because its text changed (height +55.09 px at 1280 px, +110.19 px at 360 px). The date-waste, limits and strain-condition references were regenerated for layout shift only: their heights are unchanged and they moved down by +55.094 px at 1280 px, and by +110.188, +136.281 and +136.281 px at 360 px (the extra 26.09 px at 360 px is the glycerol sentence rewrapping in the "why retired" section, which has no reference). The offsets are not whole pixels, so the anti-aliasing differs. An earlier round's 360 px form, optimizer, choices and values references were likewise a +27.546875 px shift below the longer lead, with heights unchanged.

## UI redesign (branch ui-redesign, 2026-10-20)

*Design.* The team supplied the wiki's palette in two themes (parchment and navy ink by day, night navy and cream by night) with high-contrast overrides, replacing the dark lapis panel. The fonts stay. The world lends type, palette, density and one move: two bands (the project band for the shell header, the claim band for the Engine 1 notice), heavy ink frame rules over sections and tables, and a highlighter for anything flagged. Work went in four separate Impeccable passes: shape (brief), craft (new stylesheet), polish (a probe over every page and state; two fixes) and audit (18/20; detector's only finding, Fraunces, is pinned by the brand).

*Build.* `shell/static/styles.css` was rewritten. Every colour is in one `:root` block as `light-dark()` pairs, with the high-contrast values declared there and only pointed at under `prefers-contrast: more`. Checkboxes and radios are 24 px and glossary buttons at least 24 px tall. No wording, honesty statement or test-relied id changed. Two tests were changed on purpose: the palette contrast test now reads both themes and both high-contrast variants (every pairing holds 4.5:1 in all four), and the standalone-app tests expect the new light ground.

*Test.* The 34 pixel references (4,037,456 bytes) were replaced by six lossless WebP references (560,110 bytes) and by geometry and accessibility assertions (`tests/visual/geometry.py`) on every page at 360 and 1280 px in both themes: no sideways overflow, no clipped text, 24 px targets, a focus outline at 3:1 on every tab stop, AA text contrast. Each check was shown to fail on an injected defect. The retired Engine 1 page is checked the same way. Full suite (in two halves, each run in parts to stay under ten minutes): 1,052 passed, 1 skipped (network), 13 strict xfails; mypy clean over 152 files; `make reproduce` passes. A cold reader, given each page's text, found no layout bug; the content-order findings it raised are parked for the team.

*Learn.* `.git` was 40,923,512 bytes before the redesign (tag `pre-redesign`); the figure after is in the report of this branch. The old references stay in history. Not resolved: no manual theme toggle; the evidence-colour mapping is the assistant's; content order on Strain comparison, Engine 1, Engine 2 and Lab data.

---

## Summary of this phase

Engine 2's methodology is now standardized, validated against known
biology, tested for internal replication across independent experiments,
and honest about the limits of its literature-matching layer. The next
phase of work separates measured evidence (Engine 2) from predicted or
simulated evidence (Engine 1's mechanistic and genome-scale-model
layers), and lowers the barrier to using Engine 2 by accepting raw counts
with a confirm-your-groups step rather than requiring a pre-computed
DESeq2 file.
