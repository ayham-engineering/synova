> **Reversed (2026-10-19).** This spec's decision to use synthetic fixtures broke the project's rule that no data is synthetic, and it was reversed: every fixture is now real data, or real data with one named defect ([ADR-0009](../adr/0009-test-fixtures-are-small-real-subsets.md), cycle 23 of [ENGINEERING_v2.md](../ENGINEERING_v2.md)). The text below is kept unchanged as the record of what was decided.

## Problem Statement

Engine 2's analysis layers are specified but there is no way for anyone to actually put data into them. Today, using Engine 2 means opening a notebook, editing a hard-coded path, and knowing in advance which columns of a DESeq2 file matter — which restricts the tool to the person who wrote the notebook.

Worse, the two decisions that determine whether a result means anything at all are currently invisible. **Which samples form the comparison**, and **which group is the reference**, are made implicitly by whoever prepared the file. This project has already been burned by both: `EXP3.xlsx` is a single-group time-course that any structure-based reading would misinterpret as a genetic comparison, and catalogue gene signs (DAL80, MIG1, CRZ1) flipped between two runs purely because the two used opposite reference groups. A tool that lets those decisions stay implicit will produce confident, wrong, unfalsifiable output.

## Solution

A small local web application that takes a user from an uploaded file to a **normalized DE table** plus a **provenance record**, having forced every interpretive decision to be stated explicitly along the way.

The user declares which kind of file they are uploading. If it is a pre-computed DESeq2 result, Engine 2 lists the contrasts it found and the user picks one, then confirms which group that contrast treats as the reference. If it is a raw counts matrix in **clean standard input** form, Engine 2 lists the samples and the user assigns each one a role — Reference/control, Test/treatment, or Excluded — before pydeseq2 runs.

Nothing is pre-filled, nothing is guessed, and the form cannot be submitted with an interpretive question left unanswered. What comes out is a single-contrast table with a known reference group, accompanied by a record of exactly how it was produced.

## User Stories

1. As a researcher, I want to declare whether I am uploading raw counts or pre-computed DESeq2 results, so that the tool never guesses wrong about my file.
2. As a researcher, I want to upload a raw counts matrix through a browser, so that I do not have to edit a notebook path to run an analysis.
3. As a researcher, I want to upload a pre-computed DESeq2 results file, so that I can reuse differential expression work I have already done.
4. As a researcher uploading a wide multi-contrast DESeq2 file, I want to see every contrast the file contains, so that I know what my options are.
5. As a researcher, I want to select exactly one contrast to analyse, so that downstream results are unambiguous about which comparison they describe.
6. As a researcher, I want the tool to tell me which group a selected contrast treats as the reference and ask me to confirm it, so that I never inherit a sign convention I did not check.
7. As a researcher, I want to be told when an uploaded DESeq2 file contains no recognisable contrasts, so that a parsing failure is visible rather than silently producing an empty or wrong result.
8. As a researcher uploading raw counts, I want to see every sample column the file contains, so that I can see what I am working with before assigning anything.
9. As a researcher, I want to assign each sample to Reference/control, Test/treatment, or Excluded, so that the comparison I intend is stated rather than inferred.
10. As a researcher, I want the role assignment to start completely blank, so that I am never nudged into confirming a guess the tool made.
11. As a researcher, I want to be blocked from submitting while any sample is unassigned, so that no sample is silently dropped from my comparison by accident.
12. As a researcher analysing a file with more samples than my comparison needs, I want to explicitly exclude the irrelevant ones, so that I can run a two-group contrast on a subset without editing the file.
13. As a researcher, I want excluded samples recorded in the output, so that a reader can tell which samples the result is actually based on.
14. As a researcher, I want to be prevented from running a comparison where a group has fewer than two samples, so that I do not get a result that pydeseq2 cannot legitimately produce.
15. As a researcher, I want my uploaded file rejected if its counts are not integers, so that I cannot accidentally run a statistical test on TPM or FPKM values and get a plausible-looking invalid answer.
16. As a researcher, I want my uploaded file rejected if it contains duplicate sample IDs, so that a sample cannot be assigned two conflicting roles.
17. As a researcher, I want rejection messages that name the specific problem and the specific column or sample, so that I can fix my file without guessing.
18. As a researcher with a legacy experiment file, I want to be told clearly that its format is not accepted, so that I know to convert it rather than assuming the tool is broken.
19. As a researcher, I want both input paths to produce the same shaped output, so that what I learn about reading one result applies to the other.
20. As a researcher, I want the result to state which group was the reference, so that I can interpret the sign of every fold change.
21. As a researcher, I want the result to record which input path produced it, so that I can tell a pydeseq2 run of my own from a file someone handed me.
22. As a researcher, I want the result to state which filters Engine 2 applied and which were applied upstream beyond our knowledge, so that I do not over-claim about a pre-computed file's provenance.
23. As a researcher, I want genes with an undefined padj preserved as distinct from genes that were tested and found non-significant, so that "not testable" is not silently reported as "not significant".
24. As a researcher, I want to see the resulting table in the browser, so that I can confirm the run did what I expected before anything is built on top of it.
25. As a researcher, I want my upload to be discarded when I am done rather than accumulating on disk, so that the tool does not quietly retain my data.
26. As an iGEM judge or a future team member, I want to run this tool locally from the repository, so that I can reproduce what the team describes without access to their machine.
27. As a future contributor, I want the input stage to hand a well-defined structure to the analysis layers, so that I can build Layer 0 through Layer 4 without renegotiating the input contract.
28. As a maintainer, I want the interpretive decisions captured as data rather than as UI state, so that the eventual cross-experiment convergence analysis can check that only genuine two-group genetic comparisons are pooled.

