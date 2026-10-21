# What this project is, right now — explained from scratch

This document is for someone who remembers the original Colab work (the
DESeq2 analysis, translating gene IDs with R64, the "layers" idea) but
has lost track of what's been built since Claude Code started writing
code. It assumes that background and nothing more. Every term is defined
the first time it's used.

> **Update (2026-10-21).** This document was first written on 2026-10-08.
> Engine 1's Ghose-Tyagi engine was retired on 2026-10-19 and replaced by a
> batch kinetics model ported from the team's browser prototype
> ([ADR-0008](adr/0008-replace-engine-1-with-the-batch-kinetics-model.md),
> engineering log cycle 22). Section 4 and section 5 now describe the
> replacement; the "Ahmad 2021 correction" in section 6 is kept as history,
> and the "validation target" it discusses is now called the date-waste
> consistency check (see [CONTEXT.md](CONTEXT.md)). Engine 2 is
> described as it was built and has since gained the Lab data app and the
> literature catalogue naming (see [ARCHITECTURE.md](ARCHITECTURE.md)).

---

## 1. The two-engine idea

The project is now split into two halves, called **Engine 2** and
**Engine 1**, kept deliberately separate in code and in every claim they
make. The split exists for one reason: they answer different kinds of
questions, and mixing their answers would let a guess disguise itself as
a measurement.

- **Engine 2 = measured evidence.** Everything Engine 2 says is either a
  number computed from data the user actually uploaded, or a citation to
  a real published experiment. Engine 2 never predicts a yield or an
  outcome — it only tells you which genes look worth investigating,
  based on what has actually been measured (by the user, or by someone
  else in a paper).
- **Engine 1 = predicted evidence.** Engine 1 is a mathematical model —
  equations describing how a fermentation is expected to behave, built
  from published lab measurements of yeast (not this project's own
  data). It computes a *prediction*, not a measurement. Its output is
  always labeled as a prediction so nobody mistakes it for something
  that was actually observed.

Right now (2026-10-21), **Engine 2 is built and working. Engine 1 has
been rebuilt and runs, but it failed both of its checks against published
fermentations**, so its output can't be used to choose fermentation
conditions. More in Section 5.

---

## 2. Engine 2, in plain terms: what does it actually do?

Engine 2 takes a table of gene-expression results (the kind of thing
DESeq2 or pydeseq2 — a free statistics tool that does the same
calculation — produces: for each gene, whether it went up or down
between two conditions, and how confident that difference is) and runs
it through five processing steps, called **layers**. Each layer adds one
more kind of check or context; nothing in a later layer overrides an
earlier one, they just accumulate.

- **Layer 0 — Filtering.** Keep only genes whose change is large enough
  (more than double, in either direction) and statistically solid enough
  (less than a 5% chance the difference is just noise) to be worth
  looking at further.
- **Layer 1 — Translation.** Gene results come out of the sequencing
  pipeline labeled with cryptic accession codes. This layer looks each
  one up in **R64** (yeast's official reference genome annotation — the
  same file used in the Colab work) and attaches the gene's actual name
  and a short description of what it does.
- **Layer 2 — Ranking.** Sort the surviving genes by how big their
  change was, biggest first, so the strongest signals are easy to find.
- **Layer 3 — Broad annotation.** Check each gene against a public
  database (SGD's Gene Ontology file — a huge list of "this gene is
  known to be involved in X biological process" tags, maintained by the
  official yeast genome database) for six specific tags relevant to
  high-sugar fermentation (see the
  [target application](CONTEXT.md)): things like "involved in ethanol handling,"
  "involved in heat response," "involved in sugar transport." If a gene
  carries one of these tags, it's flagged with which tag matched. If a
  gene doesn't match any tag, that only means "not tagged with these six
  things in this file" — it does **not** mean the gene is irrelevant.
- **Layer 4 — The literature catalogue.** This is a small, hand-built list
  (currently 18 genes) of genes that someone has *actually tested in a
  lab* and published a measured effect for — "we edited this gene and
  ethanol production went up by X%." If one of the genes surviving
  Layers 0–3 is also on this list, Engine 2 shows you the exact
  published number, the paper it came from, and what was actually done.
  This is Engine 2's strongest evidence, because it's not "this gene is
  tagged as related" — it's "someone measured this gene doing something
  useful, here's the number and the source."

There's also an optional extra: if the user uploads more than one
comparable experiment, Engine 2 can check whether the same genes show up
as significant across all of them — a basic reproducibility check, using
only the user's own data, no outside source needed.

## 3. What is "the catalogue," specifically, and what is ENA5?

"The catalogue" is Layer 4's list of 18 genes, sitting in a data file
in the project (`Data/literature_gene_catalog (2).csv`). It exists
because Layer 3's tags only tell you a gene is *associated* with a
relevant biological process in general — they don't tell you anyone ever
actually tested manipulating that gene and got a real result. The
catalogue closes that gap: it is a list of genes where someone in a real
lab either **overexpressed** it (made the cell produce more of it than
normal) or **knocked it out** (disabled it) and then measured what
happened to ethanol production or stress tolerance.

