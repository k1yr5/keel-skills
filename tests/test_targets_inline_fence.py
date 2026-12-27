"""Export helpers must not mistake inline triple-backtick spans for fences."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.targets import _collapse_blank_lines, _transform_body  # noqa: E402


class InlineBacktickExportTests(unittest.TestCase):
    def test_inline_code_span_does_not_disable_heading_demotion(self) -> None:
        body = (
            "# Sample\n\n"
            "```inline```\n\n"
            "## The Rule\n\n"
            "Rule text.\n"
        )
        transformed = _transform_body(body)
        self.assertNotIn("# Sample", transformed)
        self.assertIn("### The Rule", transformed)
        self.assertIn("```inline```", transformed)

    def test_blank_lines_after_inline_code_span_are_still_collapsed(self) -> None:
        text = "```inline```\n\n\n\nOther prose.\n"
        self.assertEqual(_collapse_blank_lines(text), "```inline```\n\nOther prose.\n")


if __name__ == "__main__":
    unittest.main()
