# Context

Glossary for the SYNOVA project's domain vocabulary. Implementation details belong in ARCHITECTURE.md / ENGINEERING_v2.md, not here.

## Terms

**Engine 2**
The measured-evidence gene-candidate-discovery tool. Every claim it makes traces to a number in the user's own uploaded data or a cited external source — never a model's inference. Produces a candidate gene list with supporting evidence, never a yield or tolerance prediction. See ARCHITECTURE.md.

**Engine 1**
The predicted-evidence counterpart to Engine 2: the **Batch kinetics model** on the conditions side, being rebuilt and currently unvalidated (see **Engine validation**), with no prediction shown on its page while the rebuild is in progress. A yeast-GEM genome-scale simulation on the genotype side was once planned; it is not built and is outside the rebuild, because a gene-to-yield prediction would break the project's rule against merging measured and predicted evidence into one claim (ADR-0008). Kept strictly separate from Engine 2 so measured and predicted evidence are never blurred into one number.

**Batch kinetics model**
A model of a batch fermentation that describes how the amounts of yeast, sugar, ethanol and glycerol in one batch change hour by hour under chosen conditions, with growth slowed by an excess of sugar and by the ethanol the batch makes. Final ethanol yield is a cited input and not a prediction, so for any batch that finishes the amount of ethanol follows from the sugar supplied, and conditions such as temperature change only how fast the batch finishes. It refuses any parameter set that would make more product than the sugar can supply. Every parameter is taken from a published source and cited individually, with the conditions it was measured under; none is fitted to this project's own measurements.
_Avoid_: mechanistic yield model (the retired Ghose-Tyagi engine's name; that engine did not keep a mass balance), yield model, yield predictor

**Conditions optimizer**
The search over fermentation conditions (temperature, initial sugar concentration and inoculum size) for the conditions that score best on a chosen objective such as titre, productivity or time to depletion, with the other quantities reported alongside rather than folded in. It searches conditions only: a predicted genotype effect is never fused into what the optimizer is maximising (ADR-0004). Engine 1 has no optimizer on its page while the batch kinetics model is rebuilt.

**Cited measurement range**
The bound on an optimizer condition, set to the range over which its cited parameters were actually measured. Where a condition has one, the optimizer refuses a request outside it rather than answering with a warning attached. Not every condition has one: initial sugar has no cited range, and that is stated as a gap, not filled. A cited range is not a validated range: the temperature bound is where growth is cited to occur, not where the model has been shown to rank correctly.

**Relative ranking**
The form Engine 1's optimizer states its answer in: which conditions are better than which on the chosen measure, not an absolute amount to expect. Time courses are shown with uncertainty bands, but every available parameter set comes from different strains and conditions than the user's, so the order of conditions is more defensible than any single predicted number. An ordering is not thereby validated: it holds only as far as the model does, and the engine's validation status (see **Engine validation**) is stated wherever a ranking is shown.

**Lumped total sugar**
Engine 1's treatment of the fermentable sugars as one pooled substrate, rather than tracking glucose and fructose separately. Both the team's process and the **Target application** supply roughly equal amounts of the two (sucrose hydrolyses to equal glucose and fructose). A deliberate simplification with a stated cost: *S. cerevisiae* consumes glucose preferentially and ferments fructose more slowly, and a residue of unfermented fructose is a documented cause of stuck high-sugar fermentations. Under this simplification a stall in the model can only ever mean ethanol inhibition, so the model cannot represent the fructose-residual mechanism at all — an absence to state, never a claim that the mechanism does not occur.

**Date-waste consistency check**
A qualitative check of Engine 1's ranking of conditions against the only published date-palm-waste fermentation study the project has found (Ahmad et al. 2021), using the three conditions that study itself reports (30 °C, 25% inoculum, a 36 to 72 hour active window). It is not validation: the study used a different strain and medium and measured ethanol as millilitres of distillate, so only the ranking of conditions is comparable, never absolute values. In the batch kinetics model the temperature half of the ranking mostly restates the optimum-temperature input, so only the inoculum half and the flat-objective outcome carry information. The check's levels and pass criterion are fixed in the engineering log before it runs, and a failure is kept as a finding and never resolved by changing a parameter. The retired Ghose-Tyagi engine failed an earlier form of this check (ENGINEERING_v2.md cycles 19 and 20).
_Avoid_: date-waste validation target, validation (for this check)

**Engine validation**
The comparison of the batch kinetics model with an independent published batch fermentation whose paper supplies none of the model's parameters, using a pass criterion fixed before the comparison runs. The engine is **unvalidated** until the comparison has been run, and has **failed validation** if it was run and did not pass. Agreement with the team's earlier Python model (port fidelity) and the **Date-waste consistency check** are not validation.
_Avoid_: validated (without saying against what)

**Strain-condition simulation**
A predicted time course for one Trivellin et al. strain under one of that dataset's conditions, made by carrying the strain's measured growth ratio into the **Batch kinetics model**. It is predicted evidence, kept apart from **Strain comparison** and never combined with that view's measured ranking.
_Avoid_: strain comparison, strain ranking, best strain

**Lab measurement**
A result computed from a lab's own uploaded data, such as its growth ratio, its RT-qPCR fold change or its fermentation time course. It is measured evidence, but measured by the user and not by Trivellin et al. or the literature, and it never changes a prediction.

**Modelling choice**
A value or form that the model needs and that no source gives. It is shown wherever it acts and listed as a rule failure in docs/IGEM_REQUIREMENTS.md until a primary source replaces it. "Assumed" is not a source.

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

**Shell**
The single application a user actually visits: it owns the landing page, the shared visual language and the navigation naming both engines, and mounts Engine 1 and Engine 2 beneath it. The engines remain separate applications that do not import each other or the shell — the shell composes them, it does not merge them (ADR-0005). It is the one place the measured-versus-predicted distinction is taught before a user reaches either engine's results.

**Strain comparison**
The third capability in the shell: a side-by-side comparison of the 24 *S. cerevisiae* strains in Trivellin et al. (2023) on one phenotype and a user-chosen set of the dataset's 29 conditions, with each strain's average rank and robustness R shown next to the raw values behind them. It is decision support, not a verdict on the best strain. Its evidence is **measured**, but on other strains in a lab setup, not on this project's process.
_Avoid_: strain ranking (clashes with **Relative ranking**), best strain, strain recommendation

**Process profile**
A named process context (pretreated lignocellulosic waste, or none; the Sucrose and Date flesh profiles were removed on 2026-10-09 because their hints were interpretation only) that sets which conditions in the Strain comparison carry relevance hints and which gap statement is shown, together with its validation status: literature-based and untested by us. A profile flags conditions; it never hides them. The dataset's own limits do not change with the profile.

**Target application**
Date-waste fermentation's status in this project: the process SYNOVA is aimed at, not one it has run. The current wet-lab process is a sucrose medium. Evidence "on date waste" is evidence about the target application, never a description of the team's own fermentation.
_Avoid_: our substrate, our process (when meaning date waste)

**Evidence label**
The permanent marking on every result stating which kind of evidence produced it: Engine 2's results are **measured**, Engine 1's are **predicted**. It is structural — part of the layout, never a dismissable banner — and it is what makes it safe for both engines to live behind one shell. The label answers the risk the [[Shell]] introduces: two kinds of claim visible in one visual language, which without it a reader could take for one kind.

**Status semantics**
The fixed meaning of the project's two accent colours wherever a result carries a flag: **gold** means positive, significant or in-catalogue; **ochre** means flagged, caveated or needing attention — a stalled fermentation, a catalogue entry not independently verified. A status is always stated as a text label *and* a colour, never a colour alone: the caveat must travel with the number even for a reader who cannot distinguish the two hues, which is the same discipline that keeps Layer 3's osmotic-stress caveat attached to every match relying on it.

**Locus**
A gene's position on the genome — chromosome, start and end coordinates, and strand — carried through from the R64 annotation alongside the names and description that Layer 1 already resolves. A gene that does not resolve has no locus, which is distinct from a gene at an unknown position. It is reported as plain fact about where a gene sits, and carries no evidential weight of its own: position is neither a measured effect nor a predicted one. A position is reported whole or not at all — a gene the annotation places only partially carries no locus rather than a half-stated one — and strand is stated in the +/- form genome browsers use, not R64's own 1/-1 encoding.

**Cross-experiment convergence**
An optional Engine 2 analysis: when multiple experiments with a genuine two-group genetic comparison are supplied, genes significant in more than one are reported alongside an enrichment calculation against chance overlap. Internal replication evidence generated from the user's own data — distinct from literature-catalogue matching, which relies on an external source. Time-courses and condition-only comparisons are excluded, since a shared response there would not indicate a shared gene-perturbation effect.
