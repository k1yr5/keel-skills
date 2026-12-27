"""ZWJ-joined emoji sequences must measure as a single two-column glyph."""

import unittest

from keel.table import display_width, format_table

FAMILY = "\U0001F468\u200d\U0001F469\u200d\U0001F467"
TECHNOLOGIST = "\U0001F469\u200d\U0001F4BB"


class TableZwjSequenceTests(unittest.TestCase):
    def test_zwj_joined_wide_emoji_add_no_extra_columns(self) -> None:
        self.assertEqual(display_width(FAMILY), 2)
        self.assertEqual(display_width(TECHNOLOGIST), 2)
        # A four-person family chains three wide emoji through two joiners.
        self.assertEqual(display_width(FAMILY + "\u200d\U0001F466"), 2)
        self.assertEqual(display_width("x" + TECHNOLOGIST + "y"), 4)

    def test_zwj_between_narrow_characters_keeps_previous_width(self) -> None:
        # Only a joiner that follows a wide glyph joins the next wide glyph.
        self.assertEqual(display_width(FAMILY + "\u200dok"), 4)
        self.assertEqual(display_width("ab\u200dcd"), 4)

    def test_table_columns_stay_aligned_with_zwj_emoji(self) -> None:
        table = format_table(
            ["Who", "Count"],
            [[FAMILY + " team", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Who      Count")
        self.assertEqual(lines[1], "-------  -----")
        self.assertEqual(lines[2], FAMILY + " team      1")
        self.assertEqual(lines[3], "plain       22")


if __name__ == "__main__":
    unittest.main()
