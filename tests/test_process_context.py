"""The sucrose-medium / target-application framing lives in one place -
issue #34. Process facts are still changing, so every user-facing note
that states them must carry the shared constant, not its own copy."""

from legacy.engine1.notes import LUMPED_TOTAL_SUGAR
from legacy.engine1.parameters import GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE
from engine2.layers import GO_SCOPE_NOTE
from process_context import PROCESS_FRAMING


def test_framing_names_the_sucrose_medium_and_the_target_application():
    assert "sucrose medium" in PROCESS_FRAMING
    assert "target application" in PROCESS_FRAMING


def test_every_user_facing_process_note_carries_the_shared_framing():
    for note in (
        GO_SCOPE_NOTE,
        GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
        LUMPED_TOTAL_SUGAR.statement,
    ):
        assert PROCESS_FRAMING in note


def test_no_note_states_a_process_temperature():
    for note in (
        PROCESS_FRAMING,
        GO_SCOPE_NOTE,
        GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
        LUMPED_TOTAL_SUGAR.statement,
    ):
        assert "°C" not in note and " C " not in note
