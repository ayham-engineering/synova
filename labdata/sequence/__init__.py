"""Sequence tools for Lab data: FASTA reading, banded alignment, variant calling, protein consequence, primer binding and gene finding.

Ported to Python from synova-v7, the team's browser prototype (packages/core/src/sequence/), by iGEM Team Al-Nahrain-IRAQ 2026, which
holds the copyright; Apache-2.0, the licence of this repository and of the prototype, kept. The alignment, variant calling, protein
consequence, primer checking (with mismatches at the 3' end reported separately) and word-based gene location follow the prototype's
design and its documented fixes; the off-target scan (`offtarget.py`) and the reference loader (`reference.py`) are new. Nothing here
changes a prediction: a sequence result is evidence about a lab's own strain, never an input to a model.
"""
