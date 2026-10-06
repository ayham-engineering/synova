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
deliberately chosen, cited set of terms relevant to a high-sugar hexose
fermentation - the current sucrose-medium process and date-waste
fermentation, the target application:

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
excluded, since neither the sucrose medium nor the planned date-flesh
extension of the target application requires pretreatment or supplies
pentose sugars. A broad "response to ethanol" term used heavily in
animal behavioural-genetics literature was checked and excluded from
matching to avoid pulling in irrelevant annotations. "Response to osmotic
stress" is retained but flagged: it covers both salt and high-sugar
stress, and does not distinguish them - a caveat shown wherever this term
is the basis of a match.

A gene matching one of these terms is flagged, with the specific term
shown. A gene *not* matching is not claimed to be irrelevant - only that
no match was found among the terms checked. This distinction is stated
in the tool's output.

### Layer 4 - Verified catalogue
A small (currently 18-gene), hand-built catalogue of genes with
published, experimentally measured ethanol or stress-tolerance effects.
Each entry records the exact intervention, quantified effect, condition,
and source, verified against the original paper's tables (not its
abstract). Entries are marked primary (verified directly) or secondary
(reported by a review citing another paper, pending direct verification).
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
2. Whether the gene is in the verified catalogue, with its exact quoted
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

## Engine 1: the mechanistic yield model and conditions optimizer

Engine 1 is the predicted-evidence counterpart to Engine 2. Where Engine
2 reports what was measured, Engine 1 reports what a model computes. It
has two sides: a **conditions side** (this section) and a **genotype
side** (yeast-GEM, below). They are never combined into one number - see
ADR-0004.

### The mechanistic yield model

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

Being dynamic is the point. The modelled process is high-sugar (the
current ~250-300 g/L sucrose medium, and date waste as the target
application), and the failure that matters there is a fermentation that stalls before the
sugar is used up. A closed-form expression mapping conditions to a final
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
kinetic dataset on date substrate and found none. The closest candidates
are on cane molasses (Phisalaphong et al. 2006, 12 parameters with
Arrhenius and polynomial temperature relations) and on sugarcane under
very-high-gravity conditions. We **declined** to adopt either wholesale:
doing so would mean replacing Ghose-Tyagi with a different model form and
inheriting a dozen parameters - including polynomial inhibition fits -
from a single paper on a single flocculating industrial strain. Instead
the maximum specific growth rate is made temperature-dependent through a
cardinal-temperature relation with cited cardinal values, and the
inhibition parameters are held temperature-independent. That last point
is a real limitation, stated in the output wherever a result is shown:
the molasses work found ethanol and sugar inhibition both *strengthen*
with temperature, so this model understates inhibition at the warm end of
its range.

**Sugars are lumped.** Hydrolysed sucrose, like the sugars of date waste
(the target application), is roughly half glucose and half fructose, and
is modelled as one pooled substrate. *S. cerevisiae* is
glucophilic - it takes glucose preferentially and ferments fructose more
slowly, and residual unfermented fructose is a documented cause of stuck
high-sugar fermentations. Under the lumped treatment a stall in the model
can only mean ethanol inhibition, so this mechanism is outside what the
model can express. Stated as an absence, never as a claim that it does
not occur.

### The conditions optimizer

Three decision variables - temperature, initial sugar concentration and
inoculum size - the three knobs a batch sugar fermentation (the sucrose
medium now, date waste as the target application) can realistically set. The objective is ethanol **titer**, with **yield** (g ethanol per g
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

**The search is hard-bounded to the cited measurement range.** Each
variable is confined to the range over which its parameters were actually
measured, and an optimum outside those bounds is not reported at all -
not reported with a warning. Extrapolation past a model's validated
condition is a hazard this architecture already names for yeast-GEM's
ethanol flux; Engine 1 does not get to reintroduce it.

**Results are stated as relative rankings, not absolute titers.** Every
available parameter set comes from a different strain than this
project's: molasses work from a flocculating industrial strain, cardinal
temperatures from wine strains, the validation target from its own
isolate. An absolute predicted g/L inherits a strain-level error nobody
can quantify, while the *ordering* of conditions largely survives it. The
strain mismatch is stated as a standing limitation wherever a result is
shown. This is the same restraint that makes Engine 2 produce a candidate
list rather than a yield prediction.

### Validation

The optimizer is checked against an independent published date-palm-waste
fermentation optimum - a target-application check, since date waste is
the process SYNOVA is aimed at, not the sucrose medium it currently runs (roughly 30 C, pH 4.5, 36-72 h, high sugar load,
large inoculum). The predicted optimum should land near it; if it does
not, the parameter set is wrong. 30 C sits inside the temperature range
where the cited Arrhenius behaviour holds, so the check is run where the
model is entitled to speak. This is the Engine 1 counterpart of
validating a contrast's direction against a gene known to be deleted
(ENGINEERING_v2.md, cycle 11) - test the pipeline against a known answer
before trusting it on an unknown one.

### Shape

Engine 1 is a separate `engine1/` package with its own HTTP endpoints,
tested through that seam exactly as Engine 2 is - no test names an
internal module, so the ODE, the solver and the sweep stay free to
change. It is deliberately not folded into `engine2/`: the two engines
being separately labelled is what the whole architecture rests on, and a
shared package invites exactly the fusion ADR-0004 forbids.

---

## yeast-GEM: three ways it is used, and why it lives in Engine 1

Engine 2's every claim traces to measured data. A genome-scale metabolic
model's output is a simulation, computed from stoichiometry, needing no
expression data at all. Keeping these categories separate is why
yeast-GEM sits in Engine 1, as a genotype-side prediction alongside the
existing conditions-side mechanistic yield model - not in Engine 2.

The two engines connect: Engine 2 discovers candidate genes from real
data; Engine 1's yeast-GEM layer can then simulate the predicted
mechanistic consequence of editing a specific candidate.

**1. Single-gene knockout growth prediction.** For a given gene, knock
it out in the model and compare predicted growth rate to wild type.
Cites yeast-GEM's own validated accuracy: 90.2% agreement with the
Stanford yeast gene-deletion collection on essentiality.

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
