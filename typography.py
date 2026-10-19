"""Display typography for text the engines emit with plain ASCII punctuation.

The engines' response data is never changed: this runs at render time in
the templates (`{{ text|typeset }}`), so the data twin of a figure stays
byte-for-byte what the engine returned. It applies the rules of
Butterick's Practical Typography that can be applied mechanically:
curly quotes and apostrophes, real dashes and minus signs, the ellipsis
character, one space between sentences, and a non-breaking space between
a number and its unit. URLs and file paths are left exactly as written.
"""

from __future__ import annotations

import re

from markupsafe import Markup, escape

NBSP = "\u00a0"

_PROTECTED = re.compile(r"(https?://\S+|docs/[\w./#-]+)")
_UNITS = r"(?:°C|°|h|g/L/h|g/L|g/100\s?g|g/100\s?mL|mL|µL|mM|nm|g|L)"


def _plain(text: str) -> str:
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = text.replace("...", "\u2026")
    text = re.sub(r"(^|[\s(\[\u2014\u2013])\"", "\\1\u201c", text)
    text = text.replace('"', "\u201d")
    text = re.sub(r"(^|[\s(\[\u201c])'", "\\1\u2018", text)
    text = text.replace("'", "\u2019")
    text = re.sub(r"(?<=\d)-(?=\d)", "\u2013", text)
    text = text.replace(" - ", " \u2014 ")
    text = re.sub(r"(^|[\s(])-(?=\d)", "\\1\u2212", text)
    text = re.sub(rf"(\d)\s+({_UNITS})(?![A-Za-z°])", f"\\1{NBSP}\\2", text)
    text = re.sub(r"\b(Table|Figure|Plate|cycle|cycles) (\d)", f"\\1{NBSP}\\2", text)
    return text


# A strain name and an ISO date are identifiers: their hyphens are not ranges. Pages that show them opt in with
# `typeset_keeping_identifiers`; `typeset` is unchanged, so pages that were approved with the plain rule keep
# rendering as they were.
_PROTECTED_WITH_IDENTIFIERS = re.compile(_PROTECTED.pattern[:-1] + r"|CEN\.PK113-7D|\b\d{4}-\d{2}-\d{2}\b)")


def typeset(value: object) -> Markup:
    return _typeset(value, _PROTECTED)


def typeset_keeping_identifiers(value: object) -> Markup:
    return _typeset(value, _PROTECTED_WITH_IDENTIFIERS)


def _plain_after_text(piece: str) -> str:
    """Typeset a piece that follows a protected token: the token is text, so a quote at the start of the piece is
    an apostrophe or a closing quote, never an opening one."""
    return _plain("x" + piece)[1:]


def _typeset(value: object, protected: re.Pattern[str]) -> Markup:
    pieces = protected.split(str(value))
    return Markup("".join(
        str(escape(piece if index % 2 else (_plain(piece) if index == 0 else _plain_after_text(piece))))
        for index, piece in enumerate(pieces)
    ))
