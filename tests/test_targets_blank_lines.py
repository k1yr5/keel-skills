"""Whitespace-only lines count as blank and are collapsed in exported prose."""

import unittest

from keel.targets import _collapse_blank_lines

class CollapseBlankLinesTests(unittest.TestCase):
    def test_whitespace_only_lines_collapse_like_empty_ones(self) -> None:
        text = "one\n   \n\t\n \ntwo"

        self.assertEqual(_collapse_blank_lines(text), "one\n\ntwo")

    def test_whitespace_only_lines_inside_fences_are_preserved(self) -> None:
        text = "before\n```\ncode\n   \n\nmore\n```\n   \nafter"

        self.assertEqual(
            _collapse_blank_lines(text),
            "before\n```\ncode\n   \n\nmore\n```\n\nafter",
        )

    def test_trailing_blank_run_collapses_to_one_newline(self) -> None:
        self.assertEqual(_collapse_blank_lines("one\n\n\n"), "one\n")
        self.assertEqual(_collapse_blank_lines("one\n   \n"), "one\n")

    def test_fence_with_trailing_info_text_does_not_close_block(self) -> None:
        text = "```\n\n``` not-a-close\n\n```"
        self.assertEqual(_collapse_blank_lines(text), text)

if __name__ == "__main__":
    unittest.main()
