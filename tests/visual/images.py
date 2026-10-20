"""Comparing a screenshot with its approved reference image.

A pixel differs when any channel moves by more than CHANNEL_TOLERANCE; the
page fails when more than MAX_DIFFERING_FRACTION of pixels differ. A failure
writes the actual and diff images beside the reference.

References are kept small, because every regeneration stays in git history. Since the ui-redesign
(2026-10-20) there are six, all lossless WebP; the rest of the layout is checked by geometry and accessibility
assertions (geometry.py), which do not need images.
"""

from __future__ import annotations

import io
import pathlib

import pytest
from PIL import Image, ImageChops

REFERENCES = pathlib.Path(__file__).parent / "references"

CHANNEL_TOLERANCE = 8
MAX_DIFFERING_FRACTION = 0.001


def check_against_reference(name: str, width: int, actual_bytes: bytes, update_references: bool) -> None:
    webp = REFERENCES / f"{name}-{width}.webp"
    png = REFERENCES / f"{name}-{width}.png"
    reference = webp if webp.exists() or not png.exists() else png

    if update_references:
        Image.open(io.BytesIO(actual_bytes)).convert("RGB").save(webp, "WEBP", lossless=True, quality=100, method=6)
        png.unlink(missing_ok=True)
        return

    assert reference.exists(), f"no approved reference {reference.name}; run with --update-visual-references"
    actual = Image.open(io.BytesIO(actual_bytes)).convert("RGB")
    expected = Image.open(reference).convert("RGB")
    if actual.size != expected.size:
        actual.save(reference.with_suffix(".actual.png"))
        pytest.fail(f"{reference.name}: size {actual.size} differs from reference {expected.size}")

    difference = ImageChops.difference(actual, expected)
    mask = difference.convert("L").point(lambda v: 255 if v > CHANNEL_TOLERANCE else 0)
    differing = mask.histogram()[255]
    fraction = differing / (actual.width * actual.height)
    if fraction > MAX_DIFFERING_FRACTION:
        actual.save(reference.with_suffix(".actual.png"))
        mask.save(reference.with_suffix(".diff.png"))
        pytest.fail(f"{reference.name}: {fraction:.4%} of pixels differ (allowed {MAX_DIFFERING_FRACTION:.4%})")
