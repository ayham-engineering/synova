# SYNOVA — Architecture

Engine 2 (measured evidence) first, then Engine 1 (predicted evidence).


Engine 2 answers one question: **given yeast gene-expression data, which
genes are worth investigating for future strain engineering?** Its output
is always a candidate list with supporting evidence, never a yield or
tolerance prediction.

Every claim Engine 2 makes traces to one of two things: a number measured
in the user's own uploaded data, or a citation to an external, checkable
source. Nothing is inferred by a model without that grounding.

---

## Input

The user explicitly declares which of two input types they are uploading.
The tool does not sniff file contents to decide - see ADR-0002.

1. **Pre-computed DESeq2 (or pydeseq2) results.** These are commonly wide
   and multi-contrast (our own file carries `log2FC_WY23_vs_LAB`,
   `padj_WY23_vs_LAB`, `log2FC_WY15_vs_LAB`, and so on side by side), so
   "used as-is" is not possible. The tool enumerates the contrasts it
   finds and the user **selects one**. It then states the reference group
   implied by that contrast's label (in `X_vs_Y`, `Y` is the reference)
   and the user confirms it. Enumerating the available choices is not the
   same as making one - see ADR-0003.
2. **A raw counts matrix** (genes x samples), in **clean standard input**
   form: a `Geneid` column plus one column per sample, bare sample IDs,
   no group-hint row and no group prefix in column names. The tool runs
   pydeseq2 internally against the groups the user confirms.

Clean standard input is validated, not assumed. Counts must be integers
(normalised values such as TPM or FPKM are rejected, since they would
produce a statistically invalid result that still looks plausible).
Duplicate sample IDs are rejected outright - our own legacy files contain
them, and a checklist keyed by sample ID cannot represent them
unambiguously.

### Group confirmation

Raw-counts analysis requires exactly two groups, and the checklist
assigns each sample to one of three states: **Reference / control**,
**Test / treatment**, or **Excluded**. The two groups are asymmetric by
construction rather than being two anonymous groups with a separate
"which is the reference?" setting, because a fold-change sign is
meaningless without knowing the reference - a lesson this project learned
the hard way when catalogue gene signs flipped between two runs using
opposite reference groups (ENGINEERING_v2.md, cycle 11).

Nothing is pre-filled and nothing is inferred from file structure; the
checklist always starts blank (ADR-0001). Exclusion is an explicit
choice, not a default - a sample left untouched blocks submission, so
every excluded sample is a decision someone made rather than an
oversight. This matters because a single file often spans more samples
than one contrast can use: our MED15 file holds 10 samples across four
allele variants, and any two-group comparison must leave some out. Each
group requires at least two samples, since dispersion cannot be estimated
from a single replicate.

Both paths finish by producing a **normalized DE table** plus a
**provenance record**. See ADR-0002.

---

## The five layers

### Layer 0 - Filtering
Significant genes are kept using a stated, fixed rule: padj < 0.05 and
absolute log2FoldChange > 1. This threshold, and the reason for choosing
it, is always shown - not buried in code. Genes with an undefined padj
(DESeq2 reports NA for independent-filtered and outlier genes) are not
significant, but they are also not the same as tested-and-rejected; the
distinction is preserved because the convergence analysis needs to know
which genes were testable at all.

The low-count drop (fewer than 10 total reads) is **not** part of this
layer. It is a property of a counts matrix, not of a results table, so it
is applied before pydeseq2 on the raw-counts path and is simply whatever
the upstream producer applied on the pre-computed path. That difference
is recorded in the provenance record and stated in the output, since we
cannot know how a pre-computed upload was filtered. See ADR-0002.

### Layer 1 - Translation
Gene IDs (RefSeq accessions) are translated to systematic names, common
names, and functional descriptions via the R64 genome annotation, joined
on a version-stripped, deduplicated identifier (mitochondrial genes share
one accession and are deduplicated to avoid inflating results).

### Layer 2 - Ranking
Significant genes are ranked by magnitude of fold change (direction
retained separately), so the strongest responders surface first.

