# The µmax spline is built from published documents and R's documented return values, and reproduces Trivellin et al. on the reference wells

Status: accepted, 2026-10-19. Attempt 1 failed the pre-registered check and is kept on record; attempt 2, a bounded diagnosis the team approved, passes it. See "Result".

Lab data will report a growth ratio "computed the way Trivellin et al. computed theirs". Their script (`scripts/strain_phenotype_calc.Rmd`, MIT) calls the R package growthrates, whose `all_splines` function fits a smoothing spline to the log-transformed signal and takes the steepest slope. growthrates is GPL-licensed and R is not a runtime dependency of this project, so the method has to be written in Python. We decided to write it from published documentation alone and to keep GPL source out of the repository, both as translated code and as a model for it.

## Documents the implementation was built from

These, and no others:

1. The R `smooth.spline` help page (R 4.5.3, package stats): the penalised criterion, the relation λ = r · 256^(3·spar − 1) with r = tr(X′WX)/tr(Σ), the definition of Σ, the weights scaled to trace n, x rescaled to [0, 1], and the statement that fewer knots than points give a regression spline.
2. The growthrates 0.8.5 help pages for `fit_spline`, `all_splines`, the package overview and the result classes (whose `fit` slot is documented as the results of the fit): the fit is always on log-transformed data, µmax is the maximum of the spline's first derivative, and the search runs over `optgrid` steps (50 by default in `all_splines`).
3. The analysis script of Trivellin, Rugbjerg and Olsson (2023, doi:10.26508/lsa.202302215), MIT: spar 0.7, the raw signal passed in, no blank subtraction, µmax set to zero where r² is below 0.985. The article's Methods say only that the green values "were used to calculate" µmax.
4. The spline literature that the help page cites (Chambers and Hastie 1992; Green and Silverman 1994; Hastie and Tibshirani 1990) is named there. We did not need to consult it, because the help page states the relations used.

**No GPL source was read, translated or copied.** Neither the R source of `smooth.spline` and its Fortran, nor the growthrates source, was opened. Three inputs come from R's documented outputs and not from its help pages: the knot-count table below, the knot-position rule and the trace range of r (the last two are described in "Result"). The first is data produced by calling R: the number of knots the documented function `.nknots.smspl(n)` returns for 50 to 400 time points, kept in `labdata/data/smooth_spline_knot_counts.csv`. The help page says the count is smaller than the number of points above 49 and gives no formula, so the counts are recorded as values and the method refuses curves of more than 400 points. The team accepted this black-box use when it reviewed ticket 04 on 2026-10-19.

Choices the documents leave open were fixed in the engineering log before any fit was run (knot positions, the exact maximum of the derivative, r² on the log signal); attempt 1's knot rounding was one of them and was wrong.

## Result

Pre-registered criteria, identical for both attempts: the six 20 g/L glucose wells of CEN.PK113-7D and Ethanol Red (first cultivation) each within 0.5% of the published µmax, and every no-growth call matching on all 174 wells of the two plates.

**Attempt 1 (documents only): fail on µmax, pass on no-growth.** Ours was 6.6% (CEN.PK113-7D) and 1.5% (Ethanol Red) above the published values on the six wells. The R package growthrates 0.8.5 (R 4.5.3), run offline on the same curves with the authors' call, reproduced every published growing-well value exactly, so the gap was in our spline. It stays on record as a strict expected failure.

**Attempt 2 (one bounded diagnosis, pre-registered before any change): pass.** The team ruled out reading the GPL source. Instead the throwaway R environment reported documented return values of `smooth.spline(time, log(signal), spar = 0.7)` on the six wells: `lambda`, `df`, `ratio`, the knots in `fit$knot` and the fitted values. They were compared with ours step by step. Two fitting differences were found and fixed, with the published µmax not consulted:

1. *Knot positions.* R's knots lie at the truncated values of evenly spaced indices; ours were rounded. R's rule is reproduced for every n from 50 to 400.
2. *The ratio r.* With R's own λ substituted, our fit matched R's to 2e-6 on the log scale, so the basis, penalty and solution were right and only r differed. R's returned `ratio` equals the help page's quotient of traces only when both traces run over the basis functions from the third to the third from last. This rule is inferred from the returned values at n = 60 to 300 and is not stated on the help page. It is an empirical match to R's returned ratio values and is not documented. It leaves a constant 0.25% gap in r (about 0.03% in µmax) that is not explained and is recorded here as a known gap, not chased.

The suspected numeric fragility of the `right − 1e-15` curvature evaluation was checked first: the exact maximum agreed with a 2,000,001-point brute-force search to 1e-11, so it was not a bug. It now uses the next representable number below the interval end, which reads better and changes nothing.

With those two changes the unchanged check gives:

- All six wells within +0.025% of the published µmax (limit 0.5%).
- All 174 no-growth calls match (14 no growth, 160 growth).
- Over all 160 growing wells the largest difference is 0.061%, and r² differs from growthrates' by at most 1e-4.
- Reading `optgrid` literally (a 50-point search) differs by up to 0.9% and leaves four wells outside 0.5%, so the exact maximum is the reading that agrees; that suggests R's own search is finer than a 50-point grid, which we did not test further.

## Consequences

- Lab data may say its µmax agrees with Trivellin et al.'s published values on the three strains tested (CEN.PK113-7D and Ethanol Red, first cultivation, 87 and 96 time points, and the held-out strain LBCM1001, first cultivation, 95 time points, where the check pre-registered in commit 030d10c passed: the three 20 g/L glucose wells within +0.03% of the published values (limit 0.5%) and all 87 no-growth calls matching; the largest difference over the 67 growing wells was 0.04%, which a regression test now holds below 0.05%, a guard written after the result and not part of the pre-registered criterion; ticket 14). It may not yet say more: other strains, other instruments, curves of other lengths (the knot and trace rules were checked on evenly spaced points for 60 to 300 only, and curves above 400 points are refused) and the second cultivation are untested.
- The method contains three R-derived items (the knot counts, the knot-position rule and the trace range of r). Both come from R's documented return values and not from its source, and both are disclosed here. The trace-range rule contradicts a literal reading of the help page and leaves 0.25% unexplained, so a future R release could change it.
- The smoothing parameter is accepted only inside -1 to 2, the range the `smooth.spline` help page gives as reliable (the app always uses 0.7); outside it the method refuses with a plain message.
- R is used only offline, in a throwaway environment outside the repository, and nothing R-based is committed.
- The 130 KB of raw curves are a further small exception to the no-data-in-git rule, on the same grounds as ADR-0007 and ADR-0009 (accepted by the team on 2026-10-19): published, MIT-licensed (the licence is beside them), pinned to a commit and rebuilt by one script (`tests/labdata/build_fixtures.py`) from inputs checked by SHA-256.
