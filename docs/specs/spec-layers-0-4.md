> **Reversed (2026-10-19).** This spec's decision to use synthetic fixtures broke the project's rule that no data is synthetic, and it was reversed: every fixture is now real data, or real data with one named defect ([ADR-0009](../adr/0009-test-fixtures-are-small-real-subsets.md), cycle 23 of [ENGINEERING_v2.md](../ENGINEERING_v2.md)). The text below is kept unchanged as the record of what was decided.

## Problem Statement

Engine 2's input stage works: a user can upload a file, state the interpretive decisions the tool refuses to guess at, and get back a **normalized DE table** plus a **provenance record**. And then the tool stops. What comes back is a list of RefSeq accessions, fold changes and adjusted p-values — thousands of rows, every gene the file contained, in file order, with no names on them.

That is not an answer to the question Engine 2 exists to answer: *which genes are worth investigating?* To get from here to there today, a researcher goes back to a notebook — joining `R64.csv` by hand (and hitting the mitochondrial-accession collision that silently duplicates rows), grepping `sgd.gaf`, eyeballing the literature catalogue. The layers are fully designed in ARCHITECTURE.md and were deliberately stubbed out of the input-stage ticket. Nothing consumes the seam that ticket built.

There is a second, quieter problem. The evidence Engine 2 attaches to a gene comes in three kinds that must never be blurred: a number measured in the user's own data, a topical GO-term match, and a published, quantified effect from the verified catalogue. Done by hand in a notebook, those collapse into "genes I found interesting". The layers exist to keep them labelled and separate.

## Solution

The five layers become real, as a single analysis pipeline behind one endpoint, consuming exactly the seam the input stage already produces.

A normalized DE table and provenance record go in. What comes out is a ranked, annotated, catalogue-flagged gene table: significant genes only (padj < 0.05 and |log2FoldChange| > 1, the threshold stated in the output rather than buried in code), translated from accessions to systematic names, common names and functional descriptions, ordered strongest-responder first, each flagged with whichever of the project's six chosen GO terms it matches, and each flagged if it appears in the verified catalogue with its quoted effect size and citation.

Every layer states its own limits alongside its results. A gene with no GO match is reported as *not matched among the terms checked*, never as irrelevant. A gene not in the catalogue is reported as *not in an 18-entry hand-built list*, never as unstudied. An osmotic-stress match carries the caveat that the term does not distinguish salt from high-sugar stress. A gene whose padj was undefined is reported as not testable, never as not significant. The three evidence kinds stay in three separate columns and are never merged into a score.

## User Stories