### Layer 3 - Broad annotation (GO term matching)
Each gene is checked against SGD's Gene Ontology annotation file for a
deliberately chosen, cited set of terms relevant to a high-sugar
fermentation of glucose and fructose (after sucrose hydrolysis) - the
team's process and the [target application](CONTEXT.md):

| Term | GO ID |
|---|---|
| Ethanol metabolic process | GO:0006067 |
| Cellular response to ethanol | GO:0071361 |
| Response to heat | GO:0009408 |
| Hexose transport | GO:0008645 |
| Hexose metabolic process | GO:0019318 |
| Response to osmotic stress | GO:0006970 |

This term list is deliberately narrow and stated. Terms relevant to
lignocellulosic pretreatment inhibitors and pentose/xylose metabolism are
excluded, since neither the team's sucrose medium nor date flesh needs
a pretreatment step or supplies pentose sugars. A broad "response to ethanol" term used heavily in
animal behavioural-genetics literature was checked and excluded from
matching to avoid pulling in irrelevant annotations. "Response to osmotic
stress" is retained but flagged: it covers both salt and high-sugar
stress, and does not distinguish them - a caveat shown wherever this term
is the basis of a match.

A gene matching one of these terms is flagged, with the specific term
shown. A gene *not* matching is not claimed to be irrelevant - only that
no match was found among the terms checked. This distinction is stated
in the tool's output.

### Layer 4 - Literature catalogue
A small (currently 18-gene), hand-built literature catalogue of genes
with published, experimentally measured ethanol or stress-tolerance
effects. Each entry records the exact intervention, quantified effect,
condition, and source. Twelve rows are marked primary (taken from the
paper that ran the experiment) and six are marked secondary (reported by
a review citing another paper); the secondary rows carry the note
NEEDS PRIMARY VERIFICATION in the file and are not checked against the
primary paper.
This is Engine 2's highest-confidence layer and the intended long-term
growth area of the project: the inclusion bar (a published experiment
manipulating the gene with a measured, cited outcome) stays fixed as the
catalogue grows.

### Cross-experiment convergence (optional, multi-upload)
When more than one comparable experiment is supplied, genes significant
in multiple experiments are reported, along with an enrichment
calculation against the overlap expected by chance. This is internal
replication evidence, generated from the user's own data, requiring
no external source. Only experiments with a genuine, defined genetic
comparison are pooled; time-courses or condition-only comparisons are
excluded from this analysis, since a shared response there would not
indicate a shared gene-perturbation effect.

---

## Gene lookup mode (no upload required)

A second mode lets a user search a single gene by name without uploading
any data. This mode must not simply mirror what SGD's own site already
shows - to avoid being a redundant copy, it always foregrounds Engine
2's own layers first:

1. Whether the gene matches the project's chosen GO terms (Layer 3)
2. Whether the gene is in the literature catalogue, with its exact quoted
   effect size and citation (Layer 4)
3. SGD's raw annotation, shown last, as supporting context

---

## What Engine 2 explicitly does not do

- It does not predict ethanol yield. No available dataset pairs defined
  genetic variation with varying yield under fixed conditions at the
  scale needed for this.
- It does not use an AI model to judge gene relevance from retrieved
  annotations. GO terms and phenotype records do not encode an
  ethanol-effect measurement; asking a model to infer one produces
  fluent but ungrounded output. Any AI use is limited to summarising
  retrieved real text, never generating a relevance judgement.
- It does not yet offer a direction sanity check. Validating a run
  against a known ground truth - naming a gene whose direction is known
  in advance and confirming it came out that way, as we did with
  MED15/GAL11 at log2FoldChange -6.58 - is this project's own documented
  practice and is intended future work. It needs Layer 1 to resolve a
  gene name to a Geneid, so building it before Layer 1 exists would mean
  building a throwaway lookup.
- It does not accept raw FASTQ sequencing files. This would require an
  alignment and read-counting pipeline (a substantial infrastructure
  addition) for an audience that, in practice, is already equipped to
  run that step itself. Documented here as possible future work.
