# What this project is, right now — explained from scratch

This document is for someone who remembers the original Colab work (the
DESeq2 analysis, translating gene IDs with R64, the "layers" idea) but
has lost track of what's been built since Claude Code started writing
code. It assumes that background and nothing more. Every term is defined
the first time it's used.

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

Right now, **Engine 2 is largely built and working. Engine 1 exists so
far only as its foundation: the input side (the numbers it will need)
has been researched and partly filled in, but the actual calculation
engine — the part that runs the model and produces an answer — has not
been built yet.** More on exactly what's missing in Section 5.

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
  high-sugar fermentation (the team's sucrose medium now, date waste
  as the target application): things like "involved in ethanol handling,"
  "involved in heat response," "involved in sugar transport." If a gene
  carries one of these tags, it's flagged with which tag matched. If a
  gene doesn't match any tag, that only means "not tagged with these six
  things in this file" — it does **not** mean the gene is irrelevant.
- **Layer 4 — The verified catalogue.** This is a small, hand-built list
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
producing itself). Heat is not one of them for this project: the
process runs at about 30 °C.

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

## 4. Engine 1, in plain terms: what would it actually compute?

Engine 1's "conditions side" (there's also a separate, not-yet-started
"genotype side" using a different kind of model — out of scope here) is
meant to answer a different question than Engine 2: not "which gene
should we investigate," but "what fermentation setup — what temperature,
how much sugar, how much starter yeast — should we run?"

It's built around a **mechanistic model**: a set of equations describing
how a fermentation actually behaves over time, based on real, accepted
biology, rather than a curve fitted blindly to data with no explanation
for its shape. Specifically:

- Yeast growth speeds up as sugar is available and slows both as sugar
  runs low *and* at high sugar concentration (too much sugar is itself
  inhibiting, not just too little) — and slows further as ethanol builds
  up, up to a "critical" ethanol level where growth stops entirely.
- Ethanol production follows the same shape as growth (limited by too
  little or too much sugar, inhibited by ethanol up to its own critical
  level), but with its own separately-fitted numbers, since the yeast
  doesn't necessarily slow down producing ethanol at exactly the same
  point it slows down growing.
- Both of these together are called the **Ghose-Tyagi model**, named
  after the two scientists who published it in 1979 on a real, measured
  fermentation - every number in it was read directly from that paper,
  not estimated.
- How fast the yeast can grow at all also depends on temperature, via
  three reference points: the temperature below which it can't grow at
  all, its favorite temperature, and the temperature above which it
  can't grow at all (called **cardinal temperatures**).

The model is deliberately a *simulation over time*, not a single
formula that spits out one final number, because the failure mode that
actually matters — a fermentation that **stalls** (grinds to a halt
before all the sugar is used, wasting the batch) — can only show up if
you track the whole timeline, not just the ending.

Once built, an **optimizer** would run this simulation across a grid of
different temperatures, sugar amounts, and starter-yeast amounts, and
report which combinations look best — as a *ranking*, deliberately never
as one single "guaranteed" ethanol number, because the underlying
measurements all come from different yeast strains than the one this
project will actually use, so an exact number would be more confident
than the evidence supports.

## 5. What's actually done vs. still missing in Engine 1

This is the part most likely to have gotten lost since the Colab days,
so to be blunt about where things stand right now:

**Done:** the equations above have been decided on (which model shape to
use, and why), and every number the equations need has been individually
hunted down in the published literature, with a note on exactly where
each one came from — real published papers, checked against their actual
data tables rather than trusted from a quick summary. This research and
its results live in `engine1/parameters.py` (the actual numbers, held as
plain, readable data) and `docs/research/engine1-kinetic-parameters-sourcing.md`
(the detailed account of what was searched and found).

**Update — the core numbers were found.** An earlier pass hit a paywall
on every attempt to read the Ghose-Tyagi paper's actual data table (the
paper is well known and its citation is real, but every publisher page
and mirror checked served only the abstract), leaving seven of the ten
needed numbers as explicit, honest gaps rather than guesses. A later
pass located and read the paper's own full text directly, and it turned
out to describe a richer model than originally planned — sugar itself
turns out to be inhibiting at high concentration too, not just growth-
limiting at low concentration, which the earlier simplified plan didn't
account for — and it reports all ten of the numbers the richer model
needs, fitted on a real fermentation. Every one of those ten numbers is
now recorded in `engine1/parameters.py` with the paper's own table it
came from. The cardinal temperatures are still recorded as a *range*
across several different lab yeast strains rather than one single
number for one specific strain — a decision still waiting to be made —
and every number, cardinal temperatures included, still carries the
same caveat: it comes from a different yeast strain and a different
substrate than this project's own, an error nobody can currently put a
size on. **No number was ever invented or estimated** — the project's
working rule remains that an honestly-recorded gap is fine, a
plausible-sounding guess dressed up as data is not, and this update is
what happens when a genuine search later succeeds rather than an
exception to that rule.

**Also not built yet:** the actual running simulation (the code that
solves these equations over time) and the optimizer that sweeps through
different conditions. Nothing in the project currently produces an
Engine 1 prediction end-to-end — what exists is the fully-cited
*ingredient list* the simulation will run on, plus a couple of real test
papers to check the eventual answer against (see Section 6), plus a
first HTTP endpoint that returns that ingredient list (with its
citations and standing limitations) over the network so it can be
inspected without opening the repo. Building the simulation itself is
the next piece of work.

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
published result for fermenting date waste. Date waste is the target
application - the team's current process is a sucrose medium - so this
is a check on the target application, not on the team's own data. It
exists so that once Engine 1's
simulation exists, its answer can be checked against something already
known to be true, rather than trusted blindly. A paper informally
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
strongest evidence — the 18-gene catalogue, including ENA5 — being genes
someone has actually tested in a lab and published a real number for.
Engine 1 (foundation only, not yet running) is meant to instead predict
which fermentation conditions (temperature, sugar, starter amount) work
best, using textbook fermentation equations; the equations and their
citations are worked out, but 7 of the 10 numbers they need are honest,
documented gaps rather than invented placeholders, and the actual
running simulation hasn't been built yet. Two separate citation mistakes
— ENA5's abstract-vs-results mismatch, and Ahmad 2021's borrowed pH/sugar
figures — were both caught by the same discipline: never trust a
paper's summary of a number, always check its own data directly. That
discipline is now tracked project-wide in `docs/SOURCES.md`.
