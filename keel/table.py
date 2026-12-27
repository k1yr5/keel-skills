"""Plain-text table formatting for the CLI and bench script."""

from __future__ import annotations

import unicodedata
from typing import Any, Iterable, Sequence


_VS16_WIDENS = (
    0x00A9,
    0x00AE,
    0x3030,
    0x303D,
    0x3297,
    0x3299,
    # U+1F3F3 WHITE FLAG is text-default (narrow) and becomes the wide emoji
    # base of the rainbow flag U+1F3F3 U+FE0F U+200D U+1F308 when followed by VS16.
    0x1F3F3,
)

def _vs16_base_can_widen(code: int) -> bool:
    """True for text-default emoji bases that U+FE0F promotes to two columns."""
    return code in _VS16_WIDENS or 0x203C <= code <= 0x2B55

def display_width(text: str) -> int:
    """Return the number of terminal columns ``text`` occupies.

    East Asian wide and fullwidth characters (CJK text, fullwidth forms) and
    wide emoji take two columns, combining marks and format characters
    (zero-width joiner, variation selectors, bidi marks) take none, and control
    characters are ignored. A Fitzpatrick skin-tone modifier right after an
    emoji recolors that emoji and adds no columns of its own. A variation
    selector U+FE0F promotes a text-default emoji (for example U+2764 heart) to
    its wide emoji presentation. Wide emoji joined by a zero-width joiner
    (family and profession sequences) count as one two-column glyph. Keycap
    sequences (a digit or #/* followed by U+FE0F and U+20E3) occupy two columns
    as well.
    """

    width = 0
    prev_wide = False
    prev_code: int | None = None
    after_zwj = False
    for char in text:
        category = unicodedata.category(char)
        if char == "\u200d":
            after_zwj = True
            continue
        if char == "\ufe0f":
            # Emoji presentation selector: a narrow text-default emoji becomes
            # a two-column glyph, while ordinary text such as "x" is unchanged.
            if width > 0 and not prev_wide and prev_code is not None and _vs16_base_can_widen(prev_code):
                width += 1
                prev_wide = True
            continue
        if char == "\u20e3":
            # U+20E3 turns the preceding ASCII base into a two-column keycap
            # glyph (for example 1️⃣). The base already contributed one column.
            if width > 0 and not prev_wide:
                width += 1
            continue
        if category in ("Mn", "Me", "Cf", "Cc"):
            continue
        wide = unicodedata.east_asian_width(char) in ("W", "F")
        if wide and prev_wide and 0x1F3FB <= ord(char) <= 0x1F3FF:
            continue
        # A wide emoji joined to a preceding wide emoji by ZWJ (e.g. the
        # people in a family or profession sequence) renders as part of that
        # same two-column glyph, so it adds no columns of its own. The same
        # applies to a text-default emoji base (for example U+2695 in
        # U+1F468 ZWJ U+2695 U+FE0F) that is joined by ZWJ and promoted by a
        # following U+FE0F: the selector must not turn it into two glyphs.
        if prev_wide and after_zwj and (wide or _vs16_base_can_widen(ord(char))):
            after_zwj = False
            prev_code = ord(char)
            continue
        after_zwj = False
        width += 2 if wide else 1
        prev_wide = wide
        prev_code = ord(char)
    return width


def format_table(
    headers: Sequence[str],
    rows: Iterable[Sequence[Any]],
    right: Iterable[int] = (),
) -> str:
    """Render an aligned plain-text table with a dashed header underline.

    ``right`` holds column indexes to right-align (conventionally numbers).
    Padding follows terminal column width, not character count, so CJK text,
    emoji and combining marks keep the later columns lined up; ASCII output is
    unchanged. Trailing whitespace is stripped from every line so output is
    copy-friendly.
    """

    right_set = set(right)
    body = [[str(cell) for cell in row] for row in rows]
    head = [str(cell) for cell in headers]
    if body and any(len(row) != len(head) for row in body):
        raise ValueError("every table row must have the same number of columns as headers")
    widths = [display_width(cell) for cell in head]
    for row in body:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], display_width(cell))

    def pad(cell: str, width: int, align_right: bool) -> str:
        gap = " " * max(0, width - display_width(cell))
        return gap + cell if align_right else cell + gap

    def render(cells: Sequence[str]) -> str:
        padded = [
            pad(cell, widths[idx], idx in right_set)
            for idx, cell in enumerate(cells)
        ]
        return "  ".join(padded).rstrip()

    lines = [render(head), "  ".join("-" * width for width in widths).rstrip()]
    lines.extend(render(row) for row in body)
    return "\n".join(lines)


__all__ = ["display_width", "format_table"]
