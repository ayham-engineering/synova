# Context

Glossary for the SYNOVA project's domain vocabulary. Implementation details belong in ARCHITECTURE.md / ENGINEERING_v2.md, not here.

## Terms

**SYNOVA**
The name of this project's software, built by iGEM Team Al-Nahrain-IRAQ 2026. It is software only (the team's lab work is separate): it helps a team look at yeast fermentation of date-palm waste into ethanol from several sides without mixing kinds of evidence.

**Dry-lab software**
Software and analysis done on a computer, as opposed to wet-lab work done with cultures and instruments in a laboratory.

**RNA-seq**
A way to measure how active every gene in a sample is, by sequencing the messages (RNA) the cells are making and counting how many sequencing reads match each gene. The count for a gene, its read count, is higher when the gene is more active.

**DESeq2 results**
The output of a statistical tool, DESeq2, that compares RNA-seq counts between two groups of samples and reports, for each gene, how much its activity changed (the log2 fold change) and how sure the comparison is that the change is not chance (the adjusted p-value, padj, where a smaller number means the comparison is surer). Engine 2 can read such a table, or run the tool itself on raw counts.

**Reference group**
The group of samples that every other group is compared with, for example normal (wild-type) yeast when the other group has a gene deleted. A fold change means more or less than in the reference group, so which group is the reference decides which way a change points; Engine 2 asks the user to confirm it and never guesses.

**Contrast**
One comparison between two groups of samples, such as the gene-deleted yeast against normal yeast. A table of DESeq2 results can hold several contrasts side by side; Engine 2 asks which one to use.

**Sample role**
What each sample in a raw-counts file is for in the comparison: part of the reference group, part of the test group, or excluded.

**Candidate gene**
A gene whose activity changed in the user's experiment and so may be worth investigating, shown with what is already known about it. A candidate gene is a lead and not a result: the tool does not say that changing the gene would improve a yield or a tolerance.

**Annotation**
What is already recorded about a gene in a reference database: its standard name, a description, where it sits on the genome, and the Gene Ontology terms that label what it does.

**Catalogue match**
A gene that appears in the project's literature catalogue of 18 genes with a published ethanol or stress-tolerance experiment. A match shows that a paper reported an effect for that gene; a gene with no match is not shown to be unstudied, because the catalogue is small.

**Phenotype table**
The table published by Trivellin et al. (2023) with one row per culture well: the strain, the growth condition and the measured traits (growth rate, yield and others). Strain comparison reads it.

**Engine 2**
The measured-evidence gene-candidate-discovery tool. Every claim it makes traces to a number in the user's own uploaded data or a cited external source — never a model's inference. Produces a candidate gene list with supporting evidence, never a yield or tolerance prediction. See ARCHITECTURE.md.

**Engine 1**
The predicted-evidence counterpart to Engine 2: the **Batch kinetics model** on the conditions side, which predicts one batch fermentation and has failed its one validation comparison (see **Engine validation**). A yeast-GEM genome-scale simulation on the genotype side was once planned; it is not built and is outside the rebuild, because a gene-to-yield prediction would break the project's rule against merging measured and predicted evidence into one claim (ADR-0008). Kept strictly separate from Engine 2 so measured and predicted evidence are never blurred into one number.

