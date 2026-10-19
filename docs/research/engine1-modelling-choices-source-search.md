# Engine 1 modelling choices: the source search for Ki,S, nx, np and kd (ticket 07)

Four numbers in the batch kinetics model have no source that gives them for the yeast behind the model's other values: the sugar level that slows growth (Ki,S), the two exponents that set how sharply ethanol slows growth (nx) and the sugar spent on upkeep (np), and the yeast death rate (kd). This document records a bounded search for a primary source for each, including every search that found nothing, so the page can say what was looked for. It does not replace the sourcing record in [engine1-batch-model-parameter-sourcing.md](engine1-batch-model-parameter-sourcing.md), which holds the other eleven values.

**Method and limits.** The searches were run on 2026-10-19 with AI assistance, through three tools: PubMed (title and abstract search), Consensus (a search over published abstracts) and a direct page fetch. Only abstracts could be read; every full text that was tried was behind a paywall or refused access. The stopping rule was fixed as: search each value in PubMed and in Consensus, follow up only papers that bear directly on it, and stop when new searches return only papers already seen or papers about other organisms or other quantities. Each search is listed below with what it returned. **Not yet verified by the team:** no team member has re-read these papers.

**What counts as a source.** A paper counts for a value only if its text gives that quantity (the constant in the model's equation, not a related quantity) for *Saccharomyces cerevisiae* under a stated condition. A paper that shows the effect exists, or that gives a different quantity, is recorded as bearing on the value and does not count.

## Result

| Value | Found a source that gives it? | What bears on it | Status on the page |
|---|---|---|---|
| Ki,S (sugar level that slows growth), 150 g/L | No | Thatipamala et al. 1992 abstract gives a sugar level above which sugar began to slow the yeast, which is where slowing starts and is not the constant. Papagianni et al. 2007 abstract says the constant changes with the sugar level in an aerobic fed-batch, with no value in the abstract. | Modelling choice, abstract only, with its citation |
| nx (shape of ethanol's effect on growth), 1 | No | Ghose and Tyagi 1979 abstract: a straight line for growth, for strain NRRL-Y-132 in batch and chemostat cultures with ethanol added to the feed. Luong 1985 abstract writes the relation with an exponent for strain ATCC 4126 and gives no value. | Modelling choice, abstract only, with its citation |
| np (shape of ethanol's effect on upkeep), 1 | No | The Ghose and Tyagi straight line is for ethanol production, a different quantity from the upkeep term np multiplies. | Modelling choice, abstract only, with its citation |
| kd (yeast death rate), 0 1/h | No | Five abstracts mention yeast death in fermentations; none gives a rate for this yeast in a closed batch. | Modelling choice, no source |

All four therefore stay modelling choices and are listed as rule failures in [IGEM_REQUIREMENTS.md](../IGEM_REQUIREMENTS.md). For nx the abstract of Ghose and Tyagi is some evidence that a straight line fits one other strain, and the team has still not treated it as a source, for three reasons: the strain differs, the conditions are not stated in the abstract, and Luong's abstract shows that an exponent other than 1 is used for another strain. This is a judgement the team can overturn; if it does, nx would move to "from a paper" with an abstract-only reading level and a mismatch note.

## Searches

### Ki,S

| # | Tool | Query | Returned | Outcome |
|---|---|---|---|---|
| 1 | PubMed | S. cerevisiae substrate inhibition constant Ki glucose ethanol fermentation kinetic model Andrews | 0 results | Nothing. PubMed requires every word to match, and the query had too many. |
| 2 | Consensus | substrate inhibition constant Ki for glucose S. cerevisiae batch ethanol fermentation estimated value g/L | 3 papers: Chang et al. 2018 (*Fermentation*), Ariyajaroenwong et al. 2016 (*J Taiwan Inst Chem Eng*), Aiba et al. (*Biotechnol Bioeng*) | Chang: substrate inhibition seen above 200 g/L in batch, no constant. Ariyajaroenwong: a model with substrate inhibition for a sweet-sorghum process with immobilised yeast, abstract gives µmax 0.313 1/h and Ks 47.51 g/L and no Ki. Aiba: ethanol inhibition, not sugar. No Ki. |
| 3 | PubMed | substrate inhibition ethanol fermentation yeast kinetic parameters Ki | 1 paper (PMID 19147170) | About hydrogen from xylose by a mixed culture at 70 °C. Not yeast. Nothing. |
| 4 | Consensus | Haldane Andrews substrate inhibition constant Ki S. cerevisiae growth on glucose high sugar ethanol batch kinetic parameters table | 3 papers: Papagianni et al. 2007 (*J Ind Microbiol Biotechnol*, PMID 17211636), Praveen et al. 2025 (a method for finding Ki), Ariyajaroenwong again | Papagianni: a Ki for yeast on glucose and maltose in aerobic fed-batch at held sugar levels, rising with the sugar level, no value in the abstract. The conditions (aerobic, held sugar) differ from a closed batch. Its full text was not fetched within the bound. |

### nx and np

| # | Tool | Query | Returned | Outcome |
|---|---|---|---|---|
| 5 | PubMed | ethanol inhibition exponent growth yeast (1-P/Pmax)^n Levenspiel Luong parameter estimation | 0 results | Nothing (too many required words). |
| 6 | Consensus | exponent of ethanol inhibition on specific growth rate and ethanol production rate estimated, S. cerevisiae | 3 papers: Luong 1985, Ghose and Tyagi 1979, Aiba et al. | Luong: the relation with exponents α (growth) and β (ethanol production), strain ATCC 4126, anaerobic batch, values not in the abstract. Ghose and Tyagi: the straight-line pattern, strain NRRL-Y-132. Aiba: an exponential form instead of a power. |
| 7 | PubMed | Luong ethanol inhibition alcohol fermentation kinetics | 4 papers: Luong 1985 (PMID 18553670), Kumar et al. 2014 (*Kluyveromyces*), Mohammadi et al. 2014 (*Clostridium*), Slininger et al. 1991 (*Pichia stipitis*) | Only Luong 1985 is relevant, and its abstract gives no exponent values. The others use Luong's form for other organisms. |
| 8 | Page fetch | Luong 1985, Wiley page (doi:10.1002/bit.260270311), asked for α and β | HTTP 403 | Full text not reached. |
| 9 | Page fetch | Ghose and Tyagi 1979, Wiley page (doi:10.1002/bit.260210808), asked for the abstract | HTTP 403 | Full text not reached. |
| 10 | PubMed | Ghose Tyagi rapid ethanol fermentation cellulose hydrolysate product substrate inhibition | 0 results | The paper is not found by PubMed under these words. Its abstract was read in search 6. |

One further call, a citation lookup for Ghose and Tyagi, failed with a parameter error in the tool and returned nothing. It is not counted as a search.

### kd

| # | Tool | Query | Returned | Outcome |
|---|---|---|---|---|
| 11 | PubMed | specific death rate yeast anaerobic batch ethanol fermentation kd kinetic model S. cerevisiae | 0 results | Nothing (too many required words). |
| 12 | Consensus | yeast specific death rate constant kd during ethanol fermentation measured value per hour | 3 papers: Duc et al. 2017 (*PLoS ONE*), Nagodawithana et al. 1976 (*Appl Environ Microbiol*), Ariyajaroenwong et al. 2016 | Duc: yeast die in wine fermentation under micronutrient shortage, no rate. Nagodawithana: death was "essentially logarithmic" in a fast fermentation of honey at 30 °C and absent at a lower cell density, no rate in the abstract. Ariyajaroenwong: a model that includes cell death, no kd in the abstract. |
| 13 | PubMed | yeast death rate ethanol fermentation kinetic model | 3 papers: Fan et al. 2014 (PMID 25490098), Zhang et al. 2009 (PMID 19575439), Cramer et al. 2002 (PMID 11745173) | Fan: death rate as a function of cell concentration and time in a continuous process with membrane removal of ethanol. Zhang: ethanol accelerates cell death in a paper-sludge process with strain RWB222, no value in the abstract. Cramer: a death-rate constant for wine, and the abstract says viability stays high until sugar use stops, so death may not matter. No value for a closed batch with this yeast. |

## Totals

Eleven searches (seven in PubMed and four in Consensus) and two attempts to fetch a full-text page. Four of the seven PubMed searches (numbers 1, 5, 10 and 11) returned zero results. Eight papers found by these searches bear on at least one value (Papagianni 2007, Luong 1985, Ghose and Tyagi 1979, Nagodawithana 1976, Duc 2017, Fan 2014, Zhang 2009, Cramer 2002), and Ariyajaroenwong 2016 and Aiba et al. appear in the results without giving a value either. A ninth, Thatipamala et al. 1992, was found earlier, in the sourcing of ticket 05, and is not the result of any search listed here. None gives a value of Ki,S, nx, np or kd for the yeast behind the model's other values.

## What was not done

- No full text of any paper listed here was read. The values that the papers' tables may hold are therefore unknown, not absent. A reader with institutional access to Luong (1985), Ghose and Tyagi (1979) and Papagianni et al. (2007) could settle nx, np and Ki,S in an hour.
- Books and conference papers, and the original sources of the equations (Andrews 1968, Levenspiel 1980), were not searched.
- No search was run in a database other than PubMed and Consensus.
