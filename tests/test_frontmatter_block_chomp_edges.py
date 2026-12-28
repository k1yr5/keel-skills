"""Additional block-scalar edge cases for the dependency-free frontmatter parser."""

from __future__ import annotations

import unittest

from keel.frontmatter import parse_frontmatter


class BlockScalarChompAndIndentTests(unittest.TestCase):
    def test_folded_block_leading_blank_line_is_preserved(self) -> None:
        data, _ = parse_frontmatter("---\na: >\n\n  plain first\n---\n")
        self.assertEqual(data["a"], "\nplain first\n")

    def test_keep_chomp_preserves_trailing_blank_lines(self) -> None:
        data, _ = parse_frontmatter("---\na: |+\n  body\n\n\n---\n")
        self.assertEqual(data["a"], "body\n\n\n")

    def test_strip_chomp_removes_trailing_blank_lines(self) -> None:
        data, _ = parse_frontmatter("---\na: |-\n  body\n\n\n---\n")
        self.assertEqual(data["a"], "body")

    def test_chomp_indicator_may_be_followed_by_comment(self) -> None:
        data, _ = parse_frontmatter("---\na: |+ # keep trailing lines\n  body\n\n---\n")
        self.assertEqual(data["a"], "body\n\n")

    def test_crlf_block_scalar_content_is_normalized_to_lf(self) -> None:
        data, body = parse_frontmatter("---\r\na: |\r\n  one\r\n  two\r\n---\r\nbody\r\n")
        self.assertEqual(data["a"], "one\ntwo\n")
        self.assertEqual(body, "body\n")


if __name__ == "__main__":
    unittest.main()
