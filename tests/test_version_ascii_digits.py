"""Semantic versions may only use ASCII digits."""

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
version: "{version}"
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

Task: review a small change. Without this skill the sample fails; with it the sample passes.
'''


class VersionAsciiDigitsTests(unittest.TestCase):
    def _codes(self, version: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills" / "sample-skill").mkdir(parents=True)
            (root / "skills" / "sample-skill" / "SKILL.md").write_text(
                SKILL.format(version=version), encoding="utf-8"
            )
            return [issue.code for issue in lint_pack(root, check_index=False).issues]

    def test_unicode_digits_are_rejected_in_versions(self) -> None:
        codes = self._codes("\u0661.\u0660.\u0660")
        self.assertIn("version-format", codes)

    def test_ascii_semver_and_prerelease_still_pass(self) -> None:
        self.assertEqual(self._codes("1.0.0"), [])
        self.assertEqual(self._codes("1.2.3-rc.1+build.5"), [])


if __name__ == "__main__":
    unittest.main()
