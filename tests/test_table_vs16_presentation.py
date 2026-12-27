"""U+FE0F emoji presentation must widen text-default emoji in table columns."""

import unittest

from keel.table import display_width, format_table

HEART = "\u2764\ufe0f"
AIRPLANE = "\u2708\ufe0f"
COPYRIGHT = "\u00a9\ufe0f"
HEART_ON_FIRE = "\u2764\ufe0f\u200d\U0001f525"

class TableVs16PresentationTests(unittest.TestCase):
    def test_vs16_promotes_text_default_emoji_to_two_columns(self) -> None:
        self.assertEqual(display_width("\u2764"), 1)
        self.assertEqual(display_width(HEART), 2)
        self.assertEqual(display_width(AIRPLANE), 2)
        self.assertEqual(display_width(COPYRIGHT), 2)
        self.assertEqual(display_width(HEART_ON_FIRE), 2)
        self.assertEqual(display_width("x" + HEART + "y"), 4)

    def test_vs16_after_plain_text_keeps_its_width(self) -> None:
        self.assertEqual(display_width("x\ufe0fy"), 2)
        self.assertEqual(display_width("\u2764\ufe0ey"), 2)

    def test_table_columns_stay_aligned_with_vs16_emoji(self) -> None:
        table = format_table(
            ["Name", "Count"], [[HEART + " health", "1"], ["plain", "22"]], right=(1,)
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Name       Count")
        self.assertEqual(lines[1], "---------  -----")
        self.assertEqual(lines[2], HEART + " health      1")
        self.assertEqual(lines[3], "plain         22")

if __name__ == "__main__":
    unittest.main()
