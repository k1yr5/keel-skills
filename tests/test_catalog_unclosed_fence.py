"""An unclosed code fence hides every heading after it, to the end of the body."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import extract_sections, scan_headings  # noqa: E402


class UnclosedFenceTests(unittest.TestCase):
    def test_unclosed_backtick_fence_hides_later_headings(self) -> None:
        body = (
            "## The Rule\n"
            "Rule text.\n"
            "```\n"
            "## Not A Section\n"
            "still inside the fence\n"
        )
        headings, _ = scan_headings(body, level=2)
        self.assertEqual([h.title for h in headings], ["The Rule"])

    def test_unclosed_tilde_fence_hides_all_following_sections(self) -> None:
        body = (
            "## The Rule\n"
            "Rule text.\n"
            "~~~\n"
            "## Procedure\n"
            "## Checklist\n"
        )
        sections, order, duplicates = extract_sections(body)
        self.assertEqual(order, ["The Rule"])
        self.assertEqual(duplicates, [])
        # The fence and everything after it stay part of the last section's
        # content instead of being dropped silently.
        self.assertEqual(sections["The Rule"], "Rule text.\n~~~\n## Procedure\n## Checklist")

    def test_fence_only_inside_a_section_does_not_hide_the_next_one(self) -> None:
        body = (
            "## The Rule\n"
            "```\n"
            "code\n"
            "```\n"
            "## Procedure\n"
            "Steps.\n"
        )
        headings, _ = scan_headings(body, level=2)
        self.assertEqual([h.title for h in headings], ["The Rule", "Procedure"])


if __name__ == "__main__":
    unittest.main()
