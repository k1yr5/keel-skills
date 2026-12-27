"""Four-space-indented backticks are code blocks, not fences, during linting."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import scan_headings  # noqa: E402
from keel.lint import lint_pack  # noqa: E402

VALID_SKILL = """---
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

The example below is indented so it is not a fence.

    ```text
not a real fence
    ```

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
"""


class IndentedFenceTests(unittest.TestCase):
    def test_scan_headings_keeps_headings_after_indented_backticks(self) -> None:
        body = "    ```text\n## Real Heading\n\n## Another\n"
        headings, lines = scan_headings(body, level=2)
        self.assertEqual([h.title for h in headings], ["Real Heading", "Another"])
        self.assertEqual(lines[0], "    ```text")

    def test_lint_ignores_indented_fence_and_checks_following_steps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / "pack"
            skill_dir = pack / "skills" / "sample-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                VALID_SKILL, encoding="utf-8", newline="\n"
            )
            report = lint_pack(pack, check_index=False)
            self.assertTrue(report.ok, [i.format() for i in report.errors])
            self.assertEqual([i.format() for i in report.issues], [])


if __name__ == "__main__":
    unittest.main()
