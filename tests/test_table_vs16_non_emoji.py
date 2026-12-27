"""U+FE0F must not widen symbols that have no emoji variation sequence."""

from __future__ import annotations

import unittest

from keel.table import display_width, format_table

ARROW_VS16 = "\u2192\ufe0f"  # RIGHTWARDS ARROW + VS16: arrow has no emoji form
BOX_VS16 = "\u2500\ufe0f"  # BOX DRAWINGS LIGHT HORIZONTAL + VS16
FOR_ALL_VS16 = "\u2200\ufe0f"  # FOR ALL + VS16
CHECK = "\u2714\ufe0f"  # HEAVY CHECK MARK does have an emoji form
TRADE_MARK = "\u2122\ufe0f"
DOUBLE_BANG = "\u203c\ufe0f"
BLACK_RIGHT_POINTING_TRIANGLE = "\u25b6\ufe0f"

class TableVs16NonEmojiTests(unittest.TestCase):
    def test_vs16_after_symbols_without_emoji_form_adds_no_width(self) -> None:
        self.assertEqual(display_width("\u2192"), 1)
        self.assertEqual(display_width(ARROW_VS16), 1)
        self.assertEqual(display_width(BOX_VS16), 1)
        self.assertEqual(display_width(FOR_ALL_VS16), 1)
        self.assertEqual(display_width("a" + ARROW_VS16 + "b"), 3)

    def test_vs16_still_widens_text_default_emoji_in_the_same_range(self) -> None:
        self.assertEqual(display_width(CHECK), 2)
        self.assertEqual(display_width(TRADE_MARK), 2)
        self.assertEqual(display_width(DOUBLE_BANG), 2)
        self.assertEqual(display_width(BLACK_RIGHT_POINTING_TRIANGLE), 2)
        self.assertEqual(display_width("\u2197\ufe0f"), 2)  # arrow WITH emoji form

    def test_lone_keycap_base_with_vs16_stays_narrow(self) -> None:
        self.assertEqual(display_width("#\ufe0f"), 1)
        self.assertEqual(display_width("1\ufe0f"), 1)
        self.assertEqual(display_width("1\ufe0f\u20e3"), 2)

    def test_table_columns_stay_aligned_with_non_emoji_vs16(self) -> None:
        table = format_table(
            ["Step", "Next"],
            [[ARROW_VS16 + " next", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(len({display_width(line) for line in lines}), 1)
        self.assertEqual(lines[1], "------  ----")
        self.assertEqual(lines[2], ARROW_VS16 + " next     1")
        self.assertEqual(lines[3], "plain     22")

if __name__ == "__main__":
    unittest.main()
