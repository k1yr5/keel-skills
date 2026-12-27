"""normalize_text guarantees LF newlines and exactly one trailing newline."""

import unittest

from keel.targets import normalize_text

class NormalizeTextTests(unittest.TestCase):
    def test_mixed_line_endings_become_lf_with_single_trailing_newline(self) -> None:
        self.assertEqual(normalize_text("a\r\nb\rc"), "a\nb\nc\n")
        self.assertEqual(normalize_text("a\n\n\n"), "a\n")
        self.assertEqual(normalize_text("a\r\n\r\n"), "a\n")

    def test_empty_and_newline_only_input_is_idempotent(self) -> None:
        self.assertEqual(normalize_text(""), "\n")
        self.assertEqual(normalize_text("\n\n"), "\n")
        self.assertEqual(normalize_text(normalize_text("")), "\n")

if __name__ == "__main__":
    unittest.main()
