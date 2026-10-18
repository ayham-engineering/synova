"""Comparing a screenshot with its approved reference image.

A pixel differs when any channel moves by more than CHANNEL_TOLERANCE; the
page fails when more than MAX_DIFFERING_FRACTION of pixels differ. A failure
writes the actual and diff images beside the reference.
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
    reference = REFERENCES / f"{name}-{width}.png"

    if update_references:
        reference.write_bytes(actual_bytes)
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
