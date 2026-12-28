"""Lint enforces the inclusive when_to_use length bounds (20-320 chars)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import (  # noqa: E402
    WHEN_TO_USE_MAX_LENGTH,
    WHEN_TO_USE_MIN_LENGTH,
)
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

WHEN_LINE = (
    'when_to_use: "Use when a test needs a minimal lint-clean skill in a temporary pack."'
)


def make_pack(tmp: Path, when_to_use: str) -> Path:
    pack = tmp / "pack"
    skill_dir = pack / "skills" / "sample-skill"
    skill_dir.mkdir(parents=True)
    text = VALID_SKILL.replace(WHEN_LINE, f'when_to_use: "{when_to_use}"')
    (skill_dir / "SKILL.md").write_text(text, encoding="utf-8", newline="\n")
    return pack


class LintWhenToUseLengthTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def test_bounds_are_inclusive(self) -> None:
        for length in (WHEN_TO_USE_MIN_LENGTH, WHEN_TO_USE_MAX_LENGTH):
            with self.subTest(length=length):
                pack = make_pack(self.tmp / str(length), "x" * length)
                report = lint_pack(pack, check_index=False)
                self.assertEqual([i.format() for i in report.issues], [])
                self.assertTrue(report.ok)

    def test_too_short_when_to_use_is_reported(self) -> None:
        length = WHEN_TO_USE_MIN_LENGTH - 1
        report = lint_pack(make_pack(self.tmp, "x" * length), check_index=False)
        self.assertFalse(report.ok)
        self.assertEqual([i.code for i in report.issues], ["when-to-use-length"])
        issue = report.issues[0]
        self.assertEqual(issue.severity, "error")
        self.assertEqual(issue.subject, "sample-skill")
        self.assertIn(f"when_to_use is {length} chars", issue.message)
        self.assertIn(f"at least {WHEN_TO_USE_MIN_LENGTH}", issue.message)

    def test_too_long_when_to_use_is_reported(self) -> None:
        length = WHEN_TO_USE_MAX_LENGTH + 1
        report = lint_pack(make_pack(self.tmp, "x" * length), check_index=False)
        self.assertFalse(report.ok)
        self.assertEqual([i.code for i in report.issues], ["when-to-use-length"])
        issue = report.issues[0]
        self.assertEqual(issue.severity, "error")
        self.assertEqual(issue.subject, "sample-skill")
        self.assertIn(f"when_to_use is {length} chars", issue.message)
        self.assertIn(f"at most {WHEN_TO_USE_MAX_LENGTH}", issue.message)


if __name__ == "__main__":
    unittest.main()
