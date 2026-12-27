"""Keycap emoji sequences occupy two terminal columns, not one."""

import unittest

from keel.table import display_width, format_table

KEYCAP_ONE = "1\ufe0f\u20e3"
KEYCAP_HASH = "#\ufe0f\u20e3"


class TableKeycapTests(unittest.TestCase):
    def test_keycap_digit_and_hash_are_two_columns(self) -> None:
        self.assertEqual(display_width(KEYCAP_ONE), 2)
        self.assertEqual(display_width(KEYCAP_HASH), 2)
        self.assertEqual(display_width("x" + KEYCAP_ONE + "y"), 4)

    def test_table_columns_stay_aligned_with_keycap_emoji(self) -> None:
        table = format_table(
            ["Key", "Count"],
            [[KEYCAP_ONE + " primary", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Key         Count")
        self.assertEqual(lines[1], "----------  -----")
        self.assertEqual(lines[2], KEYCAP_ONE + " primary      1")
        self.assertEqual(lines[3], "plain          22")
        self.assertEqual(len({display_width(line) for line in lines}), 1)


if __name__ == "__main__":
    unittest.main()
