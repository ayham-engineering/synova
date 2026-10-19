"""The display typography applied to engine text at render time."""

from typography import typeset, typeset_keeping_identifiers

NBSP = " "


def test_straight_quotes_and_apostrophes_become_curly() -> None:
    assert str(typeset("the model's \"top\" condition")) == "the model’s “top” condition"


def test_a_number_and_its_unit_are_bound_by_a_no_break_space() -> None:
    assert str(typeset("30 °C and 72 h at 5 g/L")) == f"30{NBSP}°C and 72{NBSP}h at 5{NBSP}g/L"


def test_a_percent_sign_stays_tight_to_its_number() -> None:
    assert "25%" in str(typeset("25% inoculum"))


def test_ranges_dashes_minus_and_ellipsis_are_the_real_characters() -> None:
    assert str(typeset("1-41 range")) == "1–41 range"
    assert str(typeset("a - b")) == "a — b"
    assert str(typeset("-5 degrees")) == "−5 degrees"
    assert str(typeset("wait...")) == "wait…"


def test_one_space_between_sentences() -> None:
    assert str(typeset("One.  Two.")) == "One. Two."


def test_urls_and_paths_are_left_exactly_as_written() -> None:
    text = "see https://doi.org/10.1002/fsn3.2175 and docs/research/engine1-kinetic-parameters-sourcing.md #5"
    assert "https://doi.org/10.1002/fsn3.2175" in str(typeset(text))
    assert "docs/research/engine1-kinetic-parameters-sourcing.md" in str(typeset(text))


def test_markup_in_the_text_is_escaped() -> None:
    assert "<script>" not in str(typeset("<script>alert(1)</script>"))


def test_the_strain_name_keeps_its_hyphen_because_it_is_an_identifier_and_not_a_range() -> None:
    assert str(typeset_keeping_identifiers("strain CEN.PK113-7D, 1-41 range")) == "strain CEN.PK113-7D, 1–41 range"
    assert str(typeset("strain CEN.PK113-7D")) == "strain CEN.PK113–7D", "the plain rule is unchanged for pages approved with it"


def test_an_iso_date_keeps_its_hyphens_and_is_not_turned_into_a_range() -> None:
    assert str(typeset_keeping_identifiers("read on 2026-10-19 and 1-41")) == "read on 2026-10-19 and 1–41"


def test_an_apostrophe_straight_after_a_protected_name_is_an_apostrophe_not_an_opening_quote() -> None:
    assert str(typeset_keeping_identifiers("this is CEN.PK113-7D's own value")) == "this is CEN.PK113-7D’s own value"
    assert str(typeset("see docs/DATA.md's table")) == "see docs/DATA.md’s table"
    assert str(typeset_keeping_identifiers('he said "CEN.PK113-7D" twice')) == "he said “CEN.PK113-7D” twice"
