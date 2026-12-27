"""Plain-text table formatting for the CLI and bench script."""

from __future__ import annotations

import unicodedata
from typing import Any, Iterable, Sequence


def display_width(text: str) -> int:
    """Return the number of terminal columns ``text`` occupies.

    East Asian wide and fullwidth characters (CJK text, fullwidth forms) and
    wide emoji take two columns, combining marks and format characters
    (zero-width joiner, variation selectors, bidi marks) take none, and control
    characters are ignored. A Fitzpatrick skin-tone modifier right after an
    emoji recolors that emoji and adds no columns of its own. Wide emoji
    joined by a zero-width joiner (family and profession sequences) count as
    one two-column glyph. Keycap sequences (a digit or #/* followed by
    U+FE0F and U+20E3) occupy two columns as well.
    """

    width = 0
    prev_wide = False
    after_zwj = False
    for char in text:
        category = unicodedata.category(char)
        if char == "\u200d":
            after_zwj = True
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
        # same two-column glyph, so it adds no columns of its own.
        if wide and prev_wide and after_zwj:
            after_zwj = False
            continue
        after_zwj = False
        width += 2 if wide else 1
        prev_wide = wide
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
