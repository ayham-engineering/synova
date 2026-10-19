# Engine 1's optimizer searches conditions only; yeast-GEM predictions never enter its objective

Engine 1 pairs a conditions-side mechanistic yield model with a genotype-side
yeast-GEM layer, so the obvious next step is to let the optimizer search
conditions and candidate gene edits jointly — picking the temperature, initial
sugar, inoculum *and* knockout that together maximise predicted ethanol. We
decided against it. The optimizer varies conditions only; yeast-GEM stays a
separate, per-gene query that answers "what does editing this candidate predict"
and whose output is read beside the optimizer's, never inside it.

A joint search needs a quantitative bridge from a yeast-GEM flux ratio to a
kinetic parameter of the fermentation ODE, and no such bridge is validated.
yeast-GEM's own validated condition is aerobic, glucose-limited, defined media
— not a high-sugar date-waste fermentation — so any such conversion factor would
be invented by us, and the resulting optimum would be a single number fusing a
simulated flux with literature-parameterised kinetics, with no way to say
afterwards which half moved it. That is the same failure the layers spec names
as its strongest temptation: a composite score that looks impressive and
destroys traceability. The rule is the same here as there — separate numbers,
separately labelled, never one fused number.

The cost of being wrong is asymmetric, which is why this is worth fixing now
rather than trying and backing out. Fusing the two is easy to build and very
hard to un-report: once a "predicted optimal condition + edit" figure exists, it
travels into a wiki, a poster and a presentation, and every claim downstream of
it inherits a provenance nobody can reconstruct. Keeping the search
conditions-only leaves the composition available in the honest direction —
Engine 2 discovers a candidate, yeast-GEM predicts that candidate's metabolic
consequence, and the optimizer independently states the conditions worth running
— which is the reading a judge can check line by line.

**Note (2026-10-06, issue #34).** "a high-sugar date-waste fermentation" above
was written when date waste was treated as the project's process. Date waste is
the [target application](../CONTEXT.md), not a tested condition. The decision
is unchanged: yeast-GEM's validated condition matches neither the team's
process nor the target application.

**Note (2026-10-19, ADR-0008).** The conditions engine this ADR calls the
"mechanistic yield model" was retired and is being replaced by a batch kinetics
model. The decision about the optimizer's scope is unchanged.

**Note (2026-10-19, ticket 09).** The optimizer now exists, in the rebuilt Engine 1 (`engine1/optimizer.py`,
ported from the team's browser prototype). Its scope is the one this ADR set: it searches temperature,
initial sugar and inoculum only, for one of three objectives (ethanol at the end, ethanol per hour, time
until the sugar is used up), and no genotype effect enters what it ranks. The scope did not change, so no
new ADR was written. It has no economic objective because the model has no costs.

**Note (2026-10-08, issue #43).** The yeast-GEM layer this ADR pairs with
the optimizer has not been built; nothing in the code calls a metabolic
model. The decision still governs any future genotype side. Simulated
knockout effects on ethanol yield would themselves be gene-to-yield
predictions, which the project does not make, so that part of the
composition above would need its own decision first.
