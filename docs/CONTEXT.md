# Context

Glossary for the SYNOVA project's domain vocabulary. Implementation details belong in ARCHITECTURE.md / ENGINEERING_v2.md, not here.

## Terms

**Engine 2**
The measured-evidence gene-candidate-discovery tool. Every claim it makes traces to a number in the user's own uploaded data or a cited external source — never a model's inference. Produces a candidate gene list with supporting evidence, never a yield or tolerance prediction. See ARCHITECTURE.md.

**Engine 1**
The predicted/simulated-evidence counterpart to Engine 2: the mechanistic yield model (conditions-side, built; its validation check fails) and a planned yeast-GEM genome-scale simulation (genotype-side; not built). Kept strictly separate from Engine 2 so measured and simulated evidence are never blurred into one number.

**Mechanistic yield model**
Engine 1's conditions-side model: a dynamic description of a batch fermentation's biomass, sugar and ethanol over time, with growth limited by sugar and inhibited by the ethanol it produces. Being dynamic rather than a closed-form yield formula is the point — it can express a fermentation that stalls before the sugar is used up, which a formula mapping conditions straight to a final number cannot. Every parameter is taken from a published source and cited individually; none is fitted to this project's own measurements, which span studies too different in substrate, strain and temperature to be pooled.

**Conditions optimizer**
The search over fermentation conditions — temperature, initial sugar concentration and inoculum size — for the conditions predicted to give the highest ethanol titer, with the yield and productivity that choice costs reported alongside rather than folded in. It searches conditions only: a predicted genotype effect from yeast-GEM is never fused into what the optimizer is maximising, so no reported number mixes a simulated flux with the kinetic model (ADR-0004). The three quantities stay three quantities, for the same reason Engine 2's three evidence kinds stay three columns.

**Cited measurement range**
The bound on an optimizer condition, set to the range over which its cited parameters were actually measured. Where a condition has one, the optimizer refuses a request outside it rather than answering with a warning attached. Not every condition has one: initial sugar has no cited range, and that is stated as a gap, not filled. A cited range is not a validated range: the temperature bound is where growth is cited to occur, not where the model has been shown to rank correctly.

**Relative ranking**
The form Engine 1's optimizer states its answer in: which conditions are better than which, not what absolute ethanol titer to expect. Every available parameter set comes from a different strain than the user's, so an absolute predicted titer inherits a strain-level error that cannot be quantified. An ordering avoids stating that number, but it is not thereby defended: no source shows that the ordering survives the mismatch, and Engine 1's validation check fails (see **Date-waste validation target**). The strain mismatch is stated as a standing limitation wherever a result is shown.

**Lumped total sugar**
Engine 1's treatment of the fermentable sugars as one pooled substrate, rather than tracking glucose and fructose separately. Both the team's process and the **Target application** supply roughly equal amounts of the two (sucrose hydrolyses to equal glucose and fructose). A deliberate simplification with a stated cost: *S. cerevisiae* consumes glucose preferentially and ferments fructose more slowly, and a residue of unfermented fructose is a documented cause of stuck high-sugar fermentations. Under this simplification a stall in the model can only ever mean ethanol inhibition, so the model cannot represent the fructose-residual mechanism at all — an absence to state, never a claim that the mechanism does not occur.

**Date-waste validation target**
The published date-palm-waste fermentation optimum (roughly 30 °C, pH 4.5, 36–72 h, high sugar load, large inoculum) that Engine 1's optimizer is checked against: an independent result on the **Target application**'s substrate (not the team's own process) that the predicted optimum should land near. It does not: the model ranks the coldest temperature searched first, a consequence of its structure rather than of one parameter value (ENGINEERING_v2.md cycles 19-20). It is the Engine 1 counterpart of validating a contrast's direction against a gene known to be deleted — this project's standing practice of testing a pipeline against a known answer before trusting an unknown one.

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
