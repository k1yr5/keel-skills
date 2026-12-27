"""Stray unescaped quotes inside single-quoted scalars must be rejected."""

from __future__ import annotations

import unittest

from keel.frontmatter import FrontmatterError, parse_frontmatter

class SingleQuotedStrayQuoteTests(unittest.TestCase):
    def test_two_quoted_scalars_on_one_line_are_rejected(self) -> None:
        text = "---\ndescription: 'first' 'second'\n---\nbody\n"
        with self.assertRaises(FrontmatterError) as ctx:
            parse_frontmatter(text)
        self.assertIn("invalid single-quoted string", str(ctx.exception))

    def test_doubled_quote_still_unescapes(self) -> None:
        text = "---\ndescription: 'Don''t panic'\n---\nbody\n"
        data, _ = parse_frontmatter(text)
        self.assertEqual(data["description"], "Don't panic")

    def test_stray_quote_in_block_list_item_is_rejected(self) -> None:
        text = "---\ntags:\n  - 'a' 'b'\n---\nbody\n"
        with self.assertRaises(FrontmatterError):
            parse_frontmatter(text)

if __name__ == "__main__":
    unittest.main()
