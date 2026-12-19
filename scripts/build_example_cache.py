"""Rebuild the stored results of the two fixed examples.

    venv/bin/python scripts/build_example_cache.py

Writes engine1/example_run.json and engine2/data/example_result.json. Run it
after anything that changes the examples' numbers; tests/shell/test_example_cache.py
fails until you do. It computes nothing new: it calls the engines' own code.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine1 import example_cache as engine1_cache  # noqa: E402
from engine2 import annotation, example_cache as engine2_cache  # noqa: E402

# The stored Engine 2 example is for the small annotation subsets bundled with the
# tool, which the hosted copy reads. Pin them, whatever full files are in Data/.
os.environ[annotation.R64_PATH_ENV] = str(annotation.FALLBACK_R64_PATH)
os.environ[annotation.GAF_PATH_ENV] = str(annotation.FALLBACK_GAF_PATH)
os.environ[annotation.CATALOG_PATH_ENV] = str(annotation.FALLBACK_CATALOG_PATH)


def write(path: Path, content: object) -> None:
    path.write_text(json.dumps(content, indent=1, sort_keys=True) + "\n")
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    write(engine1_cache.CACHE_FILE, engine1_cache.compute())
    result, analysis = engine2_cache.compute()
    write(engine2_cache.CACHE_FILE, engine2_cache.as_json(result, analysis))
