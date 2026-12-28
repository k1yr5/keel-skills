"""Cursor frontmatter must stay valid YAML for tricky description text."""

from __future__ import annotations

import unittest
from pathlib import Path

from keel.catalog import Skill
from keel.frontmatter import parse_frontmatter
from keel.targets import render_skill


class CursorDescriptionEscapingTests(unittest.TestCase):
    def test_quotes_backslashes_unicode_and_newlines_round_trip(self) -> None:
        description = 'Say "hi" \u2014 \u68c0\u67e5\nnext \\ line'
        skill = Skill(
            directory="demo",
            rel_path="skills/demo/SKILL.md",
            path=Path("skills/demo/SKILL.md"),
            raw="",
            frontmatter={"description": description},
            body="\n# Title\n\nBody line\r\n",
            tokens=1,
        )

        rendered = render_skill(skill, "cursor")
        data, body = parse_frontmatter(rendered)

        self.assertEqual(data["description"], 'Say "hi" \u2014 \u68c0\u67e5 next \\ line')
        self.assertEqual(data["globs"], "")
        self.assertFalse(data["alwaysApply"])
        self.assertIn("\\u68c0\\u67e5", rendered.split("\n---\n", 1)[0])
        self.assertEqual(body, "\n# Title\n\nBody line\n")


if __name__ == "__main__":
    unittest.main()
