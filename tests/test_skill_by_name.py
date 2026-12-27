"""Lookup behavior of skill_by_name: exact match, close-match hint, and miss."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import KeelError, Skill, skill_by_name  # noqa: E402

def _skill(name: str) -> Skill:
    return Skill(
        directory=name,
        rel_path=f"skills/{name}/SKILL.md",
        path=Path(f"skills/{name}/SKILL.md"),
        raw="",
        frontmatter={"name": name},
        body="",
        tokens=0,
    )

class SkillByNameTests(unittest.TestCase):
    def test_exact_name_returns_that_skill(self) -> None:
        skills = [_skill("alpha-rule"), _skill("beta-rule")]
        found = skill_by_name(skills, "beta-rule")
        self.assertIs(found, skills[1])

    def test_near_miss_suggests_close_skill_names(self) -> None:
        skills = [_skill("review-my-code"), _skill("test-before-claim")]
        with self.assertRaises(KeelError) as ctx:
            skill_by_name(skills, "review-my-cod")
            
        message = str(ctx.exception)
        self.assertIn("unknown skill 'review-my-cod'.", message)
        self.assertIn("Did you mean: review-my-code?", message)
        self.assertIn("Run 'keel list'", message)

    def test_unrelated_miss_has_no_did_you_mean_hint(self) -> None:
        skills = [_skill("alpha-rule"), _skill("beta-rule")]
        with self.assertRaises(KeelError) as ctx:
            skill_by_name(skills, "zzzzzzzz")
        message = str(ctx.exception)
        self.assertIn("unknown skill 'zzzzzzzz'.", message)
        self.assertNotIn("Did you mean", message)
        self.assertIn("Run 'keel list'", message)

    def test_empty_pack_reports_plain_unknown_skill(self) -> None:
        with self.assertRaises(KeelError) as ctx:
            skill_by_name([], "anything")
        message = str(ctx.exception)
        self.assertIn("unknown skill 'anything'.", message)
        self.assertNotIn("Did you mean", message)

if __name__ == "__main__":
    unittest.main()
