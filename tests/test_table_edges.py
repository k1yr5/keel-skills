"""Control characters must not shift table columns."""

import unittest

from keel.table import display_width, format_table

class TableControlCharacterTests(unittest.TestCase):
    def test_control_characters_occupy_no_columns(self) -> None:
        # Docstring contract: Cc (control) characters are ignored when measuring.
        self.assertEqual(display_width("\x00\x07\x1b"), 0)
        self.assertEqual(display_width("a\tb"), 2)
        self.assertEqual(display_width("a\x7fb"), 2)

    def test_table_columns_stay_aligned_when_cells_contain_control_characters(self) -> None:
        table = format_table(["Name", "Count"], [["a\x07b", "1"], ["plain", "22"]])
        lines = table.splitlines()
        # "a\x07b" measures 2 columns, so its row pads to the "plain" width and
        # the second column still starts at the same display offset as line 1.
        self.assertEqual(lines[0], "Name   Count")
        self.assertEqual(lines[1], "-----  -----")
        self.assertEqual(lines[2], "a\x07b     1")
        self.assertEqual(lines[3], "plain  22")

if __name__ == "__main__":
    unittest.main()