1. As a researcher, I want to submit a normalized DE table and get back a finished candidate gene table, so that Engine 2 answers its own question instead of handing me a spreadsheet to finish myself.
2. As a researcher, I want only significant genes carried forward, so that I am looking at responders rather than at every gene in the genome.
3. As a researcher, I want the significance rule stated in the output as an explicit padj and fold-change threshold, so that I never have to read the source to know what "significant" meant.
4. As a researcher, I want the reason that threshold was chosen shown alongside it, so that I can defend the cutoff to a judge or a reviewer.
5. As a researcher, I want genes with an undefined padj reported as not testable rather than as not significant, so that independent-filtered and outlier genes are not silently miscounted as tested-and-rejected.
6. As a researcher, I want to see how many genes were tested, how many were not testable, and how many passed the filter, so that I can sanity-check the run against what I know about my experiment.
7. As a researcher, I want RefSeq accessions translated to systematic gene names, so that I can recognise the genes in my own results.
8. As a researcher, I want common gene names shown where one exists, so that I can search the literature for a hit without a second lookup step.
9. As a researcher, I want a functional description alongside each gene, so that I can judge plausibility without opening SGD for every row.
10. As a researcher, I want a gene whose accession does not resolve against the annotation to still appear in my results, marked unresolved, so that translation failure is visible rather than silently shrinking my table.
11. As a researcher whose table already carries systematic names, I want those accepted directly, so that I am not forced to convert identifiers I already have in the right form.
12. As a researcher, I want each gene to record how its identifier was resolved, so that I can tell a genuine annotation hit from a pass-through.
13. As a researcher analysing mitochondrial genes, I want the shared-accession collision handled by deduplication, so that my result row count is not silently inflated by a join.
14. As a researcher, I want the genes ordered by magnitude of fold change, so that the strongest responders are the first thing I read.
15. As a researcher, I want direction retained as its own field rather than folded into the ordering, so that I can still tell an upregulated gene from a downregulated one at the top of the list.
16. As a researcher, I want each gene's rank shown explicitly, so that I can refer to "the top 20" unambiguously when writing this up.
17. As a researcher, I want each gene checked against the project's chosen GO terms, so that I can see which responders relate to ethanol, heat, hexose transport or osmotic stress.
18. As a researcher, I want the specific matching GO term named on the gene, so that I know *why* it was flagged rather than just that it was.
19. As a researcher, I want the full list of terms checked, with their GO IDs, shown in the output, so that I know the exact scope of what was and was not looked for.
20. As a researcher, I want to be told that the term list is deliberately narrow and why, so that I do not mistake it for a genome-wide enrichment analysis.
21. As a researcher, I want an unmatched gene reported as "no match among the terms checked" rather than as irrelevant, so that I do not discard a real candidate on the strength of an absence.
22. As a researcher, I want a match on "response to osmotic stress" to carry its caveat wherever it is shown, so that I do not read a salt-stress annotation as evidence about high-sugar fermentation.
23. As a researcher, I want to know that pretreatment-inhibitor and pentose-metabolism terms were deliberately excluded, so that I understand the term list was curated for a high-sugar fermentation of glucose and fructose (after sucrose hydrolysis; see the [target application](../CONTEXT.md)) rather than copied from a lignocellulosic paper.
24. As a researcher, I want each gene cross-referenced against the verified catalogue, so that I can see which of my responders already have a published, measured effect.
25. As a researcher, I want a catalogue hit to show the exact intervention, the quantified effect and the condition it was measured under, so that I am reading a real experimental result and not a vague association.
26. As a researcher, I want the source paper and DOI shown on every catalogue hit, so that I can check the claim against the original tables myself.
27. As a researcher, I want a catalogue entry's primary or secondary status shown, so that I can tell a directly verified result from one still pending verification.
28. As a researcher, I want the catalogue's size and inclusion bar stated in the output, so that absence from an 18-entry list is not read as absence from the literature.
29. As a researcher, I want measured evidence, GO-term evidence and catalogue evidence kept in separate, separately labelled fields, so that they are never silently merged into one confidence number.
30. As a researcher, I want the provenance record carried through the pipeline unchanged, so that a candidate table can still be traced back to which samples and which reference group produced it.
31. As a researcher, I want the reference group restated on the annotated output, so that I can interpret the sign of every fold change without scrolling back to an earlier screen.
32. As a researcher on the pre-computed path, I want the output to keep stating that the low-count filter applied upstream is unknown to us, so that I do not over-claim about a file someone else prepared.
33. As a researcher whose filter matches nothing, I want an empty result that says so clearly, with the counts and threshold that produced it, so that I can tell "no significant genes" from "the tool broke".
34. As a researcher, I want the run to fail with a clear message naming the missing reference file when the annotation, GO or catalogue data is not present, so that I never receive a result that is quietly missing a whole layer.
35. As a future contributor, I want the five layers implemented as one pipeline module behind the existing seam, so that I can add a layer or change a threshold in one place.
36. As a future contributor, I want the layers to consume the normalized DE table without knowing which input path produced it, so that the input contract stays the only thing the two halves share.
37. As a future contributor building the direction sanity check, I want Layer 1's name resolution available, so that I can resolve a known gene name to a Geneid without building a throwaway lookup.
38. As a future contributor building cross-experiment convergence, I want each run's significant-gene set and its provenance available in one structure, so that pooling runs is a matter of collecting outputs rather than re-running analysis.
39. As an iGEM judge, I want every flag in the output to trace to either a number in the uploaded data or a citation, so that I can check that no claim came from a model's inference.
40. As a maintainer, I want the GO term list, the significance threshold and the catalogue's inclusion bar expressed as stated, inspectable data, so that changing the project's scientific commitments is a visible edit rather than a hunt through code.

## Implementation Decisions

