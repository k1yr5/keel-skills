"""Lint must not treat a line-leading inline code span (```cmd```) as a fence.

CommonMark forbids backticks in a backtick fence's info string, so a line such
as ```keel lint``` is an inline code span, not an opener. The exporter already
handles this in keel.targets._code_fence; lint's own fence scanner used to
treat it as an opener, so every checklist item or numbered step below it was
silently ignored and the skill failed lint with a false error.
"""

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


def make_pack(tmp: Path, text: str) -> Path:
    pack = tmp / "pack"
    skill_dir = pack / "skills" / "sample-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(text, encoding="utf-8", newline="\n")
    return pack


class LintInlineFenceSpanTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def test_inline_code_span_line_does_not_hide_following_checkboxes(self) -> None:
        text = VALID_SKILL.replace(
            "- [ ] The first checklist item can be verified.",
            "```keel lint``` must pass before every commit.\n\n"
            "- [ ] The first checklist item can be verified.",
        )
        report = lint_pack(make_pack(self.tmp, text), check_index=False)
        self.assertEqual([i.format() for i in report.issues], [])
        self.assertTrue(report.ok)

    def test_inline_code_span_line_does_not_hide_following_steps(self) -> None:
        text = VALID_SKILL.replace(
            "3. Third step of the sample procedure.",
            "```keel new my-skill``` is the starting point.\n"
            "3. Third step of the sample procedure.",
        )
        report = lint_pack(make_pack(self.tmp, text), check_index=False)
        self.assertEqual([i.format() for i in report.issues], [])

    def test_real_backtick_fence_still_hides_checkboxes(self) -> None:
        text = VALID_SKILL.replace(
            "- [ ] The first checklist item can be verified.\n"
            "- [ ] The second checklist item can be verified.\n"
            "- [ ] The third checklist item can be verified.\n"
            "- [ ] The fourth checklist item can be verified.",
            "```text\n- [ ] not a real checkbox in a fence\n```",
        )
        report = lint_pack(make_pack(self.tmp, text), check_index=False)
        self.assertEqual([i.code for i in report.issues], ["checklist-items"])


if __name__ == "__main__":
    unittest.main()
