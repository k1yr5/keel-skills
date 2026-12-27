"""Frontmatter may be closed by a YAML document-end marker (``...``)."""

from __future__ import annotations

import unittest

from keel.frontmatter import FrontmatterError, parse_frontmatter


class DocumentEndMarkerTests(unittest.TestCase):
    def test_three_dots_close_frontmatter_like_three_dashes(self) -> None:
        data, body = parse_frontmatter("---\nname: sample\n...\nbody line\n")
        self.assertEqual(data, {"name": "sample"})
        self.assertEqual(body, "body line\n")

    def test_document_end_marker_with_trailing_spaces_and_crlf(self) -> None:
        data, body = parse_frontmatter("---\r\nname: sample\r\n...  \r\nbody line\r\n")
        self.assertEqual(data, {"name": "sample"})
        self.assertEqual(body, "body line\n")

    def test_missing_closing_marker_still_raises(self) -> None:
        with self.assertRaisesRegex(FrontmatterError, "unterminated frontmatter"):
            parse_frontmatter("---\nname: sample\nbody line\n")


if __name__ == "__main__":
    unittest.main()
