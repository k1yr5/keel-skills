"""Tabs are content inside block scalars once the block's indentation is passed."""

from __future__ import annotations

import unittest

from keel.frontmatter import FrontmatterError, parse_frontmatter


class BlockScalarTabContentTests(unittest.TestCase):
    def test_literal_block_keeps_tab_after_the_indentation(self) -> None:
        data, _ = parse_frontmatter(
            "---\na: |\n  first\n  \tsecond\nb: 2\n---\n"
        )
        self.assertEqual(data["a"], "first\n\tsecond\n")
        # The key after the block still parses, so the tabbed line did not end it.
        self.assertEqual(data["b"], 2)

    def test_folded_block_keeps_tab_after_the_indentation(self) -> None:
        data, _ = parse_frontmatter("---\na: >\n  first\n  \tsecond\n---\n")
        self.assertEqual(data["a"], "first\n\tsecond\n")

    def test_tab_used_as_indentation_before_the_block_is_still_rejected(self) -> None:
        with self.assertRaisesRegex(FrontmatterError, "tabs cannot be used for indentation"):
            parse_frontmatter("---\na: |\n  first\n\tsecond\n---\n")


if __name__ == "__main__":
    unittest.main()
