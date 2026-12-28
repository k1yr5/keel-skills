"""U+20E3 only widens the Unicode keycap bases (#, *, and ASCII digits)."""

import unittest

from keel.table import display_width, format_table

class TableNonKeycapBaseTests(unittest.TestCase):
    def test_non_keycap_ascii_base_does_not_widen(self) -> None:
        # U+20E3 is a combining enclosing mark; on a letter it stays zero width.
        self.assertEqual(display_width("a\u20e3"), 1)
        self.assertEqual(display_width("A\ufe0f\u20e3"), 1)

    def test_non_keycap_non_ascii_base_does_not_widen(self) -> None:
        self.assertEqual(display_width("\u00e9\u20e3"), 1)
        self.assertEqual(display_width("\u4e2d\u20e3"), 2)

    def test_all_digit_bases_still_widen_with_or_without_vs16(self) -> None:
        for digit in "0123456789":
            with self.subTest(digit=digit):
                self.assertEqual(display_width(digit + "\u20e3"), 2)
                self.assertEqual(display_width(digit + "\ufe0f\u20e3"), 2)

    def test_table_columns_stay_aligned_with_non_keycap_enclosing_mark(self) -> None:
        table = format_table(
            ["Name", "Count"], [["a\u20e3", "1"], ["plain", "22"]], right=(1,)
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Name   Count")
        self.assertEqual(lines[2], "a\u20e3" + " " * 10 + "1")
        self.assertEqual(len({display_width(line) for line in lines}), 1)

if __name__ == "__main__":
    unittest.main()