- **One new module holds all five layers**, consuming the `NormalizedResult` seam the input stage established. The existing stub boundary is deleted, not wrapped: `/layers/stub` becomes a real endpoint. Layer functions compose in order within that module; nothing else in the application learns about layers.
- **The HTTP surface is a single JSON endpoint.** It takes a `NormalizedResult` and returns the annotated gene table plus run-level layer notes plus the unchanged provenance record. The endpoint is renamed off its `stub` path. The existing raw-counts and pre-computed golden paths continue to end on the current bare result page — wiring the annotated table into those flows is a separate, later change.
- **Output shape**: a list of gene rows, each carrying the measured fields carried in from the seam (fold change, direction, padj, testability), the Layer 1 translation fields (systematic name, common name, description, and how the identifier was resolved), the Layer 2 rank, the Layer 3 GO match (matched terms with their IDs, plus any caveat attached to a matched term), and the Layer 4 catalogue entry (intervention, quantified effect, condition, source, DOI, primary/secondary) when one exists. Alongside the rows sits a run-level block of layer notes: the threshold and its rationale, tested/not-testable/passed counts, the full list of GO terms checked and the stated reason the list is narrow, and the catalogue's size and inclusion bar. Provenance passes through unmodified.
- **The three evidence kinds stay in three fields.** No composite score, no ranking that mixes measured magnitude with GO or catalogue hits. Ranking is Layer 2's business and is fold-change magnitude only.
- **Layer 0 filter is padj < 0.05 and |log2FoldChange| > 1**, with the threshold emitted as data in the layer notes rather than living only in code. A `None` padj is not significant and is not a tested-and-rejected gene; the counts distinguish the two. The low-count drop is not part of this layer — that decision belongs to the counts matrix and is already recorded in provenance (ADR-0002).
- **Layer 1 accepts both identifier forms.** A RefSeq accession is version-stripped and joined against R64 to yield systematic name, common name and description; a Geneid that is already a systematic name is used directly. Each row records which of the two happened, or that the identifier resolved to neither. An unresolved gene stays in the table, unannotated — translation failure shrinks annotation, never the result set.
- **The R64 join deduplicates on the version-stripped identifier** before merging, because the mitochondrial accession is shared across several genes and a naive join inflates row counts. The pipeline's row count after Layer 1 equals its row count before it; this is an invariant worth asserting, not a hope.
- **Layer 3 matches against a fixed, stated set of six GO terms** — ethanol metabolic process, cellular response to ethanol, response to heat, hexose transport, hexose metabolic process, response to osmotic stress — held as inspectable data with their GO IDs, not scattered as literals. Osmotic stress carries a caveat string that travels with every match on it. GAF rows carrying a negating qualifier are not treated as matches. Matching joins the GAF to the gene's systematic name.
- **A non-match is an absence of evidence, expressed as such in the output.** The same applies to the catalogue. Neither layer ever emits a negative claim about a gene.
- **Layer 4 reads the hand-built catalogue as data**, joining on systematic name, and carries the entry's fields through verbatim — the quantified effect is quoted, never paraphrased or recomputed.
- **Reference data lives outside git** (`R64.csv`, `sgd.gaf` and the literature catalogue are all under the gitignored `Data/` directory — note the ARCHITECTURE-adjacent files are *not* at the repo root). Their location is configurable so tests can point at fixtures. A missing or unreadable reference file fails the request loudly with a message naming the file, its expected location, and the fact that it is local-only; the run never degrades into a silently partial result. These stay out of git per the repo's hard constraints and belong on Zenodo eventually.
- **Reference data is loaded once and cached** for the process, not re-parsed per request — the GAF is ~139k lines. Cache invalidation is out of scope for a single-user local tool.
- **No new dependency is expected**; if one proves necessary, the pinned `requirements.txt` is updated in the same change per the repo's constraints.
- **No AI model is used anywhere in these layers.** Every field is either a number from the upload or a value copied from a cited external file. This is the commitment in ARCHITECTURE.md's "what Engine 2 does not do", and it is why the output needs no README AI disclosure.

## Testing Decisions

