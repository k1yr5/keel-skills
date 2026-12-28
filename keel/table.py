"""Plain-text table formatting for the CLI and bench script."""

from __future__ import annotations

import unicodedata
from typing import Any, Iterable, Sequence


# Code points that have a text presentation by default but are promoted to a
# two-column emoji by U+FE0F (Unicode emoji-variation-sequences.txt, emoji
# style, single-codepoint bases). Keycap bases (#, *, 0-9) are deliberately
# absent: they widen only as part of a full keycap sequence (see U+20E3).
_VS16_BASES = frozenset({
    0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139, 0x2194, 0x2195, 0x2196, 0x2197,
    0x2198, 0x2199, 0x21A9, 0x21AA, 0x231A, 0x231B, 0x2328, 0x23CF, 0x23E9, 0x23EA,
    0x23EB, 0x23EC, 0x23ED, 0x23EE, 0x23EF, 0x23F0, 0x23F1, 0x23F2, 0x23F3, 0x23F8,
    0x23F9, 0x23FA, 0x24C2, 0x25AA, 0x25AB, 0x25B6, 0x25C0, 0x25FB, 0x25FC, 0x25FD,
    0x25FE, 0x2600, 0x2601, 0x2602, 0x2603, 0x2604, 0x260E, 0x2611, 0x2614, 0x2615,
    0x2618, 0x261D, 0x2620, 0x2622, 0x2623, 0x2626, 0x262A, 0x262E, 0x262F, 0x2638,
    0x2639, 0x263A, 0x2640, 0x2642, 0x2648, 0x2649, 0x264A, 0x264B, 0x264C, 0x264D,
    0x264E, 0x264F, 0x2650, 0x2651, 0x2652, 0x2653, 0x265F, 0x2660, 0x2663, 0x2665,
    0x2666, 0x2668, 0x267B, 0x267E, 0x267F, 0x2692, 0x2693, 0x2694, 0x2695, 0x2696,
    0x2697, 0x2699, 0x269B, 0x269C, 0x26A0, 0x26A1, 0x26A7, 0x26AA, 0x26AB, 0x26B0,
    0x26B1, 0x26BD, 0x26BE, 0x26C4, 0x26C5, 0x26C8, 0x26CE, 0x26CF, 0x26D1, 0x26D3,
    0x26D4, 0x26E9, 0x26EA, 0x26F0, 0x26F1, 0x26F2, 0x26F3, 0x26F4, 0x26F5, 0x26F7,
    0x26F8, 0x26F9, 0x26FA, 0x26FD, 0x2702, 0x2705, 0x2708, 0x2709, 0x270A, 0x270B,
    0x270C, 0x270D, 0x270F, 0x2712, 0x2714, 0x2716, 0x271D, 0x2721, 0x2728, 0x2733,
    0x2734, 0x2744, 0x2747, 0x274C, 0x274E, 0x2753, 0x2754, 0x2755, 0x2757, 0x2763,
    0x2764, 0x2795, 0x2796, 0x2797, 0x27A1, 0x27B0, 0x27BF, 0x2934, 0x2935, 0x2B05,
    0x2B06, 0x2B07, 0x2B1B, 0x2B1C, 0x2B50, 0x2B55, 0x3030, 0x303D, 0x3297, 0x3299,
    0x1F004, 0x1F170, 0x1F171, 0x1F17E, 0x1F17F, 0x1F202, 0x1F21A, 0x1F22F, 0x1F237,
    0x1F30D, 0x1F30E, 0x1F30F, 0x1F315, 0x1F31C, 0x1F321, 0x1F324, 0x1F325, 0x1F326,
    0x1F327, 0x1F328, 0x1F329, 0x1F32A, 0x1F32B, 0x1F32C, 0x1F336, 0x1F378, 0x1F37D,
    0x1F393, 0x1F396, 0x1F397, 0x1F399, 0x1F39A, 0x1F39B, 0x1F39E, 0x1F39F, 0x1F3A7,
    0x1F3AC, 0x1F3AD, 0x1F3AE, 0x1F3C2, 0x1F3C4, 0x1F3C6, 0x1F3CA, 0x1F3CB, 0x1F3CC,
    0x1F3CD, 0x1F3CE, 0x1F3D4, 0x1F3D5, 0x1F3D6, 0x1F3D7, 0x1F3D8, 0x1F3D9, 0x1F3DA,
    0x1F3DB, 0x1F3DC, 0x1F3DD, 0x1F3DE, 0x1F3DF, 0x1F3E0, 0x1F3ED, 0x1F3F3, 0x1F3F5,
    0x1F3F7, 0x1F408, 0x1F415, 0x1F41F, 0x1F426, 0x1F43F, 0x1F441, 0x1F442, 0x1F446,
    0x1F447, 0x1F448, 0x1F449, 0x1F44D, 0x1F44E, 0x1F453, 0x1F46A, 0x1F47D, 0x1F4A3,
    0x1F4B0, 0x1F4B3, 0x1F4BB, 0x1F4BF, 0x1F4CB, 0x1F4DA, 0x1F4DF, 0x1F4E4, 0x1F4E5,
    0x1F4E6, 0x1F4EA, 0x1F4EB, 0x1F4EC, 0x1F4ED, 0x1F4F7, 0x1F4F9, 0x1F4FA, 0x1F4FB,
    0x1F4FD, 0x1F508, 0x1F50D, 0x1F512, 0x1F513, 0x1F549, 0x1F54A, 0x1F550, 0x1F551,
    0x1F552, 0x1F553, 0x1F554, 0x1F555, 0x1F556, 0x1F557, 0x1F558, 0x1F559, 0x1F55A,
    0x1F55B, 0x1F55C, 0x1F55D, 0x1F55E, 0x1F55F, 0x1F560, 0x1F561, 0x1F562, 0x1F563,
    0x1F564, 0x1F565, 0x1F566, 0x1F567, 0x1F56F, 0x1F570, 0x1F573, 0x1F574, 0x1F575,
    0x1F576, 0x1F577, 0x1F578, 0x1F579, 0x1F587, 0x1F58A, 0x1F58B, 0x1F58C, 0x1F58D,
    0x1F590, 0x1F5A5, 0x1F5A8, 0x1F5B1, 0x1F5B2, 0x1F5BC, 0x1F5C2, 0x1F5C3, 0x1F5C4,
    0x1F5D1, 0x1F5D2, 0x1F5D3, 0x1F5DC, 0x1F5DD, 0x1F5DE, 0x1F5E1, 0x1F5E3, 0x1F5E8,
    0x1F5EF, 0x1F5F3, 0x1F5FA, 0x1F610, 0x1F687, 0x1F68D, 0x1F691, 0x1F694, 0x1F698,
    0x1F6AD, 0x1F6B2, 0x1F6B9, 0x1F6BA, 0x1F6BC, 0x1F6CB, 0x1F6CD, 0x1F6CE, 0x1F6CF,
    0x1F6E0, 0x1F6E1, 0x1F6E2, 0x1F6E3, 0x1F6E4, 0x1F6E5, 0x1F6E9, 0x1F6F0, 0x1F6F3,
})

