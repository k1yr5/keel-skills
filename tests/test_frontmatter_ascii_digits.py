"""Non-ASCII decimal digits must stay plain strings, not become numbers."""

from __future__ import annotations

import unittest

from keel.frontmatter import parse_frontmatter


class FrontmatterAsciiDigitsTests(unittest.TestCase):
    def test_non_ascii_digits_are_not_parsed_as_numbers(self) -> None:
        text = (
            "---\n"
            "arabic: \u0661\u0662\n"
            "devanagari: \u0967\u0968\n"
            "fullwidth: \uff11\uff12\n"
            "decimal: \u0661.\u0665\n"
            "exponent: 1e\u0662\n"
            "list: [\u0663, 4, \u0665.\u0666]\n"
            "---\n"
        )
        data, _ = parse_frontmatter(text)
        self.assertEqual(data["arabic"], "\u0661\u0662")
        self.assertEqual(data["devanagari"], "\u0967\u0968")
        self.assertEqual(data["fullwidth"], "\uff11\uff12")
        self.assertEqual(data["decimal"], "\u0661.\u0665")
        self.assertEqual(data["exponent"], "1e\u0662")
        self.assertEqual(data["list"], ["\u0663", 4, "\u0665.\u0666"])

    def test_ascii_numbers_still_parse_as_int_and_float(self) -> None:
        data, _ = parse_frontmatter(
            "---\nint: -42\nzero: 0\nfloat: -0.5\nexp: 1.5e+2\n---\n"
        )
        self.assertEqual(data, {"int": -42, "zero": 0, "float": -0.5, "exp": 150.0})


if __name__ == "__main__":
    unittest.main()