- It does not run genome-scale metabolic simulation. That capability
  (yeast-GEM) is a *predicted* consequence of a gene edit, independent
  of measured expression data, and belongs in Engine 1 instead - see
  below.

---

## Lab data

Lab data is a fourth mounted app (`labdata/`, ADR-0011) for a lab's own measurements. Its first part compares a fermentation run with a simulation of the same conditions (`labdata/runs.py`: a documented CSV template with `# key: value` lines for conditions and methods and a table of measurements, full-sentence validation errors, and the error at each time point). It imports no engine: the shell attaches `engine1.bridge.simulate_course` to the app at mount time, so the only path from Lab data to Engine 1 is that one named function. The page labels the lab's numbers "Measured, your lab" and the simulation "Predicted"; nothing is fitted. Its RT-qPCR part (`labdata/qpcr.py`) computes fold changes from raw Ct values by three published methods; the shell-served link `/engine2/lab-genes` (`engine2/lab_genes.py`) shows those fold changes beside Engine 2's own reference data (SGD description, literature catalogue) for the same genes, joined on the systematic name through R64 and kept in separate columns. Engine 2 reads the fold changes from the address and imports nothing from Lab data.

Lab data's primer and sequence check (`labdata/sequence/`) is ported from the prototype: FASTA reading, banded affine-gap alignment, variant calling, translation and protein consequence, primer binding with 3′-end mismatches reported apart, and gene finding in an assembly by 16-base word votes. New here are the off-target scan (every coding sequence of the reference compared with a primer at once, in both orientations, against a base-by-base oracle in the tests) and the paralogue rule for assemblies. The reference is one pinned Ensembl release verified by SHA-256 (`make reference`); sequence results never change a prediction.

## Engine 1: the batch kinetics model and conditions optimizer

Engine 1 is the predicted-evidence counterpart to Engine 2. Where Engine
2 reports what was measured, Engine 1 reports what a model computes. It
has two sides: a **conditions side** (this section) and a planned
**genotype side** (yeast-GEM, below; not built). They are never combined
into one number - see ADR-0004.

**Status (2026-10-21): the conditions side has been rebuilt as a single-batch
predictor, and it has failed validation.** The Ghose-Tyagi engine that stood here failed its
check against the only published date-waste study (ENGINEERING_v2.md
cycles 19-20) and does not account for all the sugar it consumes (cycle
22). It was retired: its code and tests are kept in `legacy/engine1/`, and
nothing in the shell serves it. The replacement is the **batch kinetics
model**, ported from synova-v7, the team's browser prototype
([ADR-0008](adr/0008-replace-engine-1-with-the-batch-kinetics-model.md)).
`engine1/` now serves one page that runs a predicted batch (temperature, sugar,
inoculum and run length in; yeast, sugar, ethanol and glycerol over time out) and
explains why the earlier engine was retired. The page also draws seeded 5th to 95th percentile
uncertainty bands around the prediction, compares two batches on the same
draws (below, "Uncertainty bands"), searches conditions with the optimizer
(below, "Conditions optimizer"), and simulates one Trivellin et al. 2023 strain
under 17 of their 29 conditions by scaling the maximum growth rate with that
strain's measured growth ratio (the other 12 are shown disabled with their
reasons; the output never enters Strain comparison).

Two pre-registered comparisons are on the page, and both **failed** on
2026-10-19 and are kept as strict expected failures, with no value changed:
the engine validation against an independent anaerobic batch (van Aalst et al.
2023; all four tests failed, ethanol by 13.25 h 2.4 g/L against 7.6 g/L
measured) and the qualitative date-waste consistency check against Ahmad et
al. 2021 (not validation). Port fidelity to the prototype (289 time points
within 1e-5 g/L) is a separate check and is not validation. Engine 1's output
is therefore predicted evidence only. The subsections below, down to "Shape",
describe the retired design and are kept as the record of what was built and
why it was retired.

