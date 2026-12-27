"""Ordered-list step numbers must use ASCII digits."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from keel.lint import lint_pack

SKILL = '''---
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

{first}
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

Task: review a small change. Without this skill the sample fails; with it the sample passes.
'''


class LintNumberedAsciiTests(unittest.TestCase):
    def _codes(self, first: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills" / "sample-skill").mkdir(parents=True)
            (root / "skills" / "sample-skill" / "SKILL.md").write_text(
                SKILL.format(first=first), encoding="utf-8"
            )
            return [issue.code for issue in lint_pack(root, check_index=False).issues]

    def test_non_ascii_digit_is_not_counted_as_a_procedure_step(self) -> None:
        codes = self._codes("\u0661. First step of the sample procedure.")
        self.assertIn("procedure-numbered", codes)

    def test_ascii_numbered_steps_still_pass(self) -> None:
        self.assertEqual(self._codes("1. First step of the sample procedure."), [])


if __name__ == "__main__":
    unittest.main()