**Batch kinetics model**
A model of how fast things happen in a batch fermentation: it describes how the amounts of yeast, sugar, ethanol and glycerol in one batch change hour by hour under chosen conditions. Growth slows when the sugar is very plentiful and when the ethanol the batch has made builds up. The ethanol made from each gram of sugar is a number taken from a paper, so for any batch that finishes the amount of ethanol follows from the sugar supplied, and conditions such as temperature change only how fast the batch finishes. It refuses any set of model values that would make more product than the sugar can supply. Some of its values are taken from a published source and cited individually, with the conditions they were measured under; the rest are modelling choices or assumptions, each marked as such, and none is fitted to this project's own measurements (not adjusted to match this project's own data).
_Avoid_: mechanistic yield model (the retired Ghose-Tyagi engine's name; that engine did not keep a mass balance), yield model, yield predictor

**Conditions optimizer**
The search over fermentation conditions (temperature, sugar at the start and yeast at the start, called the inoculum) for the conditions that rank best on one chosen goal: the most ethanol at the end of the run, the most ethanol made per hour, or the shortest time until the sugar is used up. Each combination tried is one run of the batch kinetics model with its cited values, and the answer is a short ranking of the best combinations found, with uncertainty bands worked out only for the top one. It is limited to a fixed number of runs and a time limit per request, which the page states. It has no cost objective, because the model prices nothing. It searches conditions only: a predicted genotype effect is never fused into what the optimizer is maximising (ADR-0004).

**Search range**
The lowest and highest value of one condition that the optimizer is allowed to try. The page's starting temperature range, 12 to 40 °C, is the range the cited growth measurements covered (Lip et al. 2020); the sugar and yeast ranges have no cited range, so their starting values are the team's choice and are shown as settings. The user may change any of them. When the best conditions found sit on the edge of a range, the page says so, because a better value may lie outside it. A range is a setting, not a validated range: it is not where the model has been shown to rank correctly.

**Flat objective**
A goal on which the conditions searched hardly differ: the best and the worst feasible combinations differ by less than 0.5% of the larger of the two. The 0.5% is a team choice with no published source. The optimizer then says that the model cannot tell the conditions apart and names no best, because any "best" would be picked by rounding noise. A single feasible combination is not a flat objective, since there is nothing to compare it with. For the ethanol at the end of the run this is the usual outcome when the sugar supplied is held about the same, because in this model the ethanol follows from the sugar a batch uses and the cited yield.

**Infeasible run**
A run the optimizer will not recommend because it leaves more sugar unused at the end than the limit the user set (wasted feedstock), or because it has no value for the chosen goal (a batch whose sugar is never used up has no time until the sugar is used up). Infeasible runs are left out of the ranking and of the flat check, and are counted on the page.

**Relative ranking**
The form Engine 1's optimizer states its answer in: which conditions are better than which on the chosen measure, not an absolute amount to expect. Time courses are shown with uncertainty bands, but every available parameter set comes from different strains and conditions than the user's, so the order of conditions is more defensible than any single predicted number. An ordering is not thereby validated: it holds only as far as the model does, and the engine's validation status (see **Engine validation**) is stated wherever a ranking is shown.

**Lumped total sugar**
Engine 1's treatment of all the fermentable sugar as one pooled substrate with one amount in the model, rather than tracking glucose and fructose separately. The model's own sugar variable is a single quantity called sugar, but its parameters are stated per gram of glucose (the units in the config, and the glucose molecular weight in the yield limit), and the sources read for the yields, the half-speed constant Ks and the maintenance cost measured them on glucose. They are applied unchanged to whatever sugar amount the user enters. Treating sucrose, or the roughly equal glucose and fructose it hydrolyses to, as if it were glucose is an assumption that no source here checks. A deliberate simplification with a stated cost: *S. cerevisiae* consumes glucose preferentially and ferments fructose more slowly, and a residue of unfermented fructose is a documented cause of stuck high-sugar fermentations. Under this simplification a stall in the model can only ever mean ethanol inhibition, so the model cannot represent the fructose-residual mechanism at all — an absence to state, never a claim that the mechanism does not occur.

**Fed-batch**
A way of growing yeast in which the tank is started with some sugar and more sugar solution is added during the run, instead of all the sugar being there at the start. Engine 1 simulates a plain batch, filled once and left to ferment, so values measured in a fed-batch come with a warning.

**Measurement conditions**
What a published value was measured under: the yeast strain, whether air was supplied, how the culture was run (batch, fed-batch or chemostat), the medium, the pH and the temperature. A value is only as good for Engine 1 as these conditions are close to the batch it simulates. Where a source does not state a condition, the page says so and does not fill it in.

**Verification level**
How much of a source was read for a parameter value: full text read, abstract only, source not reached, or no source. The level says what was read, not whether the value is right, and no team member has yet re-checked the values against the papers (not yet verified by the team). A value whose source could not be reached is marked so and is not filled in from memory.

**Date-waste consistency check**
A qualitative check of Engine 1's ranking of conditions against the only published date-palm-waste fermentation study the project has found (Ahmad et al. 2021), using the three conditions that study itself reports (30 °C, 25% inoculum, a 36 to 72 hour active window). It is not validation: the study used a different strain and medium and measured ethanol as millilitres of distillate, so only the ranking of conditions is comparable, never absolute values. In the batch kinetics model the temperature half of the ranking mostly restates the optimum-temperature input, so only the inoculum half and the flat-objective outcome carry information. The check's levels and pass criterion are fixed in the engineering log before it runs, and a failure is kept as a finding and never resolved by changing a parameter. The study's abstract reports 15% v/v ethanol, which disagrees with its own Table 2 maximum of 11.4 mL per 100 mL. The batch kinetics model failed this check on 2026-10-19 (ENGINEERING_v2.md cycle 22, step 10). The retired Ghose-Tyagi engine failed an earlier form of this check (ENGINEERING_v2.md cycles 19 and 20).
_Avoid_: date-waste validation target, validation (for this check)

**Engine validation**
The comparison of the batch kinetics model with an independent published batch fermentation whose paper supplies none of the model's parameters, using a pass criterion fixed before the comparison runs. The engine is **unvalidated** until the comparison has been run, and has **failed validation** if it was run and did not pass. Agreement with the team's earlier version of the model (port fidelity) is not validation.
_Avoid_: validated (without saying against what)

_State of Engine 1 (2026-10-19, not part of the definition):_ **failed validation**, against van Aalst et al. 2023's anaerobic batch of a CEN.PK-lineage reference strain: the model made 2.4 g/L of ethanol by 13.25 h where 7.6 g/L was measured, and took 23.7 h to use up the sugar where 13.1 h was measured (ENGINEERING_v2.md cycle 22, step 11).

**Strain-condition simulation**
A predicted time course for one Trivellin et al. strain under one of that dataset's conditions, made by carrying the strain's measured growth ratio into the **Batch kinetics model**. It is predicted evidence, kept apart from **Strain comparison** and never combined with that view's measured ranking.
_Avoid_: strain comparison, strain ranking, best strain

**Maximum specific growth rate**
The fastest rate at which a yeast population grows, as the largest slope of the logarithm of its signal over time, in 1/h (the fraction by which it grows each hour while growing fastest). Lab data computes it the way Trivellin et al. (2023) did: a smoothing spline on the log-transformed signal, with a well called no growth when the fit's r² is below 0.985.

**Growth ratio**
A strain's maximum specific growth rate under a condition divided by CEN.PK113-7D's on 20 g/L glucose, both from the same plate method (Trivellin et al. 2023). Engine 1 multiplies the model's maximum growth rate by it in a strain-condition simulation. A ratio measured in a microplate carried into a fermenter simulation is a modelling choice.

**Fermentation run**
A lab's own record of one batch fermentation: the conditions it was held at, how each thing was measured, and the yeast, sugar, ethanol and glycerol measured at each sampling time. Lab data compares it with Engine 1's simulation of the same conditions.

**Calibration**
Changing a model's numbers until its output matches data. Lab data and Engine 1 never do this: the model is only compared with data. Doing it properly would need a plan written down before anyone looks at the data, with some of the data kept back to test the result, and that is future work.

**RT-qPCR**
A way to measure how much of a gene's message (its mRNA) a sample holds: the message is copied to DNA and amplified, and the cycle at which the signal crosses a threshold (the Ct) is recorded. A lower Ct means more message. Lab data takes the raw Ct values of a lab's own experiment.

**Fold change**
How many times more (above 1) or less (below 1) of a gene's message a sample holds than a chosen calibrator sample. Lab data works it out by 2^-ΔΔCt (Livak and Schmittgen 2001), by the efficiency-corrected ratio (Pfaffl 2001) and by normalisation to several reference genes (Vandesompele et al. 2002). It is a lab measurement and never changes a prediction.

**PCR**
Polymerase chain reaction: a lab method that copies a chosen piece of DNA many times, started by two short pieces of DNA called primers. RT-qPCR is the version that first copies RNA into DNA and watches the copying as it happens.

**Off-target site**
A place in the genome other than a primer's own gene where the primer could also bind and start copying, which can give a false RT-qPCR or PCR signal. Lab data scans every coding sequence of the Ensembl reference for such sites, allowing the number of mismatches the user chooses; non-coding DNA is not searched.

**Lab measurement**
A result computed from a lab's own uploaded data, such as its growth ratio, its RT-qPCR fold change or its fermentation time course. It is measured evidence, but measured by the user and not by Trivellin et al. or the literature, and it never changes a prediction.

**Modelling choice**
A value or form that the model needs and that no source gives. It is shown wherever it acts, and the team treats it as unsupported until a published source replaces it. "Assumed" is not a source. Each one is listed as an open failure of the project's rule against unsourced values, in the requirements document, and Engine 1 shows how much each one changes a prediction (see **Sensitivity**). If a paper bears on the value without giving it for this yeast, the row keeps that citation and a warning.

**Sensitivity**
How much a result changes when one input is moved and the rest are kept. Engine 1 moves each modelling choice on its own to 80% and to 120% of the value a run uses and works the batch out again. The 20% is a size chosen to compare the choices, not a published uncertainty. A value of zero has no 20% to move, so its row says it was not computed.

**Draw**
One complete set of the model's values, each picked at random within what its source published, used to work the batch out once. Engine 1 works the batch out many times, each time with a fresh draw, and the spread of the results is the uncertainty band. A value whose source prints a standard deviation is picked from a bell-shaped (normal) distribution centred on the cited value; a value whose source prints a range is picked evenly across that range; a value with no published spread is not picked at all (see **Held-fixed value**). A draw the model refuses to run (for example, one whose yields together add up to more than the sugar supplied) is counted and left out, never adjusted to fit.

**Uncertainty band**
The shaded strip around a predicted line that holds the middle 90% of the draws at each moment: the 5th to the 95th percentile, so about 5% of the draws fall below it and about 5% above (the 5th percentile is the value that 5% of the draws fall below, and the 95th the value that 95% fall below). It shows how much the prediction moves because the published values are uncertain. It is not a forecast that a real batch will land inside it, and it is narrower than the real uncertainty (see **Held-fixed value**).

**Random seed**
The whole number that fixes the random picking. The same seed with the same inputs gives exactly the same draws and the same bands, so a result can be reproduced; a different seed gives a different set of draws, and the bands move a little.

**Held-fixed value**
A model value with no published spread, which is therefore the same in every draw. Engine 1 lists every one next to its bands. Because they are not varied, the bands understate the real uncertainty. A value the user types is held fixed too, because it has no published spread.

**Paired comparison**
A comparison of two batches in which both are worked out on the same draws, and the difference between them is taken draw by draw. It reports that difference and its 5th to 95th percentile range, not two overlapping bands, because whatever the uncertain values do to batch A they do to batch B as well: a draw that makes the yeast grow faster speeds up both batches, so it barely changes the difference between them.

**Provenance tag**
A small label beside a number that says where the number came from. There are four: **From a paper** (the number is read from a cited source), **Your setting** (you typed it in), **From your data** (it is computed from a file you uploaded) and **Modelling choice** (the model needs a value and no source gives one; see **Modelling choice**). A result label says what kind of claim a result is; a provenance tag says where one input number came from.

**Inoculum**
The yeast put into a batch at the start, given here as grams of dry yeast in each litre of broth. In the batch kinetics model a larger inoculum makes the batch finish sooner and does not change how much ethanol a finished batch makes.

**Biomass**
The dry weight of yeast cells in each litre of broth, in grams per litre. It grows as the yeast multiplies.

**Titre**
The concentration of ethanol in the liquid, in grams per litre.

**Gay-Lussac limit**
The most ethanol that chemistry allows from a given mass of sugar, 0.511 g of ethanol for every 1 g of sugar, because each sugar molecule can make at most two ethanol molecules (and two of carbon dioxide). The batch kinetics model refuses any ethanol yield above it and never lowers a refused value to fit.

**Mass-balance guard**
The check that refuses a set of yields in which the yeast, ethanol, glycerol and the carbon dioxide made with the ethanol would add up to more than the sugar that went in. It refuses with a reason and never trims the numbers to fit.

**Depletion threshold**
The sugar level at or below which the batch kinetics model counts the sugar as used up: 1 g/L. It is a definition taken from the team's prototype, not a measured value, and it is stated wherever a time to depletion is shown.

**Cardinal temperatures**
The lowest, the best and the highest temperature at which a yeast grows. The batch kinetics model slows growth away from the best temperature using them. At present they are the values fitted for the strain CEN.PK113-7D, the strain behind the growth and yield values, in Table 1 of Lip et al. (2020), each with the standard deviation the table gives. The fit came from growth in aerobic microtiter plates on 7.5 g/L glucose, not from chemostats and not from a high-sugar batch fermentation.

**Port fidelity**
Agreement between the Python version of the batch kinetics model and the team's earlier version it was copied from, at every output time. It shows the copy is faithful. It says nothing about whether the model matches a real fermentation, which only a comparison with a real, independent fermentation can show.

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

**Literature catalogue**
Engine 2's Layer 4: a hand-built literature catalogue of 18 genes that clear a fixed inclusion bar — a published experiment that manipulated the gene and reported a measured, cited ethanol or stress-tolerance outcome. Twelve rows are marked primary (from the paper that ran the experiment: Chen 2025 and Wang 2022). Six rows are marked secondary (reported by a review, Tsegaye 2024, citing another paper) and carry the note NEEDS PRIMARY VERIFICATION in the file; they have not been checked against the primary paper. The bar stays fixed as the catalogue grows. Distinct from a GO-term match (Layer 3), which indicates topical relevance, not a measured effect size.

**Shell**
The single application a user actually visits: it owns the landing page, the shared visual language and the navigation naming both engines, and mounts Engine 1 and Engine 2 beneath it. The engines remain separate applications that do not import each other or the shell — the shell composes them, it does not merge them (ADR-0005). It is the one place the measured-versus-predicted distinction is taught before a user reaches either engine's results.

**Strain comparison**
The third capability in the shell: a side-by-side comparison of the 24 *S. cerevisiae* strains in Trivellin et al. (2023) on one phenotype and a user-chosen set of the dataset's 29 conditions, with each strain's average rank and robustness R shown next to the raw values behind them. It is decision support, not a verdict on the best strain. Its evidence is **measured**, but on other strains in a lab setup, not on this project's process.
_Avoid_: strain ranking (clashes with **Relative ranking**), best strain, strain recommendation
A lab's own growth ratio, handed over by Lab data, may be shown beside the ranked table as a **Lab measurement**; it is left out of the average rank and the robustness number and never changes the ranking.

**Process profile**
A named process context (pretreated lignocellulosic waste, or none; the Sucrose and Date flesh profiles were removed on 2026-10-09 because their hints were interpretation only) that sets which conditions in the Strain comparison carry relevance hints and which gap statement is shown, together with its validation status: literature-based and untested by us. A profile flags conditions; it never hides them. The dataset's own limits do not change with the profile.

**Target application**
Date-waste fermentation's status in this project: the process SYNOVA is aimed at, not one it has run. The current wet-lab process is a sucrose medium. Evidence "on date waste" is evidence about the target application, never a description of the team's own fermentation.
_Avoid_: our substrate, our process (when meaning date waste)

**Evidence label**
The marking on every result that says what kind of evidence produced it. There are three: **Measured, published** (a number from a paper's measurements, as in Strain comparison), **Measured, your lab** (a number computed from a lab's own uploaded data) and **Predicted** (a number a model worked out, as in Engine 1). It is part of the page layout and cannot be dismissed, and it is what makes it safe for both engines to live behind one shell: without it, two kinds of claim shown in one visual style could be taken for one kind. Measured and predicted evidence are never combined into one number.

**Status semantics**
The fixed meaning of the project's two accent colours wherever a result carries a flag: **gold** means positive, significant or in-catalogue; **ochre** means flagged, caveated or needing attention — a stalled fermentation, a catalogue entry not independently verified. A status is always stated as a text label *and* a colour, never a colour alone: the caveat must travel with the number even for a reader who cannot distinguish the two hues, which is the same discipline that keeps Layer 3's osmotic-stress caveat attached to every match relying on it.

**Locus**
A gene's position on the genome — chromosome, start and end coordinates, and strand — carried through from the R64 annotation alongside the names and description that Layer 1 already resolves. A gene that does not resolve has no locus, which is distinct from a gene at an unknown position. It is reported as plain fact about where a gene sits, and carries no evidential weight of its own: position is neither a measured effect nor a predicted one. A position is reported whole or not at all — a gene the annotation places only partially carries no locus rather than a half-stated one — and strand is stated in the +/- form genome browsers use, not R64's own 1/-1 encoding.

**Cross-experiment convergence**
An optional Engine 2 analysis: when multiple experiments with a genuine two-group genetic comparison are supplied, genes significant in more than one are reported alongside an enrichment calculation against chance overlap. Internal replication evidence generated from the user's own data — distinct from literature-catalogue matching, which relies on an external source. Time-courses and condition-only comparisons are excluded, since a shared response there would not indicate a shared gene-perturbation effect.
