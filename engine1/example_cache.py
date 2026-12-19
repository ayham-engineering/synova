"""The stored result of Engine 1's fixed example.

Presentation mode opens Engine 1 on the starting values already run: 30 °C,
100 g/L sugar, 0.1 g/L yeast, 72 h, seed 2026 and the default number of draws.
That run always gives the same result, so it is computed once by
`scripts/build_example_cache.py` and stored in `example_run.json`; the page
reads the file instead of running the model. `compute()` is the run itself,
unchanged: it calls the same `view.run`, `view.result_view` and
`view.parameter_rows` that a visitor's own run uses. A test checks that the
stored file equals a fresh `compute()`.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from engine1 import view
from engine1.simulate import Conditions

CACHE_FILE = Path(__file__).resolve().parent / "example_run.json"


def compute() -> dict[str, Any]:
    """Run the example and return what the page shows, as plain JSON values."""
    values = dict(view.DEFAULT_VALUES)
    outcome = view.run(values)
    result = view.result_view(outcome)
    result["conditions"] = asdict(result["conditions"])
    shown = {"values": values, "result": result, "parameters": view.parameter_rows(outcome)}
    stored: dict[str, Any] = json.loads(json.dumps(shown))
    return stored


def load() -> dict[str, Any] | None:
    """The stored example, or None if the file is missing or was made for other
    starting values (the caller then runs the model as before)."""
    if not CACHE_FILE.exists():
        return None
    stored: dict[str, Any] = json.loads(CACHE_FILE.read_text())
    if stored["values"] != dict(view.DEFAULT_VALUES):
        return None
    stored["result"]["conditions"] = Conditions(**stored["result"]["conditions"])
    return stored
