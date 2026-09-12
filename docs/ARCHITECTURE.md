# SYNOVA — Engine 2 Architecture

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
deliberately chosen, cited set of terms relevant to date-waste
fermentation:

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
excluded, since date-waste fermentation does not require pretreatment and
uses hexose sugars. A broad "response to ethanol" term used heavily in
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
