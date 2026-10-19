# The µmax spline is built from published documents only, and it does not yet reproduce Trivellin et al.

Status: accepted, 2026-10-19. The method's agreement with the published values is **not** established: see "Result".

Lab data will report a growth ratio "computed the way Trivellin et al. computed theirs". Their script (`scripts/strain_phenotype_calc.Rmd`, MIT) calls the R package growthrates, whose `all_splines` function fits a smoothing spline to the log-transformed signal and takes the steepest slope. growthrates is GPL-licensed and R is not a runtime dependency of this project, so the method has to be written in Python. We decided to write it from published documentation alone and to keep GPL source out of the repository, both as translated code and as a model for it.

## Documents the implementation was built from

These, and no others:

1. The R `smooth.spline` help page (R 4.5.3, package stats): the penalised criterion, the relation λ = r · 256^(3·spar − 1) with r = tr(X′WX)/tr(Σ), the definition of Σ, the weights scaled to trace n, x rescaled to [0, 1], and the statement that fewer knots than points give a regression spline.
2. The growthrates 0.8.5 help pages for `fit_spline`, `all_splines`, the package overview and the result classes: the fit is always on log-transformed data, µmax is the maximum of the spline's first derivative, and the search runs over `optgrid` steps (50 by default in `all_splines`).
3. The analysis script of Trivellin, Rugbjerg and Olsson (2023, doi:10.26508/lsa.202302215), MIT: spar 0.7, the raw signal passed in, no blank subtraction, µmax set to zero where r² is below 0.985. The article's Methods say only that the green values "were used to calculate" µmax.
4. The spline literature that the help page cites (Chambers and Hastie 1992; Green and Silverman 1994; Hastie and Tibshirani 1990) is named there. We did not need to consult it, because the help page states the relations used.

**No GPL source was read, translated or copied.** Neither the R source of `smooth.spline` and its Fortran, nor the growthrates source, was opened. One input is data produced by calling R: the number of knots the documented function `.nknots.smspl(n)` returns for 50 to 400 time points, kept in `labdata/data/smooth_spline_knot_counts.csv`. The help page says the count is smaller than the number of points above 49 and gives no formula, so the counts are recorded as values and the method refuses curves of more than 400 points. A reader who thinks a table of a GPL function's outputs is too close to the function should say so; the alternative is to fit with every point as a knot, which the sensitivity run below shows is further from the published values.

Three choices the documents leave open were fixed in the engineering log before any fit was run (knot positions, the exact maximum of the derivative, r² on the log signal). Their alternatives were run afterwards as sensitivities only.

## Result

Pre-registered criteria: the six 20 g/L glucose wells of CEN.PK113-7D and Ethanol Red (first cultivation) each within 0.5% of the published µmax, and every no-growth call matching on all 174 wells of the two plates.

- **No-growth calls: pass.** All 174 agree with the published calls, 14 no-growth and 160 growth.
- **µmax within 0.5%: fail on all six wells.** Ours is higher than the published value by 6.6% for CEN.PK113-7D and by 1.5% for Ethanol Red. Across all 160 growing wells the median difference is +1.7% and 157 are outside 0.5%. Reading `optgrid` literally (a 50-point search) or measuring r² on the raw signal changes this very little; using every point as a knot makes it much worse (median +15%).
- **Second reference.** growthrates 0.8.5 under R 4.5.3, run offline with the authors' call on the same curves, reproduces the published value of every one of the 160 growing wells exactly and makes the same 14 no-growth calls. The raw curves and the published numbers are therefore consistent, and the difference lies in our spline.

The six wells are recorded as a strict expected failure (`tests/labdata/test_trivellin_umax.py`), and the method was not adjusted. Our spline's r² is higher than growthrates' on these wells (0.9990 against 0.9979 for CEN.PK113-7D), which is what a spline that smooths a little less would give. That is an observation, not a diagnosis. The cause is not known.

## Consequences

- Until the difference is understood, Lab data must not describe its µmax as computed the way Trivellin et al. computed theirs. The no-growth rule is the only part shown to agree.
- Next steps, if the team wants them, each stated before it is tried: find which documented relation we read differently from growthrates; or decide that the team may read the growthrates source for diagnosis only, which would end the clean-room claim above and must be a human decision.
- R is used only offline, in a throwaway environment outside the repository, and nothing R-based is committed.
- The 130 KB of raw curves are a further small exception to the no-data-in-git rule, on the same grounds as ADR-0007 and ADR-0009: published, MIT-licensed (the licence is beside them), pinned to a commit and rebuilt by one script (`tests/labdata/build_fixtures.py`) from inputs checked by SHA-256.