Each of the 18 rows records: which gene, what was done to it
(overexpressed or knocked out), what happened as a result, the *exact*
measured number (e.g., "+27% more ethanol than the unmodified strain
under 8% ethanol stress"), the specific stressful condition that number
applies under, and which published paper it came from.

**ENA5** is one of those 18 genes — nothing more special than the
others, except its entry needed a correction (explained in Section 6).
It codes for a protein (a "P-type ATPase") that pumps sodium out of the
cell, and the paper that studied it (Wang et al. 2022) found that adding
extra copies of ENA5 made yeast noticeably more tolerant to several
kinds of stress at once: high ethanol concentration, high heat, high
salt, and the rough conditions of real industrial feedstock (as opposed
to a clean lab medium). That combination — one gene edit helping under
several different stresses — is exactly the kind of thing this project
is looking for, since a high-sugar fermentation subjects yeast to
several stresses simultaneously (high sugar and the ethanol it's
producing itself).

The other 17 catalogue genes are the same idea applied to different
genes and different papers: some are **transcription factors** (proteins
that switch other genes on or off, so changing one of these can shift
many downstream behaviors at once) found to help with heat tolerance;
some are individual functional genes tied to a specific chemical
tolerance (like ARI1, which helps break down a toxic byproduct of
processing plant material). Six of the 18 (TRP1, MSN2, ARI1, PRO1, INO1,
GPD2) are marked lower-confidence in the catalogue, because they come
from a review article that *itself* cites other papers, rather than
being read directly from those other papers — see Section 6 for why that
distinction matters.

## 4. Engine 1, in plain terms: what does it actually compute?

Engine 1's "conditions side" (there's also a separate, never-built
"genotype side" using a different kind of model) answers a different
question than Engine 2: not "which gene should we investigate," but "what
does a model say would happen in one batch fermentation at this
temperature, sugar amount and starter-yeast amount?"

It is a **mechanistic model**: a set of equations describing how yeast,
sugar, ethanol and glycerol change hour by hour in a closed batch. It is
the **batch kinetics model** from the team's browser prototype, ported to
Python and checked to give the same numbers as the original (that check
shows the copy is faithful; it does not show the model is right). The
page shows the whole time course, not one final number, because a
fermentation that **stalls** can only be seen by following the timeline.

Two things are deliberate:

- **Final ethanol is a cited input, not a prediction.** For any batch that
  finishes, the amount of ethanol follows from the sugar supplied and a
  published yield; temperature changes only how fast the batch finishes.
  The pages say so wherever a time course is shown.
- **Uncertainty is shown, and it is understated.** The page draws a 5th to
  95th percentile band from seeded random draws, and can compare two
  batches on the same draws. Values with no published spread are held
  fixed, so the band is narrower than the real uncertainty.

On top of the simulation there is an **optimizer** that runs it across a
grid of temperatures, sugar amounts and starter amounts and ranks them,
and says "the model cannot tell these apart" when the answer is flat. A
**strain-condition simulation** can scale the growth rate by a
measured growth ratio for one of 24 strains in 17 of the 29 conditions of
Trivellin et al. 2023; the other 12 conditions are shown disabled with
their reasons.

## 5. Where Engine 1 stands (2026-10-21)

**Built:** the batch kinetics model, uncertainty bands, the optimizer, the
strain-condition simulation and the two comparisons below, all on the
Engine 1 page at `/engine1/`. Every parameter is recorded with its source,
how much of the source was read and its conditions; values the prototype
called assumptions are either sourced or shown as visible modelling
choices.

**It failed both comparisons, and nothing was changed to make it pass.**

- *Engine validation.* Checked against an independent published anaerobic
  batch (van Aalst et al. 2023, a CEN.PK-lineage yeast on 20 g/L glucose,
  whose paper supplies no model parameter), with the pass limits fixed
  before the run, the model failed all four tests. By 13.25 h it made
  2.4 g/L of ethanol against 7.6 g/L measured, and it used up the sugar
  after 23.7 h against 13.1 h measured.
- *Date-waste consistency check.* A qualitative comparison with Ahmad et
  al. 2021 (not validation). At 36 h the model ranks 30 °C with 50% seed
  culture first where the paper's best is 25%; at 72 h 22 conditions tie.

Both are kept as strict expected failures in the tests. The Engine 1 page
says "failed validation" before any run.

**Some inputs are modelling choices** with no published value behind them.
The page labels each one and shows how much it changes a prediction.

**The earlier engine** (Ghose and Tyagi 1979) was retired on 2026-10-19
because temperature acted on growth only, so it always preferred the
coldest workable temperature, and because it did not account for all the
sugar it consumed. Its code is kept in `legacy/engine1/`.

**Not built:** the genotype side (yeast-GEM), which is outside the rebuild
because a gene-to-yield prediction would merge a modelled flux with
measured evidence.

