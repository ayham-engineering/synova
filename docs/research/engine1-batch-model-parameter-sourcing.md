# Engine 1 parameter sourcing for the batch kinetics model (ticket 05)

This document records, for every number the batch kinetics model uses, where it came from, where in the source it was read, the conditions it was measured under, and how far the source was read. It replaces, for the new model, the sourcing record of the retired Ghose-Tyagi engine in [engine1-kinetic-parameters-sourcing.md](engine1-kinetic-parameters-sourcing.md), whose account of what could and could not be verified still stands for that engine.

The same fields are held in `engine1/data/kinetics.json` and `engine1/data/environment.json`, and the Engine 1 page shows them beside each value. The sources were read on 2026-10-19 with AI assistance, each one where it could be reached. **Not yet verified by the team:** no team member has yet re-checked the values against the papers. A value whose source could not be reached is marked so, and no field was filled from memory. An earlier review of the team's browser prototype recorded several of these values and notes; each was re-read against the source, and three of its statements turned out to be wrong (see "Corrections found").

**Verification levels.** *Full text*: the paper's text was read, including the passage that gives the value. *Abstract only*: only the PubMed abstract was read. *Source not reached*: the cited paper could not be read at all. *No source*: the value is an assumption and no paper is cited for it. None of these levels says the value was checked by the team: that has not happened.

**What "the model's use" means.** The model simulates one closed batch with no air, at a temperature the user chooses, with sugar at the start and nothing added later, and it applies its sugar parameters to the sugar amount entered. A value measured under other conditions carries a warning on the page.

## The values

| Parameter | Value | Source and where | Strain | Air | Culture mode | Medium | pH | Temp. | Level |
|---|---|---|---|---|---|---|---|---|---|
| µmax | 0.35 ± 0.02 1/h | Pagliardini et al. 2010 (doi:10.1186/1475-2859-9-36), Table 3 row µmax, column WT | CEN.PK113-7D | Aerated, dissolved oxygen above 20% | Fed-batch ("Very High Ethanol Performance"), 100 g/L glucose at start, topped up from a 700 g/L solution | Synthetic mineral medium, glucose | 4 (14% ammonia) | 30 °C | Full text |
| Pmax,x | 87 ± 3 g/L | same, Table 3 row Pcritical/µ, column WT | same | same | same | same | same | same | Full text |
| Yxs | 0.093 ± 0.006 g/g | same, Table 3 row Y DCW/glucose, column WT | same | same | same | same | same | same | Full text |
| Yps | 0.43 ± 0.005 g/g | same, Table 3 row Y ethanol/glucose (overall), column WT | same | same | same | same | same | same | Full text |
| Ygs | 0.013 g/g, no spread | same, Table 3 row Y glycerol/glucose (printed as 13 mg/g) and Results, "Impact of reduced GPDH activity on yields" | same | same | same | same | same | same | Full text |
| Ks | 11.4 g/L (reported range 11.4 to 11.7) | Zentou et al. 2021 (doi:10.1021/acsomega.0c04025), Results, "Effect of Byproducts on Alcoholic Fermentation", Figure 5 | Saf-Levure dry yeast, strain not named | 1 vvm air for 2 h, then none | Batch, 2 L tank, 1 L | Rich medium: 25 g/L glucose, peptone, yeast extract, plus added glycerol, acetic and succinic acid (0 to 60 g/L) | 4.5 | 30 °C | Full text |
| ms | 0.0901 g/g/h (0.50 mmol/g/h × 180.156/1000) | Boender et al. 2009 (doi:10.1128/aem.00429-09), Abstract (the same value is in the Results, "Maintenance energy requirement in anaerobic chemostat cultures", as summarised) | CEN.PK113-7D | Anaerobic (nitrogen) | Glucose-limited chemostats, D = 0.025 to 0.20 1/h, and retentostats | Synthetic, glucose-limited, with ergosterol and Tween-80 | 5.0 | 30 °C | Abstract only: the value, anaerobic chemostats and dilution rates are from the abstract read directly; the strain, medium, pH and temperature come from a page summarised by a fetch tool and are marked as not read directly |
| Pmax,p | 115 g/L | Luong 1985 (doi:10.1002/bit.260270311), Abstract | ATCC 4126 | Anaerobic | Batch | not stated in the abstract | not stated | not stated | Abstract only |
| Ki,S | 150 g/L (an onset level, not a fitted constant) | Thatipamala et al. 1992 (doi:10.1002/bit.260400213), Abstract | not stated in the abstract | not stated | Batch | not stated | not stated | not stated | Abstract only |
| nx, np | 1 (a modelling choice) | Ghose and Tyagi 1979 cited only for the linear form | not applicable | | | | | | Source not reached |
| kd | 0 (an assumption) | none | not applicable | | | | | | No source |
| Tmin, Topt, Tmax | 3.08 ± 0.92, 30.03 ± 0.85, 41.21 ± 0.81 °C (standard deviations from three independent fits) | Lip et al. 2020 (doi:10.1016/j.btre.2020.e00462), Table 1, row CEN.PK113-7D, columns Tmin, Topt, Tmax | CEN.PK113-7D (the fit covered 13 strains; this is its own row) | Aerobic | 24-well microtiter plates, early growth on glucose, Gompertz then CTMI fits | Synthetic, 7.5 g/L glucose | not stated | 12 to 40 °C | Full text |

