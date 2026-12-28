"""Bare keycap marks and keycaps next to wide glyphs must measure correctly."""

import unittest

from keel.table import display_width, format_table

class TableBareKeycapEdgeTests(unittest.TestCase):
    def test_keycap_mark_without_a_base_adds_no_columns(self) -> None:
        # U+20E3 is a combining enclosing mark; with no base before it there
        # is no glyph to widen, so it must not add a column.
        self.assertEqual(display_width("\u20e3"), 0)
        self.assertEqual(display_width("\ufe0f\u20e3"), 0)

    def test_keycap_without_variation_selector_is_still_two_columns(self) -> None:
        self.assertEqual(display_width("1\u20e3"), 2)
        self.assertEqual(display_width("#\u20e3"), 2)

    def test_keycap_after_wide_emoji_keeps_both_glyph_widths(self) -> None:
        # Rocket (2 columns) followed by keycap one (2 columns) is 4 columns.
        self.assertEqual(display_width("\U0001F680" + "1\ufe0f\u20e3"), 4)

    def test_table_columns_stay_aligned_with_bare_keycap_mark(self) -> None:
        table = format_table(
            ["Name", "Count"], [["1\u20e3", "1"], ["plain", "22"]], right=(1,)
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Name   Count")
        self.assertEqual(lines[1], "-----  -----")
        self.assertEqual(lines[2], "1\u20e3" + " " * 9 + "1")
        self.assertEqual(lines[3], "plain     22")
        self.assertEqual(len({display_width(line) for line in lines}), 1)

if __name__ == "__main__":
    unittest.main()