### The retired Ghose-Tyagi model (legacy)

A batch fermentation is described dynamically: biomass, sugar and
ethanol over time, with growth and ethanol production each limited by
sugar and inhibited by the ethanol the culture produces. The model form
is **Ghose-Tyagi** (1979) in full: an Andrews/Haldane-form
substrate-inhibition term combined with linear ethanol inhibition,
applied separately to growth and to ethanol production - not a
Luedeking-Piret relation, which this project searched for and found no
verifiable molasses/date-syrup fit for (see
`docs/research/engine1-kinetic-parameters-sourcing.md`). Ghose-Tyagi was
chosen because its full text, once located, turned out to carry both
kinetic terms already fitted on a real substrate, cited individually,
and because the substrate-inhibition term is what lets the model
represent a stall before the sugar is used up.

Being dynamic is the point. The team's process is a high-sugar sucrose
medium, and the [target application](CONTEXT.md) is also high-sugar; the failure
that matters in both is a fermentation that stalls before the sugar is
used up. A closed-form expression mapping conditions to a final
yield cannot represent a stall at all; it would be a curve fit wearing a
mechanism's clothes.

**Parameters are cited, never fitted.** Every kinetic parameter comes
from a published source, cited individually. They are deliberately *not*
fitted to this project's own yield measurements: `ethanol yeild (3).xlsx`
spans independent studies differing in substrate, strain and temperature
simultaneously (grape juice at 25 C with allele swaps; wheat straw at
30 C with adaptive strains), and inhibition constants fitted across that
would describe no real fermentation. A cited parameter with a stated
source is defensible in a way such a fit is not.

Temperature is a decision variable, but published parameter sets are
measured at a single temperature. We searched for a multi-temperature
kinetic dataset on date substrate and found none. Multi-temperature
studies on cane molasses (Phisalaphong et al. 2006) and on sugarcane under
very-high-gravity conditions (Rivera et al. 2017) exist, but neither has
been read in full by this project, so nothing is taken from them. Instead
the maximum specific growth rate is made temperature-dependent through a
cardinal-temperature relation with cited cardinal values, and every other
parameter, including the ethanol production rate, is held
temperature-independent. That is a real limitation, stated in the output
wherever a result is shown, and it is the cause of the validation failure
(cycle 20).

**Sugars are lumped.** Hydrolysed sucrose, like the sugars of date waste
(the [target application](CONTEXT.md)), is roughly half glucose and half fructose,
and is modelled as one pooled substrate. *S. cerevisiae* is
glucophilic - it takes glucose preferentially and ferments fructose more
slowly, and residual unfermented fructose is a documented cause of stuck
high-sugar fermentations. Under the lumped treatment a stall in the model
can only mean ethanol inhibition, so this mechanism is outside what the
model can express. Stated as an absence, never as a claim that it does
not occur.

### The conditions optimizer

Three decision variables - temperature, initial sugar concentration and
inoculum size - the three knobs a batch sugar fermentation can
realistically set. The objective is ethanol **titer**, with **yield** (g ethanol per g
sugar) and **productivity** (g/L/h) reported alongside as what that
choice costs. They are not scalarized into one weighted objective: the
trade-off between them is precisely what a reader needs to see, and
collapsing it hides the question rather than answering it.

The search is a **dense grid sweep**. The space is three bounded
dimensions and one ODE solve is cheap, so the evaluation cost that
justifies a gradient-free or Bayesian search does not exist here. A grid
is deterministic, reproducible, introduces no hyperparameters of its own
to defend, and returns the full response *surface* rather than a lone
argmax - how flat or sharp the optimum is, is more informative than where
it is. A Bayesian alternative would additionally emit an uncertainty
estimate describing a surrogate's ignorance rather than the biology's: a
number that reads as confidence while measuring nothing of the kind.

**Fermentation duration is a fixed horizon, not a fourth variable.**
Titer is monotonic in time until the fermentation stalls, so searching
over duration would drive the optimizer to its upper bound every run and
teach you only where that bound was set. The full time-course is reported
instead, putting the titer-versus-productivity stopping decision in front
of the user as a curve.

