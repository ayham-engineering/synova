# Test fixtures are small real subsets of published data, committed with the script that built them

Status: accepted, 2026-10-19.

The project's rule is that no data is synthetic, and the rule covers test data. Engine 2's fixtures broke it from the start of the project: genes with placeholder names, made-up counts, a GAF file whose own header said it was not the real file, and a catalogue citing a placeholder paper. Two early specs had even written the choice down as a decision. We decided that every fixture is real data, or real data with exactly one named defect where a test needs a case that real data does not contain, and that the fixtures live in git as small subsets, each with its source, licence and checksum.

## Why subsets in git, which the data constraint would normally forbid

The repository constraint keeps data files out of git and destined for Zenodo, and ADR-0007 made a narrow exception for the Strain comparison table. The Engine 2 fixtures extend that exception, so it is recorded here and not left implicit. They total about 200 KB (175 KB of fixture data, its provenance record, and a 12 KB copy of two of the files as the visitor examples), are drawn from published sources whose licences were checked at the source, and are rebuilt by one script, `tests/engine2/build_fixtures.py`, from inputs pinned by SHA-256. A test (`tests/test_fixtures_are_real.py`) fails the suite if a fixture is added without a registered class, source and licence, if a checksum no longer matches, or if a marker of the old invented data returns.

## Considered options

- **Keep the invented fixtures and label them.** The product already did this ("a synthetic test file"). It is honest but breaks the rule, and the invented rows had real-world errors of their own, for example a gene symbol attached to the wrong identifier.
- **Download real data when the tests run.** This makes the suite depend on a third-party site and on the network, and the iGEM requirement is a build that reproduces from a clean clone.
- **Commit the full datasets.** The counts for 96 replicates and the full GAF are far larger than any test needs, and the project's own reference files are not yet on Zenodo.
- **Subsets of real data, with a defect only where real data lacks the case.** Chosen. It keeps the suite offline and small, and the build script shows exactly how each file was derived.

## Consequences

- The Engine 2 raw-counts and precomputed-results tests now run on real counts from Schurch et al. (2016): 200 genes, three wild-type and three snf2-deletion replicates. The knocked-out gene SNF2 must fall, which gives the suite an independent positive control, and the expected result of the analysis is worked out at build time with pydeseq2 directly, so the engine is compared with a result it did not produce.
- Cases that real data does not contain use real data with one named defect: an annotation negated by NOT, a gene with no coordinates, an ambiguous annotation row that carries a checked term, a catalogue entry with a secondary status, and malformed uploads (a duplicated sample name, a decimal count, a legacy hint row, unrecognised column names). Two more are made inside a test from a real row, by changing one identifier: an accession with its version altered, and the shared mitochondrial accession. Each fixture defect is recorded in its provenance, and `tests/engine2/test_defect_fixtures_catch_faults.py` breaks the engine on purpose to confirm that the defect fixtures catch the faults they exist for.
- The two example files offered to visitors on the Engine 2 page are copies of real fixtures, and the page now says what they are.
- The fixtures cannot be rebuilt without the project's local reference files (`Data/`), which are not yet on Zenodo. The committed fixtures and their checksums let anyone run the suite, and the script verifies those inputs by SHA-256 so the same files give the same fixtures.
- The licence of the count table is a judgement. The repository that holds it is under the MIT licence, whose text refers to software and documentation, and the raw reads are public under the INSDC policy of free and unrestricted access. The team relies on both and records the reading in `docs/DATA.md`. The team accepted the reading as low-risk on 2026-10-19. It is not a legal opinion.
