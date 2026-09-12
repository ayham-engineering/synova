# Context

Glossary for the SYNOVA project's domain vocabulary. Implementation details belong in ARCHITECTURE.md / ENGINEERING_v2.md, not here.

## Terms

**Engine 2**
The measured-evidence gene-candidate-discovery tool. Every claim it makes traces to a number in the user's own uploaded data or a cited external source — never a model's inference. Produces a candidate gene list with supporting evidence, never a yield or tolerance prediction. See ARCHITECTURE.md.

**Engine 1**
The predicted/simulated-evidence counterpart to Engine 2: the mechanistic yield model (conditions-side) and yeast-GEM genome-scale simulation (genotype-side, e.g. knockout growth/flux prediction). Kept strictly separate from Engine 2 so measured and simulated evidence are never blurred into one number.

**Clean standard input**
The only raw-counts file shape Engine 2 accepts: a `Geneid` column plus one column per sample, bare sample IDs, with **no group-hint row or prefix**. Counts must be integers — normalised values (TPM, FPKM) are rejected, since they yield a statistically invalid result that still looks plausible. Duplicate sample IDs are rejected. Distinct from the project's legacy raw-count files (`exp*.xlsx` etc.), which encode group hints inconsistently (a merged-cell row above the header, sometimes absent, sometimes only a single group) and are out of scope for auto-detection — converting them is a separate task.

**Group confirmation**
The step where a user assigns each sample of a raw-counts upload to one of three states — **Reference / control**, **Test / treatment**, or **Excluded** — before pydeseq2 runs. The two groups are asymmetric by construction, so a comparison whose direction is unstated cannot be submitted. Always starts blank: nothing is pre-filled or inferred from the file. Exclusion is an explicit choice, never a default, and every sample must be given a state. Each group needs at least two samples, since dispersion cannot be estimated from one replicate.

**Contrast selection**
The equivalent step on the pre-computed path. A DESeq2 results file is typically wide and multi-contrast, so Engine 2 enumerates the contrasts present and the user picks one, then confirms the reference group implied by its label. Enumerating available choices is presentation; choosing between them stays with the user.

**Normalized DE table**
The common gene-level output both input paths converge on: `Geneid, log2FoldChange, padj` (+ related statistics), for exactly one contrast, with a known reference group. An undefined `padj` (NA) means a gene was not testable, which is distinct from tested-and-not-significant. Layers 0-4 consume this table without needing to know which path produced it.

**Provenance record**
The run-level companion to the normalized DE table: input path taken, reference and test group identity, contrast label, the sample-to-role assignment including exclusions, and which filters Engine 2 applied versus which are unknown-upstream. These are properties of a run, not of a gene, and they exist so that any Engine 2 claim can be traced back to how it was produced.

**Upload id**
Server-generated key for the in-memory state bridging the upload flow (upload/parse → confirmation → run). No disk persistence — Engine 2's input stage is a single-user local tool. *Known gap:* cross-experiment convergence needs several completed runs held at once, which this single-run state model does not provide. Resolving that is future work, not part of the input stage.

**Verified catalogue**
Engine 2's Layer 4: a hand-built list of genes that clear a fixed inclusion bar — a published experiment that manipulated the gene and reported a measured, cited ethanol or stress-tolerance outcome, verified against the source paper's tables rather than its abstract. Entries are marked primary (verified directly) or secondary (reported by a review citing another paper, pending direct verification). The bar stays fixed as the catalogue grows. Distinct from a GO-term match (Layer 3), which indicates topical relevance, not a measured effect size.

**Cross-experiment convergence**
An optional Engine 2 analysis: when multiple experiments with a genuine two-group genetic comparison are supplied, genes significant in more than one are reported alongside an enrichment calculation against chance overlap. Internal replication evidence generated from the user's own data — distinct from literature-catalogue matching, which relies on an external source. Time-courses and condition-only comparisons are excluded, since a shared response there would not indicate a shared gene-perturbation effect.
