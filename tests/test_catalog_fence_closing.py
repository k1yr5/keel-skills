"""Closing-fence rules for scan_headings must follow CommonMark boundaries."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import scan_headings  # noqa: E402


class FenceClosingTests(unittest.TestCase):
    def test_mismatched_or_prefixed_lines_do_not_close_a_fence(self) -> None:
        body = (
            "```text\n"
            "~~~\n"
            "``\n"
            "```not-a-closing-fence\n"
            "## Still Inside\n"
            "```   \n"
            "## Real Heading\n"
        )
        headings, _ = scan_headings(body, level=2)
        self.assertEqual([h.title for h in headings], ["Real Heading"])

    def test_longer_closing_fence_with_indentation_closes(self) -> None:
        body = (
            "  ~~~text\n"
            "## Inside One\n"
            "   ~~~~~\t\n"
            "## Real Heading\n"
            "~~~~\n"
            "## Not A Heading\n"
        )
        headings, _ = scan_headings(body, level=2)
        self.assertEqual([h.title for h in headings], ["Real Heading"])


if __name__ == "__main__":
    unittest.main()
