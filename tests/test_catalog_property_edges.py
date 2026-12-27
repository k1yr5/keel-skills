"""Property fallbacks for manually constructed Skill records."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import Skill  # noqa: E402
from keel.frontmatter import estimate_tokens  # noqa: E402


class SkillPropertyEdgeTests(unittest.TestCase):
    def test_non_list_tags_and_non_string_version_fall_back_to_defaults(self) -> None:
        skill = Skill(
            directory="sample",
            rel_path="skills/sample/SKILL.md",
            path=Path("skills/sample/SKILL.md"),
            raw="",
            frontmatter={"name": "sample", "tags": "debugging", "version": 2},
            body="Use the smallest change that solves the problem.\n",
            tokens=0,
        )
        self.assertEqual(skill.tags, [])
        self.assertEqual(skill.version, "")
        self.assertEqual(skill.body_tokens, estimate_tokens(skill.body))
        self.assertGreater(skill.body_tokens, 0)


if __name__ == "__main__":
    unittest.main()