# Text-default emoji that accept a Fitzpatrick skin-tone modifier. The rest of
# the modifier bases are already two columns wide on their own; these seven
# start at one column and widen to two once a tone modifier is appended.
_MODIFIER_TEXT_BASES = frozenset({
    0x261D, 0x26F9, 0x270C, 0x270D, 0x1F574, 0x1F575, 0x1F590,
})

def _is_skin_tone(code: int) -> bool:
    """True for the Fitzpatrick skin-tone modifiers U+1F3FB..U+1F3FF."""
    return 0x1F3FB <= code <= 0x1F3FF

def _vs16_base_can_widen(code: int) -> bool:
    """True for text-default emoji bases that U+FE0F promotes to two columns."""
    return code in _VS16_BASES

def _is_keycap_base(code: int | None) -> bool:
    """True for the ASCII bases allowed in a Unicode keycap sequence."""
    return code in (0x23, 0x2A) or (code is not None and 0x30 <= code <= 0x39)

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
            # U+20E3 turns one of the keycap bases (#, *, or a digit) into a
            # two-column keycap glyph (for example 1️⃣). The base already
            # contributed one column. On any other base it is only a combining
            # enclosing mark and must not add width.
            if width > 0 and not prev_wide and _is_keycap_base(prev_code):
                width += 1
            continue
        if category in ("Mn", "Me", "Cf", "Cc"):
            continue
        wide = unicodedata.east_asian_width(char) in ("W", "F")
        if wide and prev_wide and _is_skin_tone(ord(char)):
            continue
        if wide and _is_skin_tone(ord(char)):
            # A modifier on a text-default base (for example U+261D index
            # pointing up) promotes that one-column base to a two-column
            # emoji; the modifier itself adds nothing on top.
            if not after_zwj and prev_code in _MODIFIER_TEXT_BASES:
                width += 1
                prev_wide = True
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
