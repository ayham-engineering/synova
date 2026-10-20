# Small, real, licensed, checksummed fixtures and app constants are committed; large datasets and model weights are not

Status: proposed, 2026-10-20.

CLAUDE.md said data files never go into git, but the tool cannot be tested or run from a clean clone without some data: the
Engine 2 test fixtures (subsets of Schurch et al. 2016 and SGD), the Trivellin phenotype table that Strain comparison reads
(ADR-0007), the Lab data raw-curve fixtures, the Engine 1 parameter records (`engine1/data/*.json`) and the two example files on
the Engine 2 page. The judges must be able to run `make test` and `make reproduce` from a clean clone, and the rule did not say how.

A data file may be committed only if all of these hold: it is real (from a published or team-measured source, not invented,
except the defect fixtures already named in docs/DATA.md); its licence permits redistribution and is recorded (README, docs/DATA.md
or a LICENSE file beside it); its provenance and SHA-256 are recorded (a PROVENANCE.json, a provenance file, or a build script that
checks the hash); and it is under 1 MB. The largest committed today is `strains/data/trivellin_phenotypes.csv` at about 300 KB.
App constants (parameter records with their sources) count as such files.

Never committed: full datasets (whole count tables, full reference genomes, raw instrument exports beyond a test subset), model
weights, and anything over 1 MB. These go to Zenodo, fetched and checked by a make target, as `make reference` does now.

Alternatives rejected. Keeping every data file out of git would leave the suite unrunnable from a clean clone until the Zenodo
deposit exists. Git LFS would add a dependency judges may not have. A size limit alone would admit synthetic or unlicensed files.
