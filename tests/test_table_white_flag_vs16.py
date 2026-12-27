"""U+1F3F3 WHITE FLAG is text-default and widens with U+FE0F, including rainbow flags."""

import unittest

from keel.table import display_width, format_table

WHITE_FLAG = "\U0001f3f3"
RAINBOW_FLAG = "\U0001f3f3\ufe0f\u200d\U0001f308"

class TableWhiteFlagVs16Tests(unittest.TestCase):
    def test_bare_white_flag_stays_narrow(self) -> None:
        self.assertEqual(display_width(WHITE_FLAG), 1)

    def test_vs16_promotes_white_flag_to_two_columns(self) -> None:
        self.assertEqual(display_width(WHITE_FLAG + "\ufe0f"), 2)

    def test_rainbow_flag_zwj_sequence_is_one_two_column_glyph(self) -> None:
        self.assertEqual(display_width(RAINBOW_FLAG), 2)
        self.assertEqual(display_width("a" + RAINBOW_FLAG + "b"), 4)

    def test_table_aligns_rows_containing_rainbow_flags(self) -> None:
        text = format_table(["flag", "n"], [[RAINBOW_FLAG, "1"], ["x", "2"]], right=(1,))
        lines = text.splitlines()
        self.assertEqual(display_width(lines[0]), display_width(lines[1]))
        self.assertEqual(display_width(lines[1]), display_width(lines[2]))

if __name__ == "__main__":
    unittest.main()
