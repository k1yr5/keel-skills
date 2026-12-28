"""Fence closing edge cases in export heading demotion and blank-line collapsing."""

from __future__ import annotations

import unittest

from keel.targets import _collapse_blank_lines, _transform_body


class FenceEdgeCaseTests(unittest.TestCase):
    def test_tilde_fence_keeps_headings_and_blank_lines_until_closed(self) -> None:
        body = "# Title\n\n~~~python\n# comment\n\n\n# still code\n~~~~\n\n## Next\n"
        self.assertEqual(
            _transform_body(body),
            "~~~python\n# comment\n\n\n# still code\n~~~~\n\n### Next",
        )

    def test_shorter_and_differently_marked_fences_do_not_close_block(self) -> None:
        text = "~~~\n\n```\n\n~~~ still-open\n\n~~~~\n\n\nAfter"
        self.assertEqual(
            _collapse_blank_lines(text),
            "~~~\n\n```\n\n~~~ still-open\n\n~~~~\n\nAfter",
        )

    def test_short_backtick_fence_does_not_close_longer_one(self) -> None:
        text = "````\n\n```\n\n`````\n\n\nAfter"
        self.assertEqual(_collapse_blank_lines(text), "````\n\n```\n\n`````\n\nAfter")

    def test_indented_fence_close_is_recognized_up_to_three_spaces(self) -> None:
        text = "```\n\n   ```\n\n\nAfter"
        self.assertEqual(_collapse_blank_lines(text), "```\n\n   ```\n\nAfter")

    def test_four_space_indented_close_does_not_end_the_fence(self) -> None:
        text = "```\n\n    ```\n\nInside\n```\n\n\nAfter"
        self.assertEqual(
            _collapse_blank_lines(text),
            "```\n\n    ```\n\nInside\n```\n\nAfter",
        )


if __name__ == "__main__":
    unittest.main()
