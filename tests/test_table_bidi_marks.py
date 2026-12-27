"""Bidi format marks must not shift table columns."""

from __future__ import annotations

import unittest

from keel.table import display_width, format_table


class TableBidiMarkTests(unittest.TestCase):
    def test_bidi_marks_occupy_no_columns(self) -> None:
        # Docstring contract: Cf format characters such as bidi marks take none.
        self.assertEqual(display_width("\u200fabc\u200e"), 3)
        self.assertEqual(display_width("\u202eabc\u202c"), 3)
        self.assertEqual(display_width("\u2066abc\u2069"), 3)

    def test_table_columns_stay_aligned_with_bidi_marks(self) -> None:
        table = format_table(
            ["Name", "Count"],
            [["\u200fRTL\u200e", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(len({display_width(line) for line in lines}), 1)
        self.assertIn("\u200fRTL\u200e", lines[2])
        self.assertTrue(lines[2].endswith("     1"))


if __name__ == "__main__":
    unittest.main()
