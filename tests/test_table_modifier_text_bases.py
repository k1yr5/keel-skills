"""Skin-tone modifiers on text-default emoji bases must yield two columns."""

import unittest

from keel.table import display_width, format_table

INDEX_UP_LIGHT = "\u261d\U0001f3fb"
VICTORY_MEDIUM = "\u270c\U0001f3fd"

# Every text-default emoji that Unicode lists as a skin-tone modifier base.
TEXT_MODIFIER_BASES = (
    "\u261d",
    "\u26f9",
    "\u270c",
    "\u270d",
    "\U0001f574",
    "\U0001f575",
    "\U0001f590",
)
SKIN_TONES = ("\U0001f3fb", "\U0001f3fc", "\U0001f3fd", "\U0001f3fe", "\U0001f3ff")


class TableModifierTextBaseTests(unittest.TestCase):
    def test_modifier_promotes_text_default_base_to_two_columns(self) -> None:
        self.assertEqual(display_width("\u261d"), 1)
        self.assertEqual(display_width(INDEX_UP_LIGHT), 2)
        self.assertEqual(display_width(VICTORY_MEDIUM), 2)
        self.assertEqual(display_width("x" + INDEX_UP_LIGHT + "y"), 4)

    def test_every_text_default_modifier_base_widens_for_every_tone(self) -> None:
        for base in TEXT_MODIFIER_BASES:
            for tone in SKIN_TONES:
                with self.subTest(base=base, tone=hex(ord(tone))):
                    self.assertEqual(display_width(base), 1)
                    self.assertEqual(display_width(base + tone), 2)

    def test_repeated_modifier_and_vs16_after_promotion_add_nothing(self) -> None:
        self.assertEqual(display_width(INDEX_UP_LIGHT + "\U0001f3fb"), 2)
        self.assertEqual(display_width(INDEX_UP_LIGHT + "\ufe0f"), 2)

    def test_modifier_after_plain_text_still_takes_two_columns(self) -> None:
        # Regression guard: only emoji modifier bases are promoted.
        self.assertEqual(display_width("a\U0001f3fb"), 3)
        self.assertEqual(display_width("\u2764\U0001f3fb"), 3)

    def test_table_columns_stay_aligned_with_toned_text_default_emoji(self) -> None:
        table = format_table(
            ["Hand", "Count"],
            [[INDEX_UP_LIGHT + " up", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Hand   Count")
        self.assertEqual(lines[1], "-----  -----")
        self.assertEqual(lines[2], INDEX_UP_LIGHT + " up      1")
        self.assertEqual(lines[3], "plain     22")
        self.assertEqual(len({display_width(line) for line in lines}), 1)


if __name__ == "__main__":
    unittest.main()
