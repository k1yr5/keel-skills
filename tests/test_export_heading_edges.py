"""Heading edge cases when export demotes skill bodies for a bundle."""

from __future__ import annotations

import unittest

from keel.targets import _transform_body


class TransformBodyHeadingEdgeTests(unittest.TestCase):
    def test_only_the_first_heading_one_is_dropped(self) -> None:
        body = "# Title\n\nIntro.\n\n# Second Title\n\nText.\n"
        self.assertEqual(
            _transform_body(body),
            "Intro.\n\n## Second Title\n\nText.",
        )

    def test_heading_one_inside_code_fence_is_kept_and_does_not_use_the_drop(self) -> None:
        body = "```bash\n# a shell comment\n```\n\n# Real Title\n\n## Details\n"
        self.assertEqual(
            _transform_body(body),
            # Dropping the first H1 outside the fence leaves the blank lines
            # that surrounded it; render_export collapses them afterwards.
            "```bash\n# a shell comment\n```\n\n\n### Details",
        )

    def test_seven_hashes_and_hash_without_space_are_not_headings(self) -> None:
        body = "####### Seven\n\n#hashtag\n\n## Real\n"
        self.assertEqual(
            _transform_body(body),
            "####### Seven\n\n#hashtag\n\n### Real",
        )

    def test_heading_six_stays_heading_six(self) -> None:
        body = "# Title\n\n###### Deepest\n"
        self.assertEqual(_transform_body(body), "###### Deepest")

    def test_empty_atx_headings_are_dropped_or_demoted(self) -> None:
        body = "#\n\nIntro.\n\n##\n\n###   \n\n######\n"
        self.assertEqual(
            _transform_body(body),
            "Intro.\n\n###\n\n####   \n\n######",
        )


if __name__ == "__main__":
    unittest.main()
