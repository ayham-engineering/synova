"""Stubbed boundary between the input stage and analysis layers 0-4.

Proves the seam: a normalized DE table + provenance record goes in, and
comes out unchanged. Layer logic itself is out of scope for this ticket
(docs/specs/spec-input-stage.md, "Out of Scope").
"""

from engine2.schemas import NormalizedResult


def stub_boundary(result: NormalizedResult) -> NormalizedResult:
    return result
