# Engine 1 is replaced by a batch kinetics model ported from the team's browser prototype

Status: accepted, 2026-10-19.

Engine 1 as built from Ghose and Tyagi (1979) failed its only external check and does not account for all the sugar it consumes, so the team decided to retire it and rebuild Engine 1 on the batch kinetics model from synova-v7, the team's browser prototype (Apache-2.0). The old engine is kept under `legacy/` with its history and tests but is no longer mounted in the shell and no page reaches it.

## Why the old engine could not be repaired in place

Cycle 19 of the engineering log found that the old engine ranked the coldest temperature it could search first, while the only published date-waste study (Ahmad et al. 2021) found the most ethanol at 30 °C. Cycle 20 traced this to the structure of the model. Temperature scales growth only, ethanol production has no temperature term, and every gram of yeast costs 1/Yxs of sugar, so a titre ranking favours the coldest temperature that still finishes. Cycle 20 then tried the obvious repair, a rebuild on a source with temperature-dependent production and death terms, and stopped at its reproduction gate, because the best candidate (Coleman, Fish and Block 2007) printed values that did not reproduce its own results.

Cycle 22 adds a second defect found by measuring the old engine with its own solver. With 120 g/L of sugar, 0.5 g/L of yeast and 72 hours, the old engine accounts for between 45% and 60% of the consumed sugar's mass as yeast, ethanol and carbon dioxide at 20 to 35 °C. Its ethanol yield is 0.20 to 0.29 g/g, against the 0.47 g/g it cites and the 0.511 g/g chemical maximum. The old engine has no state for where the rest of the sugar went and no check that would notice.

A draft pre-registration for temperature-dependent terms (the first cycle 21) found no source that passed its gate and was superseded before any run.

## What the review of the prototype contributed

An independent review of the prototype and of this repository on 2026-10-18 compared the two codebases. Its findings were treated as inputs, and each one used here was checked again by the team against the primary source before it was relied on.

The prototype has what the old engine lacks. It refuses a parameter set that would assign more product than the sugar can supply, and it refuses an ethanol yield above the Gay-Lussac maximum, in both cases with a stated reason and without clipping. It reports its optimizer's answer as unavailable when the objective is flat. It draws seeded uncertainty bands and compares scenarios on the same draws. It also labels its unsourced values honestly.

The review also found problems the rebuild must not inherit. These are the aerated fed-batch behind several parameters, which the prototype records by strain but not by aeration or culture mode. They are four values labelled as assumptions, a description of cardinal temperatures as chemostat values when their source fitted them from microtiter-plate data, and the absence of any comparison with an independent fermentation. The rebuild addresses each of them in its own cycle, and the prototype's agreement with its own earlier Python model is recorded as port fidelity and never as validation.

## Considered options

- **Keep the old engine and add a temperature term to production.** No source passed the reproduction gate, so any value would be unsourced, and the carbon accounting defect would remain.
- **Rebuild on Coleman, Fish and Block 2007.** The gate failed in cycle 20.
- **Port the prototype's batch kinetics model.** Chosen, because its structure is sound, its guards address the defect found here, and its weaknesses are known and recorded.

## Consequences

- Final ethanol yield becomes a cited input and not a prediction. For any batch that finishes, titre follows from the sugar supplied, and temperature changes only how fast the batch finishes. The pages say this wherever a time course is shown.
- The temperature half of the date-waste consistency check mostly restates the optimum-temperature input. Only the inoculum half and the flat-objective outcome carry information, and the record says so before the check runs.
- The new engine is described as unvalidated until it is compared with an independent published batch fermentation, and as having failed validation if that comparison runs and fails.
- Economics is not ported, because the prototype's cost model rests largely on placeholder inputs.
- The genome-scale (yeast-GEM) genotype side once planned for Engine 1 is outside the rebuild. A gene-to-yield prediction would merge a modelled flux with measured evidence into one claim, which the project's rules forbid.
- Values the prototype labels as assumptions are either sourced or shown as visible modelling choices, and each is listed as a rule failure in `docs/IGEM_REQUIREMENTS.md`.
- The port credits iGEM Team Al-Nahrain-IRAQ 2026 and keeps the licence notices the prototype's code carries.
