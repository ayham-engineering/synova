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
concentration as an optimum either. This project's own source notes
already flag Azhar et al. 2017 as an internally contradictory review not
to be relied on. Citing Ahmad 2021 for pH and sugar would have silently
laundered an already-flagged-unreliable secondhand claim through a paper
that looks, at a glance, like it measured it directly.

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
neither this project's chosen strain nor its sucrose-medium substrate or
date-waste target application) -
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
data, companion to *Life Science Alliance* 2024, 7(1):e202302215) as a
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
evidence of that mismatch actually biting. Date waste is the target
application, not the tested sucrose-medium process, so this is a
target-application check rather than a test against the team's own
fermentation. The test is kept
in the suite marked `xfail(strict=True)` rather than deleted or loosened
to a tolerance wide enough to pass - `strict=True` means an unexpected
pass becomes a failure in its own right, so a future parameter change
that flips this test green is caught and must be justified by a primary
source, not read as quiet success. No parameter in `engine1/parameters.py`
was changed to chase this result.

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
