"""The stored result of Engine 2's built-in example.

Presentation mode opens Engine 2 on the ranked genes of the example file. That
always gives the same result, so it is computed once by
`scripts/build_example_cache.py` and stored in `data/example_result.json`; the
page reads the file instead of ranking again. The ranking is annotated from
Engine 2's reference files, so the stored result is used only when those are
the small subsets bundled with the tool and are byte for byte the ones it was
made with; with the full files installed (or a test's own), the example is
computed as before. `compute()` takes the example
file through the same steps as the upload flow (read it, take its one contrast,
confirm the reference group its column name gives, analyse). A test checks that
the stored file equals a fresh `compute()`.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from engine2 import annotation
from engine2.layers import analyze
from engine2.precomputed import (
    enumerate_contrasts,
    extract_contrast,
    implied_reference_group,
    parse_wide_multicontrast_input,
    validate_contrasts_found,
)
from engine2.schemas import AnalysisResult, NormalizedResult

EXAMPLE_FILE = Path(__file__).resolve().parent.parent / "shell" / "static" / "examples" / "schurch2016_deseq2_snf2_vs_wt_200genes.csv"
CACHE_FILE = Path(__file__).resolve().parent / "data" / "example_result.json"


def compute() -> tuple[NormalizedResult, AnalysisResult]:
    """Raises ReferenceDataError if the annotation reference data cannot be read."""
    table = parse_wide_multicontrast_input(EXAMPLE_FILE.read_bytes())
    contrasts = enumerate_contrasts(table)
    validate_contrasts_found(contrasts)
    contrast = contrasts[0]
    result = extract_contrast(table, contrast, implied_reference_group(contrast))
    return result, analyze(result)


def bundled_reference_fingerprint() -> str | None:
    """A hash of the three reference files Engine 2 would read now, or None if
    any of them is not one of the small subsets bundled with the tool."""
    paths = [annotation.r64_path(), annotation.gaf_path(), annotation.catalog_path()]
    if not all(path.startswith(str(annotation.FALLBACK_DIR)) for path in paths):
        return None
    digest = hashlib.sha256()
    for path in paths:
        digest.update(Path(path).read_bytes())
    return digest.hexdigest()


def as_json(result: NormalizedResult, analysis: AnalysisResult) -> dict[str, Any]:
    stored: dict[str, Any] = {
        "reference_files_sha256": bundled_reference_fingerprint(),
        "result": json.loads(result.model_dump_json()),
        "analysis": json.loads(analysis.model_dump_json()),
    }
    return stored


def load() -> tuple[NormalizedResult, AnalysisResult] | None:
    """The stored example, or None if the file is missing or the reference files are not the ones it was made with (the caller then computes it)."""
    if not CACHE_FILE.exists():
        return None
    stored = json.loads(CACHE_FILE.read_text())
    fingerprint = bundled_reference_fingerprint()
    if fingerprint is None or stored["reference_files_sha256"] != fingerprint:
        return None
    return NormalizedResult.model_validate(stored["result"]), AnalysisResult.model_validate(stored["analysis"])
