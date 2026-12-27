"""Inline triple-backtick code spans must not open Markdown fences."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import scan_headings  # noqa: E402


class InlineBacktickFenceTests(unittest.TestCase):
    def test_inline_triple_backtick_line_does_not_hide_later_headings(self) -> None:
        body = (
            "```inline```\n"
            "## The Rule\n"
            "Rule text.\n"
            "## Procedure\n"
            "Steps.\n"
        )
        headings, _ = scan_headings(body, level=2)
        self.assertEqual([h.title for h in headings], ["The Rule", "Procedure"])

    def test_real_fence_and_tilde_info_string_still_hide_headings(self) -> None:
        body = (
            "~~~info~with~tildes\n"
            "## Hidden Tilde\n"
            "~~~\n"
            "```text\n"
            "## Hidden Backtick\n"
            "```\n"
            "## Visible\n"
        )
        headings, _ = scan_headings(body, level=2)
        self.assertEqual([h.title for h in headings], ["Visible"])


if __name__ == "__main__":
    unittest.main()
