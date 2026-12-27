"""Boundary tests for keel.cli._truncate when the limit is 3 columns or less."""

from __future__ import annotations

import unittest

from keel.cli import _truncate


class TruncateSmallLimitTests(unittest.TestCase):
    def test_limit_shorter_than_marker_never_exceeds_limit(self) -> None:
        # text[: 2 - 3] sliced from the end ("abcde") and appended "..." for a
        # 9-character result when the caller asked for 2 columns.
        self.assertEqual(_truncate("abcdef", 2), "..")
        self.assertEqual(_truncate("abcdef", 1), ".")

    def test_limit_equal_to_marker_width(self) -> None:
        self.assertEqual(_truncate("abcdef", 3), "...")
        self.assertEqual(_truncate("abc", 3), "abc")

    def test_zero_and_negative_limits(self) -> None:
        self.assertEqual(_truncate("abcdef", 0), "")
        self.assertEqual(_truncate("abcdef", -5), "")

    def test_text_within_limit_is_unchanged(self) -> None:
        self.assertEqual(_truncate("ab", 2), "ab")
        self.assertEqual(_truncate("", 0), "")

    def test_normal_limit_still_marks_cut(self) -> None:
        self.assertEqual(_truncate("abcdefghij", 8), "abcde...")
        self.assertEqual(_truncate("abcdefghij", 10), "abcdefghij")


if __name__ == "__main__":
    unittest.main()
