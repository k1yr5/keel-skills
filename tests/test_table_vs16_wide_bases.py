"""U+FE0F after an already-wide VS16 base must not add a third column."""

import unittest

from keel.table import display_width, format_table

# Emoji-presentation symbols that are already two columns wide on their own
# but still appear in Unicode emoji-variation-sequences.txt with U+FE0F.
ALREADY_WIDE_BASES = (
    "\u231a",  # WATCH
    "\u231b",  # HOURGLASS
    "\u23e9",  # BLACK RIGHT-POINTING DOUBLE TRIANGLE
    "\u23f0",  # ALARM CLOCK
    "\u2614",  # UMBRELLA WITH RAIN DROPS
    "\u2648",  # ARIES
    "\u26a1",  # HIGH VOLTAGE
)

class TableVs16WideBaseTests(unittest.TestCase):
    def test_vs16_on_already_wide_base_keeps_two_columns(self) -> None:
        for base in ALREADY_WIDE_BASES:
            with self.subTest(base=hex(ord(base))):
                self.assertEqual(display_width(base), 2)
                self.assertEqual(display_width(base + "\ufe0f"), 2)
                self.assertEqual(display_width("x" + base + "\ufe0f" + "y"), 4)

    def test_table_columns_stay_aligned_with_wide_vs16_bases(self) -> None:
        watch = "\u231a\ufe0f"
        table = format_table(
            ["Clock", "Count"],
            [[watch + " watch", "1"], ["plain", "22"]],
            right=(1,),
        )
        lines = table.splitlines()
        self.assertEqual(lines[0], "Clock     Count")
        self.assertEqual(lines[1], "--------  -----")
        self.assertEqual(lines[2], watch + " watch      1")
        self.assertEqual(lines[3], "plain        22")
        self.assertEqual(len({display_width(line) for line in lines}), 1)

if __name__ == "__main__":
    unittest.main()