- **A good test here asserts only on what goes into the endpoint and what comes back.** No test names the pipeline module, a layer function, a loader, or a join. All of that can be restructured freely; the tests only know the HTTP contract. This is the discipline the input-stage tests already established.
- **One seam: the application's HTTP API**, driven with FastAPI's test client, exactly as in `tests/test_precomputed_flow.py` and `tests/test_raw_counts_flow.py`. No new seam is introduced — the endpoint that was stubbed becomes the endpoint that is tested. `tests/test_layers_stub.py` is rewritten in place rather than joined by a parallel file.
- **Reference data is synthetic and committed with the tests**: a small R64-shaped CSV (a handful of genes, including a deliberate shared-accession collision), a small GAF-shaped file (a few genes annotated to the real six GO terms, one carrying a negating qualifier, one annotated to an unrelated term), and a small catalogue CSV with one primary and one secondary entry. Never the real files under `Data/` — they are gitignored, and a test that depends on a local-only file is a test that fails on a clean clone.
- **pydeseq2 is not re-tested.** It already runs for real in the raw-counts flow tests; these layers consume a normalized table and have no reason to invoke it.
- Coverage should include, at minimum: a gene above threshold surviving and one below it dropped; an undefined-padj gene excluded but counted separately from tested-and-rejected; the threshold and counts present in the output; a RefSeq accession translated to systematic name, common name and description; a systematic-name Geneid passing through with its resolution recorded; an unresolved identifier kept in the table unannotated; the shared-accession case not inflating the row count; ordering by fold-change magnitude with direction preserved independently; a GO match naming its specific term; an osmotic-stress match carrying its caveat; a negating GAF qualifier not counted as a match; an unmatched gene expressed as no-match-among-terms-checked rather than as irrelevant; a catalogue hit carrying intervention, quantified effect, condition, source, DOI and primary/secondary status; a gene absent from the catalogue expressed as absence-from-a-small-list; provenance returned unchanged, including the unknown-upstream filter note on the pre-computed path; an empty result when nothing passes the filter, with counts and threshold still present; and a clear, file-naming failure when a reference file is missing.
- **Prior art is the input-stage test suite.** Its shape — one HTTP seam, synthetic fixtures, assertions phrased in the user's vocabulary rather than the code's — is the pattern to follow.

## Out of Scope

- **Cross-experiment convergence.** It needs several completed runs held at once, which the single-run in-memory state model does not provide. This spec makes each run's output a clean unit to pool later; it does not do the pooling.
- **Gene lookup mode** — searching a single gene by name with no upload. It reuses Layers 3 and 4, but it is a different entry point with its own interaction, and belongs in its own ticket.
- **The direction sanity check.** This spec unblocks it by giving Layer 1 a real name resolution, but does not build it.
- **Wiring the annotated table into the two browser golden paths.** The raw-counts and pre-computed flows continue to end on the existing bare result page; replacing that rendering is a follow-up.
- **Export** — CSV or otherwise — persistence, and any accumulation of results across requests.
- **Enrichment statistics of any kind**, including GO enrichment. Layer 3 is per-gene term matching, deliberately, not an enrichment analysis.
- **Growing the verified catalogue.** The 18 entries are consumed as they are; adding to them is curation work under a fixed inclusion bar, not an engineering change.
- **Legacy file ingestion, raw FASTQ input, deployment, multi-user operation, authentication**, and **anything in Engine 1**, including yeast-GEM.

## Further Notes

- Required reading: `docs/ARCHITECTURE.md`, "The five layers", which specifies all five including the exact GO term table and the reasoning behind its narrowness; `docs/CONTEXT.md` for vocabulary (**normalized DE table**, **provenance record**, **verified catalogue**); ADR-0002 for why the seam exists and why the low-count drop is not Layer 0's job. `docs/specs/spec-input-stage.md` is the ticket this one continues, and its "Out of Scope" section is where these layers were deferred from.
- The mitochondrial shared-accession collision is a real, documented bug this project has already hit — `docs/DATA.md` warns about it on `R64.csv`, and `experiments/experiment_3_engine2.ipynb` performs exactly this join. That notebook is useful prior art for what the layers do, but it is exploratory code and not a shape to copy.
- Repo constraints apply: data files never enter git, dependency changes update the pinned lockfile, repo stays under 50MB. The local-only reference files are a data dependency an implementer must have in place; they are not obtainable from the repository.
- The strongest temptation in this feature is a composite "candidate score" that fuses fold change, GO match and catalogue presence into one ranked number. It would look impressive and would destroy the one property that makes Engine 2 defensible — that every claim traces to a measurement or a citation, separately labelled. Three columns, not one number.