**Where a variable has a cited range, the search is hard-bounded to it.**
A request outside it is refused, not answered with a warning. Temperature
(the span of the cited cardinal temperatures) and inoculum (the 5-50%
Ahmad et al. 2021 tested) have cited ranges. **Initial sugar has none**:
its bound is an explicit gap and the search is not clamped
(`legacy/engine1/bounds.py`). The temperature bound covers only where growth is
cited to occur; the kinetic constants were fitted at one temperature, so
it is not a range over which the model is validated.

**Results are stated as relative rankings, not absolute titers.** Every
available parameter set comes from a different strain than this
project's: molasses work from a flocculating industrial strain, cardinal
temperatures from wine strains, the validation target from its own
isolate. An absolute predicted g/L inherits a strain-level error nobody
can quantify. Results are shown as an ordering for that reason, but no
source shows that the ordering survives the mismatch, and the validation
check below says it does not. The strain mismatch is stated as a standing
limitation wherever a result is shown.

### The retired engine's date-waste check

The retired engine's optimizer was checked against an independent published date-palm-waste
fermentation optimum: Ahmad et al. (2021), narrowed to its three
independently verified fields (30 C, 25% inoculum, 36-72 h). This is a
check on the [target application](CONTEXT.md). The predicted optimum
should land near it. **It does not**: the top-ranked condition is the
coldest temperature searched (cycle 19), and varying each parameter by
20% does not move it to 30 C (cycle 20). The test stays in the suite as
`xfail(strict=True)`, so a change that makes it pass must be justified by
a primary source. This is the Engine 1 counterpart of validating a
contrast's direction against a gene known to be deleted (cycle 11).

### Shape

Engine 1 is a separate `engine1/` package with its own HTTP endpoints
(the batch page), tested through that seam exactly as Engine 2 is. Inside it,
`parameters.py` holds the values and the guards, `kinetics.py` the equations,
`environment.py` the temperature model, `simulate.py` the simulate seam
(conditions in, a time course or a refusal out; `scipy.integrate.solve_ivp`
with Radau, because the equations turn stiff when the sugar runs out) and
`view.py` the page's numbers and wording. `strain_condition.py` and `strain_view.py` make the strain-condition simulation: they read the committed Trivellin table (`strains/data/`) and call the simulate seam, and nothing in `strain_comparison/` imports them or reads their output (a test enforces both directions), so measured and predicted evidence stay apart. The shared evidence vocabulary
(three result labels, four provenance tags, and term definitions drawn from
`docs/CONTEXT.md`) lives in `components.py` at the repository root with the
`terms.js` script that shows a definition on hover, tap and keyboard focus, so
every page uses one copy; it imports nothing from any app. The guards refuse
with a reason at the simulate seam and the page shows the reason beside the
field; nothing is clipped. Sugar at or below 1 g/L counts as depleted, a
definition taken from the prototype. The retired engine lives in `legacy/engine1/`, which no product code
imports (a test enforces this) and which keeps its own tests under
`tests/legacy/`. No test names an internal module, so the model, the
solver and the sweep stay free to change. Engine 1 is deliberately not
folded into `engine2/`: the two engines
being separately labelled is what the whole architecture rests on, and a
shared package invites exactly the fusion ADR-0004 forbids.

### Uncertainty bands and the paired comparison (ticket 08)

