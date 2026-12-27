"""Regional-indicator flags and subdivision tag sequences stay two columns wide."""

from __future__ import annotations

import unittest

from keel.table import display_width, format_table


class FlagSequenceWidthTests(unittest.TestCase):
    def test_regional_indicator_pair_counts_as_one_two_column_flag(self) -> None:
        # U+1F1FA U+1F1F8 is the United States flag: two regional indicators
        # that render together as a single two-column glyph. A lone indicator
        # is not a flag and keeps its one-column width.
        self.assertEqual(display_width("\U0001F1FA\U0001F1F8"), 2)
        self.assertEqual(display_width("\U0001F1FA"), 1)

    def test_subdivision_tag_sequence_adds_no_columns(self) -> None:
        # Black flag (wide, 2 columns) followed by tag characters
        # U+E0067..U+E007F, which are format characters and must not widen it.
        tag_flag = (
            "\U0001F3F4"
            "\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F"
        )
        self.assertEqual(display_width(tag_flag), 2)

    def test_table_columns_stay_aligned_with_flag_emoji(self) -> None:
        table = format_table(
            ["Name", "Count"],
            [["\U0001F1FA\U0001F1F8 us", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Name   Count")
        self.assertEqual(lines[1], "-----  -----")
        self.assertEqual(lines[2], "\U0001F1FA\U0001F1F8 us      1")
        self.assertEqual(lines[3], "plain     22")


if __name__ == "__main__":
    unittest.main()
