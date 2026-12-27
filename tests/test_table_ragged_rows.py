"""Boundary tests for format_table rows: no rows and mismatched column counts."""

from __future__ import annotations

import unittest

from keel.table import format_table


class FormatTableRowShapeTests(unittest.TestCase):
    def test_header_only_table_has_no_trailing_whitespace(self) -> None:
        # With no body rows the widths come from the headers alone; right
        # alignment of the last column must not leave trailing spaces.
        table = format_table(["A", "B"], [], right=(1,))
        self.assertEqual(table, "A  B\n-  -")

    def test_row_with_fewer_columns_than_headers_raises(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "same number of columns as headers"
        ):
            format_table(["A", "B"], [["only-one"]])

    def test_row_with_more_columns_than_headers_raises(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "same number of columns as headers"
        ):
            format_table(["A", "B"], [["x", "y", "z"]])

    def test_generator_rows_are_checked_once_not_consumed_twice(self) -> None:
        rows = (row for row in (["a", "1"], ["bb", "22"]))
        table = format_table(["Name", "N"], rows, right=(1,))
        self.assertEqual(table, "Name   N\n----  --\na      1\nbb    22")


if __name__ == "__main__":
    unittest.main()
