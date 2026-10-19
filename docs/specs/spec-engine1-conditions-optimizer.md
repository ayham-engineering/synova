> **Superseded (2026-10-19).** This spec describes the retired Ghose-Tyagi engine, now kept in `legacy/engine1/` ([ADR-0008](../adr/0008-replace-engine-1-with-the-batch-kinetics-model.md)). Its terms "mechanistic yield model" and "date-waste validation target" are now called the batch kinetics model and the date-waste consistency check in [CONTEXT.md](../CONTEXT.md). The text below is kept unchanged as the record of what was specified.

> **Status (2026-10-08, issue #43).** Built, and its validation check fails (ENGINEERING_v2.md cycles 19-20). Read the statements below against what was built:
> - The model is Ghose-Tyagi in full (Haldane substrate inhibition plus linear ethanol inhibition, on growth and on production separately), not Monod growth with Luedeking-Piret ethanol formation as written under Solution and Implementation Decisions.
> - Only temperature and inoculum are bounded; initial sugar has no cited range and is not clamped (stories 25-26, "Hard bounds").
> - The validation check does not recover the published optimum. "Entitled to speak" (story 34, Testing Decisions) overstated it: the cited cardinal-temperature range covers growth rate in aerobic microtiter plates, not the model.
> - "The molasses work found ethanol and sugar inhibition both strengthen with temperature" (Temperature dependence) has no source in this repo; the molasses paper was never read in full. Withdrawn.
> - The parameter values were later found in full text (cycle 17); the "not yet in hand" note under Further Notes is historical.
> - See "Future work" at the end.

## Problem Statement

SYNOVA can tell a team which genes are worth investigating, but nothing in the tool says anything about the conditions to actually run a fermentation under. Engine 2 discovers candidates from measured expression data and deliberately refuses to predict yield. That leaves the conditions side of the project — the temperature, sugar load and inoculum a fermentation should use (see the [target application](../CONTEXT.md) for how the team's process and date waste relate) — with no answer at all beyond whatever a single published paper happened to report.

The team needs a way to ask "which fermentation conditions should we run?" and get an answer that is defensible line by line: every parameter traceable to a citation, every limitation stated, and no number presented with more confidence than the evidence behind it supports. The temptation this problem creates is a model that emits a confident-looking predicted ethanol titer, which would be the most impressive and least defensible thing the project could produce.

## Solution

Engine 1's conditions side: a **mechanistic yield model** of a batch fermentation, and a **conditions optimizer** that sweeps fermentation conditions through it and reports which are better than which.

The model describes biomass, sugar and ethanol over time — Monod-type growth limited by sugar, inhibited by the ethanol the culture produces (Ghose-Tyagi linear inhibition to a critical ethanol concentration), with ethanol formed by a Luedeking-Piret relation. It is dynamic rather than a closed-form yield formula because the failure that matters in high-sugar fermentation (the team's process and the [target application](../CONTEXT.md) alike) is a fermentation that stalls before the sugar is used up, and a formula mapping conditions straight to a final number cannot represent a stall at all.

The optimizer sweeps a dense grid over three conditions — temperature, initial sugar concentration, inoculum size — inside hard bounds set by the range over which the cited parameters were actually measured. It reports the full response surface, the ranked ordering of conditions, and the time-course at the top-ranked point. It reports **relative rankings, not absolute predicted titers**, because every available parameter set comes from a different strain than this project's.

Every kinetic parameter is taken from a published source and cited individually. None is fitted to this project's own measurements. The model's known limitations travel with its output the way Layer 3's osmotic-stress caveat travels with every match on that term.

## User Stories

1. As a team member planning a fermentation, I want to ask which conditions are predicted to give the most ethanol, so that I have a reasoned starting point instead of copying one paper's numbers.
2. As a team member, I want the answer expressed as a ranking of conditions rather than an absolute predicted titer, so that I do not quote a number that a strain mismatch makes indefensible.
3. As a team member, I want the full response surface returned rather than only the best point, so that I can see whether the optimum is a sharp peak or a broad plateau.
4. As a team member, I want a broad plateau to be visible as such, so that I can choose a cheaper or more practical point that performs nearly as well.
5. As a team member, I want to vary temperature, so that I can find the thermal operating point rather than assuming 30 C because a paper used it.
6. As a team member, I want to vary initial sugar concentration, so that I can see where the high-sugar load starts costing me more in stalling than it gains in titer.
7. As a team member, I want to vary inoculum size, so that I can trade starter culture cost against fermentation speed.
8. As a team member, I want ethanol titer as the headline objective, so that the answer addresses the quantity the project actually cares about producing.
9. As a team member, I want yield (g ethanol per g sugar) reported alongside titer at every grid point, so that I can see what the titer-maximising choice wastes.
10. As a team member, I want productivity (g/L/h) reported alongside titer at every grid point, so that I can see what the titer-maximising choice costs in time.
11. As a team member, I want titer, yield and productivity kept as three separate numbers, so that no weighted composite hides the trade-off I am supposed to be making.
12. As a team member, I want the time-course at the best point returned, so that I can choose my own stopping time rather than accepting a fixed horizon's implied one.
13. As a team member, I want the time-course to show sugar, biomass and ethanol together, so that I can see whether the fermentation completed or stalled with sugar left over.
14. As a team member, I want a stalled fermentation to be visible in the output, so that a high-sugar condition that fails is not silently reported as merely lower-titer.
15. As a team member, I want fermentation duration fixed rather than optimized, so that the optimizer does not simply run to whatever upper time bound I happened to set.
16. As a team member, I want to set the fixed horizon per run, so that I can model a 48-hour and a 72-hour process without editing code.
17. As a team member, I want every kinetic parameter used in a run returned with the run, so that I can check each one against its source.
18. As a team member, I want each parameter to carry its own citation, so that I can defend individual numbers rather than a paper as a whole.
19. As a team member, I want the parameters to be inspectable without reading code, so that a teammate who does not write Python can review the science.
20. As a team member, I want to know that no parameter was fitted to our own yield measurements, so that I can state plainly that the model is not circular.
21. As a team member, I want the strain-mismatch limitation stated in every result, so that nobody downstream reads a ranking as a strain-specific prediction.
22. As a team member, I want the temperature-independent-inhibition limitation stated in every result, so that a reader knows the model understates inhibition at the warm end of its range.
23. As a team member, I want the lumped-sugar simplification stated in every result, so that a reader knows a modelled stall can only mean ethanol inhibition and never fructose residue.
24. As a team member, I want the lumped-sugar note phrased as an absence of representation, so that it is never read as a claim that fructose-residual stalling does not occur.
25. As a team member, I want each decision variable hard-bounded to the range its parameters were measured over, so that the optimizer cannot answer with an extrapolation.
26. As a team member, I want a request that asks for conditions outside those bounds to be refused, so that I find out I over-reached rather than receiving a plausible wrong answer.
27. As a team member, I want the refusal to name which variable was out of range and what the permitted range is, so that I can correct the request without guessing.
28. As a team member, I want the enforced bounds returned with every successful run too, so that I can see what the search was allowed to consider.
29. As a team member, I want the grid resolution to be mine to set, so that I can sweep coarsely while exploring and finely when I have narrowed the region.
30. As a team member, I want the same request to give the same answer every time, so that a result I show someone can be reproduced exactly.
31. As a team member, I want no optimizer hyperparameters of its own to tune, so that there is nothing in the search itself that I would have to defend.
32. As a reviewer of this project, I want the optimizer's answer checked against an independent published date-waste optimum (a check on the [target application](../CONTEXT.md), not on the team's own process), so that I know the parameter set was tested against a known answer and not merely assembled.
33. As a reviewer, I want that check to fail loudly if the predicted optimum drifts away from the published one, so that a bad parameter change cannot land unnoticed.
34. As a team member, I want the validation check run at a temperature inside the model's valid range, so that the test exercises the model where it is entitled to speak.
35. As a team member, I want Engine 1 kept in its own package separate from Engine 2, so that measured and predicted evidence never share a module.
36. As a team member, I want the optimizer to search conditions only, so that no reported number fuses a simulated genotype effect with the kinetic model (ADR-0004).
37. As a team member, I want yeast-GEM's predictions to remain a separate query read beside the optimizer's output, so that I can always say which half of an argument came from which model.
38. As a team member, I want Engine 1's results labelled as predicted evidence, so that they are never mistaken for the measured evidence Engine 2 produces.
39. As a developer, I want Engine 1 driven through an HTTP seam like Engine 2, so that its internals stay free to change without rewriting tests.
40. As a developer, I want no test naming the ODE solver, the sweep, or the parameter table, so that I can restructure any of them freely.
41. As a developer, I want a missing or malformed grid specification rejected with a message naming the problem, so that a bad request never becomes a silently empty sweep.
42. As a developer, I want the run to complete fast enough to iterate on, so that exploring the grid is not a batch job.

## Implementation Decisions

- **A new `engine1/` package with its own FastAPI application object**, not routes added to `engine2.app`. The two engines being separately labelled is what the architecture rests on, and a shared app is the first quiet step toward the fusion ADR-0004 forbids. Practically, `tests/conftest.py` has an autouse fixture forcing `ENGINE2_*` reference-data paths onto every test; Engine 1 has no reference files and must not inherit it.

- **One HTTP endpoint is the entire seam.** It accepts a grid specification — per-variable bounds and step for temperature, initial sugar and inoculum, plus the fixed horizon — and returns four blocks: the response surface (every grid point with titer, yield and productivity), the ranked ordering, the time-course at the top-ranked point, and a run-level notes block. No second endpoint; the validation check is a test, not a route.

- **The model is Ghose-Tyagi**: Monod growth limited by lumped total sugar, linear ethanol inhibition to a critical ethanol concentration, ethanol formed by Luedeking-Piret. Chosen over Aiba exponential inhibition and over Thatipamala's combined substrate-and-product inhibition because it is the form the nearest-substrate published work (date syrup) reported fitting and it carries the fewest parameters that must be separately sourced and defended.

- **Temperature dependence is a cardinal-temperature relation on the maximum specific growth rate only**, with cited cardinal values. Inhibition parameters are held temperature-independent. We searched for a multi-temperature kinetic dataset on date substrate and found none; we explicitly declined to adopt the closest alternatives wholesale (Phisalaphong et al. 2006 on cane molasses, and sugarcane very-high-gravity work), because either would mean replacing the model form and inheriting around a dozen parameters, including polynomial inhibition fits, from one paper on one flocculating industrial strain. The resulting limitation is real and is stated in output: the molasses work found ethanol and sugar inhibition both strengthen with temperature, so this model understates inhibition at the warm end of its range.

- **Sugars are lumped into one pooled substrate.** Hydrolysed sucrose, like the sugars of date waste (the [target application](../CONTEXT.md)), is roughly half glucose and half fructose and *S. cerevisiae* is glucophilic, so residual fructose is a documented cause of stuck high-sugar fermentations. Under the lumped treatment a modelled stall can only mean ethanol inhibition. This is emitted as a stated absence of representation, never as a claim the mechanism does not occur.

- **Kinetic parameters are inspectable data held in code with per-parameter citation strings**, mirroring how Layer 3's GO term list is held as data with its caveats rather than scattered as literals. They are a few dozen cited numbers, not a reference dataset, so they do not belong under the gitignored `Data/` and are not configurable by environment variable. Every parameter used in a run is echoed in the run's notes with its source.

- **No parameter is fitted to this project's own data.** The project's yield measurements span independent studies differing in substrate, strain and temperature simultaneously, so an inhibition constant fitted across them would describe no real fermentation. This is a standing rule, not a first-version shortcut.

- **The search is a dense grid sweep** over the three bounded variables. The space is small and one solve is cheap, so the evaluation cost that would justify a gradient-free or Bayesian search does not exist. A grid is deterministic, reproducible, introduces no hyperparameters of its own to defend, and yields the response surface rather than a lone argmax. A Bayesian alternative was rejected additionally because its uncertainty estimate would describe a surrogate's ignorance rather than the biology's — a number reading as confidence while measuring nothing of the kind.

- **Fermentation duration is a fixed horizon supplied per request, not a fourth decision variable.** Titer is monotonic in time until a stall, so searching over duration would drive the answer to the upper bound every run and reveal only where that bound was set. The time-course is returned instead so the titer-versus-productivity stopping decision stays with the user.

- **Titer is the objective; yield and productivity are reported alongside at every grid point and never scalarized into it.** The trade-off between the three is the thing a reader needs to see.

- **Hard bounds, enforced as request validation.** Each variable is confined to the range over which its parameters were measured. A request reaching outside is rejected with a message naming the variable and its permitted range — a 400, because unlike Engine 2's `ReferenceDataError` (a server-side configuration fault, which stays a 500) an out-of-range condition genuinely is the caller's request to fix. An out-of-bounds optimum is never reported with a warning attached; it is not reported.

- **Results are stated as relative rankings.** The response carries the ordering and the per-point numbers, but the notes state that absolute values inherit an unquantifiable strain-level error and that the ordering is the defensible claim. Every candidate parameter source is from a different strain than this project's.

- **A stall is distinguishable in the output** from a merely low-titer run — residual sugar at the horizon is visible in the time-course and summarised per grid point, so a failed high-sugar condition is not silently reported as just a weaker one.

- **The optimizer searches conditions only.** yeast-GEM predictions never enter the objective (ADR-0004). Nothing in this spec touches the genotype side.

- **No new runtime dependency is expected beyond an ODE integrator**; if one is added, the pinned `requirements.txt` is updated in the same change per the repo's constraints.

- **No AI model is used anywhere in Engine 1.** Every number is either computed from cited parameters or supplied in the request. This needs no README AI disclosure for the same reason the layers did not.

## Testing Decisions

- **A good test here asserts only on what goes into the endpoint and what comes back.** No test names the ODE, the integrator, the sweep, the parameter table, or any internal function. This is the discipline the input-stage and layers suites already established, and the reason Engine 2's internals have stayed free to restructure.

- **One seam: Engine 1's HTTP API**, driven with FastAPI's `TestClient`, exactly as the existing suites drive Engine 2. Engine 1 gets its own client fixture rather than reusing the Engine 2 one, since the existing autouse reference-data fixture is irrelevant here and would misleadingly suggest Engine 1 reads those files.

- **The validation test is the centrepiece**: sweeping a grid that spans the published date-palm-waste optimum (roughly 30 C, high sugar load, large inoculum) must rank conditions near that optimum at the top. It is the one test that fails if the parameter set is wrong, and it is the Engine 1 counterpart of checking a contrast's direction against a gene known to be deleted (ENGINEERING_v2.md, cycle 11). 30 C sits inside the cited Topt range, but that range was measured on growth rate, so this does not make the model valid there. **Outcome: the check fails** and is kept as `xfail(strict=True)` (ENGINEERING_v2.md cycles 19-20).

- **Parameters are the real ones, not fixtures.** Unlike Engine 2's reference data, the kinetic parameters are small, cited, and live in the repo, so tests exercise the same numbers a real run uses. A test that passed against invented parameters would validate nothing.

- Coverage should include, at minimum: a grid sweep returning one surface point per grid combination; titer, yield and productivity all present at every point; the ranking ordered by titer; the time-course returned for the top-ranked point and carrying sugar, biomass and ethanol; a high-sugar condition stalling with residual sugar visible and distinguishable from a low-titer completed run; an out-of-range temperature rejected with a message naming the variable and its permitted range; the same for sugar and inoculum; the enforced bounds present in a successful run's notes; every kinetic parameter echoed with its citation; the strain-mismatch, temperature-independent-inhibition and lumped-sugar limitations all present in the notes; identical requests returning identical results; a coarse and a fine grid over the same bounds agreeing on which region ranks highest; a malformed or missing grid specification rejected with a message naming the problem; and the published date-waste optimum recovered.

- **Prior art is `tests/test_layers_stub.py`** — one HTTP seam, assertions phrased in the user's vocabulary rather than the code's, and run-level notes asserted as first-class output rather than treated as cosmetic.

## Out of Scope

- **yeast-GEM and the entire genotype side of Engine 1.** Single-gene knockout growth prediction, ethanol flux under knockout, and batch simulation across an Engine 2 candidate list are all separate work. Nothing in this spec calls a metabolic model.
- **Any joint search over conditions and gene edits.** Forbidden by ADR-0004, not merely deferred.
- **pH, aeration and nutrient supplementation as decision variables.** Three knobs were chosen as the ones a batch sugar fermentation can realistically set and for which parameters can be sourced; adding a fourth means sourcing its parameter dependence first.
- **Fermentation duration as a decision variable.** Fixed horizon by decision, not by omission.
- **Fitting any parameter to project data**, including recalibrating a cited parameter against `ethanol yeild (3).xlsx`.
- **Fed-batch, continuous, or immobilised-cell fermentation.** Batch only.
- **Modelling glucose and fructose separately**, and therefore the fructose-residual stalling mechanism.
- ~~**A browser interface for Engine 1.** The HTTP seam exists for testability and future use; no checklist, form or result page is built here.~~ **Superseded by `spec-shared-frontend-layer-one.md`**, which builds Engine 1 a grid-specification form and renders its ranking, run notes and refusals in the browser. Correct when written — Engine 1 had no computation behind the seam at the time.
- ~~**Wiring Engine 1's output next to Engine 2's anywhere in the UI.**~~ **Superseded by `spec-shared-frontend-layer-one.md`** and ADR-0005: both engines are now served from one shell, as separately-mounted applications with two separate result pages. No view shows both engines' results together and every result carries its evidence label, so ADR-0004's prohibition on fusing them into one number is untouched.
- **Persistence of any kind**, including saving a sweep for later comparison.
- **Uncertainty quantification or sensitivity analysis** over the kinetic parameters.
- **Absolute titer prediction as a headline claim.**
- **Engine 2 changes of any kind**, and the Engine 2 work still outstanding (cross-experiment convergence, gene lookup mode, the direction sanity check, wiring the annotated table into the browser golden paths).

## Further Notes

- Required reading: `docs/ARCHITECTURE.md`, the new "Engine 1" section, which specifies the model form, the optimizer's three variables and bounds, the validation target and the shape decision; `docs/CONTEXT.md` for vocabulary (**mechanistic yield model**, **conditions optimizer**, **cited measurement range**, **relative ranking**, **lumped total sugar**, **date-waste validation target**); ADR-0004 for why the search is conditions-only.
- **The parameter values are not yet in hand.** The model form and the temperature approach are settled, but the numbers must be read out of the source papers' tables — the full texts were paywalled during design, so structure and activation energies are known from abstracts and the parameter tables are not. Sourcing them, with a citation per parameter, is the first task of implementation and is where the science review belongs. Verify against the papers' tables, not their abstracts — the same standard the verified catalogue holds itself to.
- The strongest temptation in this feature is to report a confident absolute predicted ethanol titer. It would look far more impressive than a ranking and would be the least defensible number in the project, because every parameter behind it comes from a different strain. Rankings, with the limitation stated.
- The second temptation is to improve the fit by tuning a parameter until the validation target is recovered. That would convert the one real test into a tautology. If the predicted optimum does not land near the published one, that is a finding about the parameter set, to be recorded in `ENGINEERING_v2.md` as a Design-Build-Test-Learn cycle, not a number to adjust.
- ~~`docs/DATA.md` is currently a stale copy of an old root `CLAUDE.md`.~~ Fixed; DATA.md has since been rewritten.

## Future work

Recorded 2026-10-08 (issue #43); none of this is scheduled.

- **Rebuild Engine 1 on a source that passes the reproduction gate**: one *S. cerevisiae* strain, all parameters from one batch study read in full, with temperature-dependent production or death, and the paper's own experiments reproduced from its printed values before any model code. Candidates: Coleman, Fish & Block 2007 (pending the authors' reply on Table A2 and initial biomass) and Rivera et al. 2017 (pending full-text access). See ENGINEERING_v2.md cycle 20.
- **Calibration on wet-lab time-course data**: fit the same equations to a strain's own sugar, ethanol and biomass time-courses, labelled as calibrated rather than literature parameters.
- **Feedstock presets for date varieties**, once a composition table passes (units, fresh/dry basis, moisture in the same table, sugars consistent with total carbohydrate).
- **Multi-strain comparison**, predicted only, never shown with or merged into Strain comparison's measured data.