## Corrections found by re-reading the sources

1. **Ygs is the whole-run yield, not the growth-phase value.** The earlier note called 0.013 g/g a "VHEP growth-phase value". Pagliardini et al. give 0.013 g/g as the glycerol yield on consumed glucose over the run; their growth-phase figure is 0.14 g per g of yeast. The table prints "13 ± 0.01" under mg/g, a spread that cannot share that unit, so no spread is recorded for Ygs.
2. **The cardinal temperatures were not measured in chemostats, and Table 1 does give CEN.PK113-7D's own triple.** The earlier limitation said "measured on growth in chemostats". Lip et al. took the range from aerobic microtiter-plate cultures on 7.5 g/L glucose (their section 3.1); chemostats and sequential batches were used for other measurements in the same paper. The page and the environment record now say so.
3. **Yps is the overall yield, and the paper separates two phases.** The model uses the overall 0.43 g/g. The growth phase gave 0.41 and the production phase 0.47 g/g.
4. **Not carried over.** The earlier notes also held cross-checks against Yeast-GEM predictions and a "plausible envelope" for the glycerol yield. Neither could be re-checked in this ticket, so they are not recorded as facts. Another paper read in full, Zentou et al. 2021, reports 0.023 g of glycerol per g of glucose in a batch, which is recorded beside Ygs.
5. **Two sentences removed.** A draft said µmax is "the fastest growth in the run, reached while sugar was plentiful and ethanol was still low", and that yeast yield is "the number most likely to change with air". Neither is in the paper, so both were removed.

## Where the conditions differ from the model's use

- The five Pagliardini values (µmax, Pmax,x, Yxs, Yps, Ygs) come from an aerated fed-batch, and the model simulates a closed batch with no air. The paper reports its yeast used about 6 mmol of oxygen per gram of yeast made while it grew (Results, "Impact of reduced GPDH activity on yields"), which shows the yeast respired as well as fermented. Nothing in this project says how large the effect on growth and yields is.
- Ks was measured for a dry yeast of unnamed strain in a rich medium with added by-products, with two hours of air first.
- ms was measured with sugar as the limiting nutrient and almost no growth, at 30 °C with no air, and the model uses it at every temperature and at high sugar.
- Pmax,p is from a different strain (ATCC 4126) from the one behind most other values, and its medium, pH and temperature are not in the abstract.
- The cardinal temperatures are CEN.PK113-7D's own fit, which is the strain behind most other values, but the fit is to growth in small aerobic plates with 7.5 g/L glucose, not to a high-sugar batch with ethanol building up and no air. Ethanol is known to lower the preferred temperature (van Uden and da Cruz Duarte 1981, abstract), and the model does not include that. In the same paper's anaerobic sequential batch cultures of this strain (Table 2) growth was 0.051, 0.361 and 0.121 per hour at 12, 30 and 39 °C; the plate-fitted curve with the same row's µopt of 0.368 per hour gives 0.083, 0.368 and 0.150 (computed by us), so it runs above the measured anaerobic rate away from 30 °C.

## What could not be reached

- Ghose and Tyagi (1979), *Biotechnol Bioeng* 21:1401-1420: not in PubMed; the Wiley page refused access (HTTP 403) on 2026-10-19. An earlier review recorded a full-text read, which was not re-checked.
- Rosso, Lobry and Flandrois (1993), *J Theor Biol* 162:447-463: paywalled, not opened. The Lip et al. paper names the cardinal temperature model with inflection point as its secondary model.
- The full texts of Luong (1985) and Thatipamala et al. (1992): behind paywalls, so only abstracts were read. Their strain, medium, pH and temperature are given on the page as "not stated in the abstract".
- Page numbers: the full texts read on PubMed Central carry no page numbers, so locations are given as table, row, section and figure.

## Cardinal temperatures: the switch from midpoints to the CEN.PK113-7D fit (ticket 06, 2026-10-19)

Table 1 of Lip et al. (2020), "Estimated parameters with standard deviation from the CTMI fit for all the 13 strains", was read directly from the article's XML on Europe PMC (PMC7251540). Its row for CEN.PK113-7D is µopt 0.368 ± 0.018 per hour, Tmax 41.21 ± 0.81 °C, Tmin 3.08 ± 0.92 °C and Topt 30.03 ± 0.85 °C; the caption says the standard deviations "were obtained from three independent non-linear fits". The first version of this rebuild used the midpoints of the 13-strain ranges (4.5, 32 and 40 °C) because an earlier review had recorded that no single fitted triple was available. The table has one for every strain. Engine 1 now uses the CEN.PK113-7D row, because the growth and yield values are for the same strain, and keeps the standard deviations (0.92, 0.85, 0.81 °C) for the Monte Carlo draws of the uncertainty-bands step. The fit's µopt is not used: the model's maximum growth rate comes from Pagliardini et al. (2010) and the temperature relation only scales it.

What the switch changes, as ratios of growth rate to the rate at 30 °C: 12 °C from 0.131 to 0.225, 25 °C from 0.784 to 0.891, 35 °C from 0.937 to 0.843, 40 °C from no growth to 0.239. The switch was decided on strain consistency before the date-waste consistency check was pre-registered or run.
