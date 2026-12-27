"""Frontmatter parsing must accept CR-only and CRLF files, with or without a BOM."""

from __future__ import annotations

import unittest

from keel.frontmatter import parse_frontmatter

class FrontmatterLineEndingTests(unittest.TestCase):
    def test_cr_only_file_parses_frontmatter_and_normalizes_body(self) -> None:
        text = "---\rname: x\rtags: [a, b]\r---\rbody line\rsecond\r"
        data, body = parse_frontmatter(text)
        self.assertEqual(data, {"name": "x", "tags": ["a", "b"]})
        self.assertEqual(body, "body line\nsecond\n")

    def test_crlf_without_trailing_newline_keeps_body_unterminated(self) -> None:
        data, body = parse_frontmatter("---\r\nname: x\r\n---\r\nbody")
        self.assertEqual(data, {"name": "x"})
        self.assertEqual(body, "body")

    def test_utf8_bom_with_cr_only_delimiters(self) -> None:
        data, body = parse_frontmatter("\ufeff---\rname: x\r---\r")
        self.assertEqual(data, {"name": "x"})
        self.assertEqual(body, "")

if __name__ == "__main__":
    unittest.main()