## Implementation Decisions

- A new `engine2` application, served by a Python web framework (FastAPI or Flask), living in its own top-level directory. It reuses the existing project virtual environment; `pydeseq2`, the web framework, and `pytest` are added, and the pinned `requirements.txt` is updated in the same change per the repo's dependency constraint.
- **The user declares the input type.** The server does not sniff file contents to decide between raw counts and pre-computed results. This is ADR-0002.
- **Two-step flow, bridged by an upload id.** The first request parses and validates the upload and returns an upload id plus whatever the user must now decide (a sample list, or a contrast list). The second request carries the user's decisions and produces the result. State lives in memory keyed by the upload id; there is no disk persistence, because this is a single-user local tool.
- **Clean standard input** is the only accepted raw-counts shape: a `Geneid` column plus one column per sample, bare sample IDs, no group-hint row, no group prefix in column names. Validation is explicit, not assumed: counts must be integers, and duplicate sample IDs are rejected. The project's legacy files are out of scope and will fail validation by design — converting them is separate work.
- **Group confirmation assigns roles, not anonymous groups.** Each sample takes one of three states: Reference/control, Test/treatment, or Excluded. The two groups are asymmetric by construction so that a comparison with an unstated direction is unrepresentable. Nothing is pre-filled. Exclusion is an explicit choice; an untouched sample blocks submission. Each of the two groups requires at least two samples. This is ADR-0001.
- **Contrast selection is the pre-computed path's equivalent step.** Real DESeq2 output is wide and multi-contrast, so the server enumerates the contrasts present by column-suffix convention and the user selects one. The reference implied by the contrast label is then stated for the user to confirm. Enumerating available options is presentation; choosing among them remains the user's act, which is why this does not contradict ADR-0001. This is ADR-0003.
- **Both paths converge on a normalized DE table**: single contrast, `Geneid`, `log2FoldChange`, `padj` and related statistics, with a known reference group. Layers 0 through 4 consume it without knowing which path produced it.
- **A provenance record accompanies every result**, carrying the input path taken, reference and test group identity, the contrast label, the full sample-to-role assignment including exclusions, and which filters Engine 2 applied versus which are unknown-upstream. These are properties of a run rather than of a gene, so they are not columns on the gene table.
- **The low-count drop moves out of Layer 0.** Fewer-than-ten-total-reads is a property of a counts matrix, not of a results table, so it is applied before pydeseq2 on the raw path and is whatever the upstream producer did on the pre-computed path. The asymmetry is recorded in the provenance record and surfaced in output rather than hidden. ARCHITECTURE.md's Layer 0 has been updated accordingly.
- **An undefined `padj` is preserved as distinct from a non-significant one**, because "not testable" and "tested and rejected" are different claims and the convergence analysis depends on separating them.
- The result is displayed as an HTML table in the browser. No persistence layer and no export API are introduced.
- Analysis layers are stubbed at a clearly marked boundary that consumes the normalized DE table and provenance record.

