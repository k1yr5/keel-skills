"""Indented code blocks must not open Markdown fences during export."""

import unittest
from pathlib import Path

from keel.catalog import Skill
from keel.targets import render_export


def make_skill(body: str) -> Skill:
    return Skill(
        directory="fence-indent",
        rel_path="skills/fence-indent/SKILL.md",
        path=Path("unused"),
        raw="unused",
        frontmatter={
            "name": "fence-indent",
            "description": "x" * 40,
            "when_to_use": "y" * 20,
            "tags": ["draft"],
            "version": "0.1.0",
        },
        body=body,
        tokens=1,
    )


class ExportFenceIndentationTests(unittest.TestCase):
    def test_four_space_indented_fence_does_not_hide_later_headings_or_blank_runs(self) -> None:
        # CommonMark treats four leading spaces as an indented code block, not
        # as an opening fence, so the heading after it must still be demoted.
        body = "Intro.\n\n    ```\n\n\n## Real heading\n\n\n\nAfter.\n"
        text = render_export([make_skill(body)], "claude")
        lines = text.splitlines()
        self.assertIn("    ```", lines)
        self.assertIn("### Real heading", lines)
        self.assertNotIn("## Real heading", lines)
        self.assertIn("    ```\n\n### Real heading\n\nAfter.\n", text)

    def test_tab_indented_fence_is_content_not_a_fence(self) -> None:
        body = "Intro.\n\n\t```\n\n## Still prose\n"
        lines = render_export([make_skill(body)], "claude").splitlines()
        self.assertIn("\t```", lines)
        self.assertIn("### Still prose", lines)
        self.assertNotIn("## Still prose", lines)


if __name__ == "__main__":
    unittest.main()
