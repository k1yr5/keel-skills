"""ZWJ sequences ending in a VS16-promoted text-default emoji stay one glyph."""

import unittest

from keel.table import display_width, format_table

MAN_HEALTH_WORKER = "\U0001F468\u200d\u2695\ufe0f"
WOMAN_PILOT = "\U0001F469\u200d\u2708\ufe0f"
COUPLE_WITH_HEART = "\U0001F469\u200d\u2764\ufe0f\u200d\U0001F468"
MAN_TECHNOLOGIST = "\U0001F468\u200d\U0001F4BB"


class TableZwjVs16Tests(unittest.TestCase):
    def test_zwj_joined_vs16_emoji_stays_two_columns(self) -> None:
        # Man health worker: U+1F468 ZWJ U+2695 U+FE0F.
        self.assertEqual(display_width(MAN_HEALTH_WORKER), 2)
        # Woman pilot: U+1F469 ZWJ U+2708 U+FE0F.
        self.assertEqual(display_width(WOMAN_PILOT), 2)
        # Couple with heart has a text-default heart in the middle of the chain.
        self.assertEqual(display_width(COUPLE_WITH_HEART), 2)
        self.assertEqual(display_width("x" + MAN_HEALTH_WORKER + "y"), 4)

    def test_standalone_vs16_base_still_widens(self) -> None:
        # A text-default emoji that is not joined by ZWJ keeps its own width.
        self.assertEqual(display_width("\u2695\ufe0f"), 2)
        self.assertEqual(display_width("x\u2695\ufe0fy"), 4)
        # A narrow ZWJ sequence does not promote the joined text-default emoji
        # into the same glyph as the preceding ASCII text, so "x" + emoji is 3.
        self.assertEqual(display_width("x\u200d\u2695\ufe0f"), 3)

    def test_table_columns_stay_aligned_with_zwj_vs16_emoji(self) -> None:
        table = format_table(
            ["Role", "Count"],
            [[MAN_HEALTH_WORKER + " on call", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Role        Count")
        self.assertEqual(lines[1], "----------  -----")
        self.assertEqual(lines[2], MAN_HEALTH_WORKER + " on call      1")
        self.assertEqual(lines[3], "plain          22")
        self.assertEqual(len({display_width(line) for line in lines}), 1)


if __name__ == "__main__":
    unittest.main()