## Testing Decisions

- **A good test here asserts only on what a user submits and what comes back.** No test names a parser, a validator, a role model, or any structure below the HTTP boundary, so all of that can be restructured without touching a test.
- **One seam: the application's HTTP API**, driven with the framework's test client. Every behaviour in this feature is reachable through it — upload, contrast enumeration, contrast selection, role assignment, validation rejection, and result production.
- **pydeseq2 runs for real** inside the raw-counts tests, against a small synthetic fixture (roughly 200 genes across 6 samples). This keeps the seam count at one and makes the raw path genuinely end to end. If runtime later becomes painful, a `slow` marker handles it without restructuring.
- **Fixtures are small synthetic files committed alongside the tests**, never the real files under `Data/`. The repo constraint keeps data out of git, and the real files are legacy-format, which this feature deliberately does not accept.
- Coverage should include, at minimum: both input paths end to end; contrast enumeration on a wide multi-contrast file; a file with no recognisable contrasts; reference-group confirmation; rejection of non-integer counts; rejection of duplicate sample IDs; refusal to submit with an unassigned sample; refusal to run a group of fewer than two samples; exclusion recorded in the provenance record; undefined `padj` preserved distinctly; and both paths producing the same output shape.
- **No prior art exists** — this repository currently has no tests and no test runner. `pytest` and a `tests` directory are established by this change, and this feature's tests become the prior art for everything after it.

## Out of Scope

- **Engine 2's analysis layers.** Layer 0 filtering, Layer 1 R64 translation, Layer 2 ranking, Layer 3 GO-term matching and Layer 4 catalogue matching are stubbed, not built.
- **The gene lookup mode** that searches a single gene without an upload.
- **Cross-experiment convergence.** It needs several completed runs held at once, which the single-run in-memory state model does not provide. This gap is recorded in the glossary as known future work.
- **Legacy file ingestion.** The existing `exp*.xlsx` and `med15` files, with their merged group-label rows and inconsistent header offsets, are not parsed. Converting them into clean standard input is separate work.
- **The direction sanity check** — naming a gene whose direction is known in advance and confirming it came out that way. It needs Layer 1 to resolve a gene name to a `Geneid`, so building it now would mean building a throwaway lookup.
- **Anything in Engine 1**, including the mechanistic yield model and yeast-GEM simulation.
- **Raw FASTQ input**, deployment, multi-user operation, and authentication.

## Further Notes

- The relevant reading is `docs/CONTEXT.md` for vocabulary, `docs/ARCHITECTURE.md` for the Input section and Layer 0, and ADRs 0001, 0002 and 0003. The Design-Build-Test-Learn history behind these decisions is in `docs/ENGINEERING_v2.md`, particularly cycle 11 on reference groups.
- ADR-0001 records an honest tension worth understanding before implementing: requiring clean standard input actually *discards* the signal that made the `EXP3.xlsx` single-group case detectable. That tradeoff was accepted deliberately, on the grounds that a wrong pre-fill tends to get confirmed while no pre-fill forces a statement. The protection against that failure mode is that the user must state the comparison, not that the tool catches it.
- The in-memory state model is deliberate for a single-user local tool and does not survive a move to multi-worker deployment. That is an accepted consequence, not an oversight.
- Repo constraints apply: dependency changes update the pinned lockfile, data files never enter git, and any AI model use must be disclosed in README.md. This feature introduces no AI model use.
