"""Whitespace handling in keel.cli._truncate at ordinary limits."""

from __future__ import annotations

import unittest

from keel.cli import _truncate

class TruncateWhitespaceEdgeTests(unittest.TestCase):
    def test_prefix_trailing_space_is_stripped_before_the_marker(self) -> None:
        # The visible text loses the space just before the cut, so the result is
        # "abc..." rather than "abc ..." with a gap before the ellipsis.
        self.assertEqual(_truncate("abc   def", 7), "abc...")

    def test_only_whitespace_in_the_prefix_leaves_just_the_marker(self) -> None:
        self.assertEqual(_truncate("     abcdef", 7), "...")

    def test_whitespace_inside_the_kept_prefix_is_preserved(self) -> None:
        self.assertEqual(_truncate("ab cd efgh", 8), "ab cd...")

if __name__ == "__main__":
    unittest.main()
