"""Lint reports non-string name, description, and when_to_use values cleanly."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.lint import lint_pack  # noqa: E402

VALID_SKILL = '''---
name: sample-skill
description: "Sample skill used to exercise lint rules without any unrelated findings."
when_to_use: "Use when a test needs a minimal lint-clean skill in a temporary pack."
tags: [sample, testing]
version: "1.0.0"
---

# Sample Skill

## The Rule

Always keep the sample rule long enough to satisfy the forty character minimum.

## Procedure

1. First step of the sample procedure.
2. Second step of the sample procedure.
3. Third step of the sample procedure.

## Anti-patterns

- Skipping the first concrete sample step.
- Writing vague advice that nobody can verify.
- Ignoring the checklist below.

## Checklist

- [ ] The first checklist item can be verified.
- [ ] The second checklist item can be verified.
- [ ] The third checklist item can be verified.
- [ ] The fourth checklist item can be verified.

## Example

Task: demonstrate the sample skill.
Without sample-skill: nothing is checked.
With sample-skill: every step is verified.
Verified by: running the unit test suite.
'''

class LintScalarTypeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pack = Path(self._tmp.name) / "pack"
        self.skill_dir = self.pack / "skills" / "sample-skill"
        self.skill_dir.mkdir(parents=True)

    def _codes(self, old: str, new: str) -> list[str]:
        self.assertIn(old, VALID_SKILL)
        (self.skill_dir / "SKILL.md").write_text(
            VALID_SKILL.replace(old, new), encoding="utf-8", newline="\n"
        )
        return [issue.code for issue in lint_pack(self.pack, check_index=False).issues]

    def test_numeric_name_is_reported_as_name_type(self) -> None:
        self.assertEqual(self._codes("name: sample-skill", "name: 123"), ["name-type"])

    def test_numeric_description_is_reported_as_description_type(self) -> None:
        self.assertEqual(
            self._codes(
                'description: "Sample skill used to exercise lint rules without any unrelated findings."',
                "description: 123",
            ),
            ["description-type"],
        )

    def test_list_when_to_use_is_reported_as_when_to_use_type(self) -> None:
        self.assertEqual(
            self._codes(
                'when_to_use: "Use when a test needs a minimal lint-clean skill in a temporary pack."',
                "when_to_use: [sample, testing]",
            ),
            ["when-to-use-type"],
        )

if __name__ == "__main__":
    unittest.main()
