"""Lint must treat only real newlines as line boundaries, not Unicode separators."""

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

class LintUnicodeLineSeparatorTests(unittest.TestCase):
    def test_unicode_separator_does_not_create_an_extra_numbered_step(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / "pack"
            skill_dir = pack / "skills" / "sample-skill"
            skill_dir.mkdir(parents=True)
            # U+2028 is content inside one Markdown line, not a line break, so
            # this Procedure has only two numbered steps (1. and 3.).
            text = VALID_SKILL.replace(
                "1. First step of the sample procedure.\n2. Second step of the sample procedure.",
                "1. First step of the sample procedure.\u20282. Second step of the sample procedure.",
            )
            (skill_dir / "SKILL.md").write_text(text, encoding="utf-8", newline="\n")
            report = lint_pack(pack, check_index=False)
            self.assertFalse(report.ok)
            self.assertEqual([issue.code for issue in report.issues], ["procedure-numbered"])
            self.assertIn("has 2 numbered step(s)", report.issues[0].message)

if __name__ == "__main__":
    unittest.main()
