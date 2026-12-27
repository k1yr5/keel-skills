"""Skin-tone modifiers inside ZWJ sequences must not add columns."""

import unittest

from keel.table import display_width, format_table

TECHNOLOGIST_TONED = "\U0001F469\U0001F3FD\u200d\U0001F4BB"
HANDSHAKE_TONED = "\U0001F468\U0001F3FB\u200d\U0001F91D\u200d\U0001F468\U0001F3FC"


class TableZwjSkinToneTests(unittest.TestCase):
    def test_zwj_sequence_with_skin_tone_stays_two_columns(self) -> None:
        # Woman technologist, medium skin tone (U+1F3FD) joined to a laptop.
        self.assertEqual(display_width(TECHNOLOGIST_TONED), 2)
        # Two people holding hands with different modifiers still render as one glyph.
        self.assertEqual(display_width(HANDSHAKE_TONED), 2)
        self.assertEqual(display_width("x" + TECHNOLOGIST_TONED + "y"), 4)
        self.assertEqual(display_width("x" + HANDSHAKE_TONED + "y"), 4)

    def test_skin_tone_after_zwj_join_does_not_start_a_new_glyph(self) -> None:
        # The modifier recolors the man before the joiner, and the joined wide
        # glyph after it is part of the same sequence.
        self.assertEqual(display_width("\U0001F468\U0001F3FB\u200d\U0001F91D"), 2)
        # A tone modifier that follows a plain narrow character still takes two columns.
        self.assertEqual(display_width("a\U0001F3FB"), 3)

    def test_trailing_zwj_adds_nothing(self) -> None:
        self.assertEqual(display_width("ab\u200d"), 2)
        self.assertEqual(display_width(HANDSHAKE_TONED + "\u200d"), 2)

    def test_table_columns_stay_aligned_with_toned_zwj_emoji(self) -> None:
        table = format_table(
            ["Who", "Count"],
            [[TECHNOLOGIST_TONED + " on call", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Who         Count")
        self.assertEqual(lines[1], "----------  -----")
        self.assertEqual(lines[2], TECHNOLOGIST_TONED + " on call      1")
        self.assertEqual(lines[3], "plain          22")
        self.assertEqual(len({display_width(line) for line in lines}), 1)


if __name__ == "__main__":
    unittest.main()
