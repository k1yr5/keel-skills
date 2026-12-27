"""normalize_text must handle bare CR, missing and repeated trailing newlines."""

from __future__ import annotations

import unittest

from keel.targets import normalize_text

class NormalizeTextEdgeTests(unittest.TestCase):
    def test_bare_carriage_returns_become_lf(self) -> None:
        self.assertEqual(normalize_text("a\rb\rc"), "a\nb\nc\n")

    def test_missing_trailing_newline_is_added(self) -> None:
        self.assertEqual(normalize_text("line one"), "line one\n")

    def test_trailing_newline_run_collapses_to_exactly_one(self) -> None:
        self.assertEqual(normalize_text("body\n\n\n"), "body\n")
        self.assertEqual(normalize_text("body\r\n\r\n"), "body\n")

    def test_internal_blank_lines_are_preserved(self) -> None:
        self.assertEqual(normalize_text("a\r\n\r\nb\r\n"), "a\n\nb\n")

if __name__ == "__main__":
    unittest.main()