`engine1/uncertainty.py` sits beside the simulate seam and calls it; it does not
change it. A **plan** (`plan_from_config`) reads each parameter record's published
spread: a standard deviation gives a normal draw centred on the cited value, a range
gives a uniform draw across it, and the three cardinal temperatures are drawn
normally with the standard deviations of Table 1 of Lip et al. (2020). A parameter
with no published spread, or one the user typed, is **held fixed**: it is not in the
draw set at all, so it cannot vary, and the page lists every one. `draw(plan, seed, n)`
gives each parameter its own random stream, derived from the seed and the parameter's
fixed place in `CANONICAL_KEYS`, so the same seed reproduces exactly and holding one
more value fixed does not move the others' draws. `run_ensemble` solves the batch once
per draw through `simulate_conditions` and keeps every curve and three summary numbers
per draw; `Ensemble.band` is the 5th and 95th percentile at each time. `compare` runs
two scenarios on the same draws and takes B minus A draw by draw. A draw the model
refuses (a yield past the Gay-Lussac limit, cardinal temperatures out of order) is
counted and left out of both scenarios, never clipped. Cost: a draw is a full Radau
solve (about 0.07 s), so the page defaults to 100 draws and refuses fewer than 20 or
more than 200. The bands understate the real uncertainty because the held-fixed values,
which include the four modelling choices, do not vary; the cardinal temperatures are
drawn independently because the paper gives no link between their errors.

---

## yeast-GEM: planned, not built

**Status (2026-10-08): nothing below exists in the code.** It is the
recorded design for a genotype side, kept because ADR-0004 rests on it.
Simulated knockout effects on ethanol yield would be gene-to-yield
predictions, which this project does not make, so uses 2 and 3 would
need revisiting before any of it is built.

Engine 2's every claim traces to measured data. A genome-scale metabolic
model's output is a simulation, computed from stoichiometry, needing no
expression data at all. Keeping these categories separate is why
yeast-GEM sits in Engine 1, as a genotype-side prediction alongside the
existing conditions-side mechanistic yield model - not in Engine 2.

The intended connection: Engine 2 discovers candidate genes from real
data; a yeast-GEM layer in Engine 1 would then simulate the predicted
mechanistic consequence of editing a specific candidate.

**1. Single-gene knockout growth prediction.** For a given gene, knock
it out in the model and compare predicted growth rate to wild type.

**2. Ethanol flux under knockout.** Constrain the model to fermentative
conditions and compare predicted ethanol-production flux with and
without the knockout. This most directly addresses the project's
question, but is an extrapolation beyond yeast-GEM's own validated
condition (aerobic, glucose-limited, defined media) - stated explicitly
wherever this result is shown.

**3. Batch simulation across Engine 2's candidate list.** Automatically
run (1) or (2) for every gene in a candidate table Engine 2 produced,
adding a "predicted knockout effect" column. This is the concrete link
between the two engines: measured-response evidence and simulated-effect
evidence shown side by side, always separately labelled, never merged
into one number.

Scope is deliberately bounded to these three functions. Exploring
yeast-GEM's full pathway network or building flux-map visualisations is
out of scope - this was flagged from the project's earliest planning as
a time sink without a metabolic-modelling specialist, and the three
functions above are chosen specifically because each is a single,
well-defined model call.

### Conditions optimizer (ticket 09)

`engine1/optimizer.py` calls the simulate seam and does not change it. `optimize(request, params, env)`
runs a 6 by 6 by 4 grid over temperature, initial sugar and inoculum (inoculum on a log scale), then a
pattern-search refine from the best grid point. Every point is one as-run simulation with the cited
values and the tight solver tolerances. The objective is one of final ethanol, ethanol per hour
(`Metrics.productivity_g_L_h`) or time until the sugar is used up (negated, so larger is always
better); a run with no value for the objective, such as a time for a batch that never depletes, is not a
candidate. A run whose residual sugar exceeds the user's limit is infeasible. If the best and worst
feasible grid values differ by less than 0.5% of the larger magnitude, the answer is "flat": no best is
named and the page says the model cannot tell the conditions apart. A best within 0.1% of the range of a
search bound is flagged. Runtime is bounded two ways: at most 184 simulations (144 grid plus 40 refine),
so the same request always gives the same answer, and a 60 s clock that refuses the request if it is
reached. Uncertainty bands are worked out by `uncertainty.run_ensemble` for the top result only. The
Monte Carlo draws use the looser tolerances `DRAW_RTOL` and `DRAW_ATOL`; the as-run simulations, the
search and the port-fidelity check use `RTOL` and `ATOL`.