**Lab data** (`/lab-data/`) is a separate app for a lab's own
measurements: it compares a fermentation run with Engine 1's simulation
without fitting anything, works out growth rates and growth ratios from
plate curves, computes RT-qPCR fold changes from raw Ct values, and checks
primers and isolate sequences against the reference. It never changes a
prediction.

## 6. The two citation corrections — what actually happened, in plain terms

Both of these are examples of the same underlying mistake, caught and
fixed in two different places. The mistake is: **trusting a paper's
short summary of its own results, instead of checking the actual
detailed data.** A paper's abstract (its short opening summary) or its
discussion of somebody else's related work can round off, simplify, or
misattribute a number in ways its own detailed results section would
correct if you actually read it.

### The ENA5 correction (in Engine 2's catalogue)

When the ENA5 catalogue entry was first written, it repeated two
headline numbers straight from the paper's abstract: "101.67% and 27.31%
higher [ethanol] than [a comparison strain called] E-158, on normal
growth medium and on real industrial feedstock." Reading the paper's
actual results section (not just its summary) showed this was
imprecise: the 101.67% figure was actually specifically from a high-salt
test condition, not the general conditions the abstract implied, and the
27.31% figure was actually a comparison to a *different* strain (called
KF-7), not E-158 as the abstract said. The catalogue entry has been
corrected to state exactly which condition and which comparison strain
each number belongs to, with the discrepancy noted openly in the file
itself, rather than quietly fixed and forgotten.

**Lesson applied everywhere in the project now:** always trace a
specific number back to the table or figure in a paper's actual results,
never take it from the paper's own summary of itself.

### The Ahmad 2021 correction (Engine 1's validation target)

Separately, this project needs a **validation target**: a real,
published result for fermenting date waste. This is a check on the
[target application](CONTEXT.md), not on the team's own data. It exists so
that Engine 1's answer can be checked against something already known to
be true, rather than trusted blindly. (That check now runs, and fails;
see Section 5.) A paper informally
referred to in conversation as "Ahmad 2021" was identified as this
target, reporting an ideal fermentation temperature, acidity level
(pH), how long to run the fermentation, how much sugar to start with,
and how much starter yeast to use.

On a first check, this paper looked like a clean match on all five of
those numbers. A closer, second read found that **only three of the
five numbers are actually this paper's own experiment**: the
temperature (30°C), the amount of starter yeast (25%), and how long the
active fermentation lasts (36–72 hours) were all things the paper's
authors tested themselves and reported their own result for. The other
two — the acidity level and the starting sugar amount — turned out to
appear in the paper only because it was *quoting a different, earlier
paper* (by a separate group, "Azhar 2017") as background context, not
because Ahmad 2021's own team tested those two things. Worse, that
earlier paper has separately been flagged elsewhere in this project's
sourcing notes as unreliable and internally inconsistent.

So: the fix is not to throw out the Ahmad 2021 paper — it's real, and
three of its five numbers are solid, first-hand results. The fix is to
only rely on those three numbers, and to stop treating the other two as
if Ahmad 2021 itself had measured them. This is recorded directly in the
code (`engine1/parameters.py`, where each of the five numbers is now
explicitly tagged as either "this paper's own result" or "borrowed from
elsewhere"), and the GitHub-style issue ticket for building the actual
validation check (issue #18) has been rewritten to only test against the
three solid numbers.

### Where every source is tracked, going forward

Because catching these mistakes once isn't the same as catching every
future one, there's now a single running list — `docs/SOURCES.md` — of
every outside paper, dataset, or tool this project uses anywhere, for
both engines. For each one, it records exactly what was used from it,
and — critically — whether that specific thing was actually double-checked
against the source's own real data, or only taken on trust from a
summary, a review's retelling, or another paper's citation of it. Both
corrections above are recorded there in full, alongside every other
source the project currently relies on (the three catalogue papers, the
yeast reference genome, the Gene Ontology annotation file, and Engine
1's literature sources). Anyone can open that one file to answer "where
did this specific number actually come from, and how sure are we of it?"
for anything in the project.

---

## 7. One-paragraph summary

Engine 2 (built and working) turns a gene-expression dataset into a
ranked, evidence-backed shortlist of genes worth investigating, with its
strongest evidence — the literature catalogue (12 primary rows and 6
secondary rows marked as needing primary verification), including ENA5 —
being genes someone has actually tested in a lab and published a real
number for. Engine 1 (rebuilt, and failed validation) simulates a batch
fermentation with a batch kinetics model whose final ethanol is a cited
input, and ranks conditions with an optimizer; it failed both its
comparison with an independent published batch and its date-waste
consistency check, so its output is predicted evidence only. Lab data
holds a lab's own measurements apart from both engines. Two separate
citation mistakes — ENA5's abstract-vs-results mismatch, and Ahmad 2021's
borrowed pH/sugar figures — were both caught by the same discipline: never
trust a paper's summary of a number, always check its own data directly.
That discipline is tracked project-wide in `docs/SOURCES.md`.
