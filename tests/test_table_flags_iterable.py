"""Wide-emoji (flags) width and iterable-row tests for keel.table."""

import unittest

from keel.table import display_width, format_table

class TableFlagEmojiTests(unittest.TestCase):
    def test_regional_indicator_flag_pairs_occupy_two_columns(self) -> None:
        # U+1F1FA U+1F1F8 (US flag): each regional indicator is one column wide.
        self.assertEqual(display_width("\U0001F1FA\U0001F1F8"), 2)
        self.assertEqual(display_width("\U0001F1FA\U0001F1F8\U0001F1EF\U0001F1F5"), 4)
        self.assertEqual(display_width("x\U0001F1FA\U0001F1F8"), 3)
        # A combining mark attached to the flag still adds nothing.
        self.assertEqual(display_width("\U0001F1FA\U0001F1F8\u0301"), 2)

    def test_flag_columns_stay_aligned_in_table(self) -> None:
        table = format_table(
            ["Region", "Count"], [["\U0001F1FA\U0001F1F8 US", 3], ["plain", 10]], right=(1,)
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Region  Count")
        self.assertEqual(lines[1], "------  -----")
        self.assertEqual(lines[2], "\U0001F1FA\U0001F1F8 US       3")
        self.assertEqual(lines[3], "plain      10")
        widths = {display_width(line) for line in lines}
        self.assertEqual(len(widths), 1)

class FormatTableIterableRowsTests(unittest.TestCase):
    def test_one_shot_row_iterator_is_accepted(self) -> None:
        rows = (row for row in (["x"], ["yy"]))
        table = format_table(["A"], rows)
        # The generator is consumed once while measuring and still renders fully.
        self.assertEqual(table, "A\n--\nx\nyy")

if __name__ == "__main__":
    unittest.main()
