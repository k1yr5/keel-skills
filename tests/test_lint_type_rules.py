"""Lint type/shape rules for skill metadata and body: tags, version, empty body, duplicate sections."""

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

class LintTypeAndShapeRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def _codes(self, text: str) -> list[str]:
        pack = self.tmp / "pack"
        skill_dir = pack / "skills" / "sample-skill"
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(text, encoding="utf-8", newline="\n")
        report = lint_pack(pack, check_index=False)
        return [issue.code for issue in report.issues]

    def _replace(self, old: str, new: str) -> str:
        self.assertIn(old, VALID_SKILL)
        return VALID_SKILL.replace(old, new)

    def test_fixture_pack_is_clean(self) -> None:
        self.assertEqual(self._codes(VALID_SKILL), [])

    def test_scalar_tags_field_is_reported_as_tags_type(self) -> None:
        text = self._replace("tags: [sample, testing]", "tags: sample")
        self.assertEqual(self._codes(text), ["tags-type"])

    def test_non_string_tag_item_is_reported_as_tag_type(self) -> None:
        text = self._replace("tags: [sample, testing]", "tags: [sample, 42]")
        self.assertEqual(self._codes(text), ["tag-type"])

    def test_unquoted_numeric_version_is_reported_as_version_type(self) -> None:
        text = self._replace('version: "1.0.0"', "version: 1")
        self.assertEqual(self._codes(text), ["version-type"])

    def test_repeated_required_section_is_reported_once_as_duplicate(self) -> None:
        text = VALID_SKILL + (
            "\n## The Rule\n\n"
            "Always keep the sample rule long enough to satisfy the forty character minimum.\n"
        )
        self.assertEqual(self._codes(text), ["duplicate-section"])

    def test_frontmatter_with_no_body_is_reported_as_empty_body(self) -> None:
        text = VALID_SKILL.split("# Sample Skill")[0]
        self.assertEqual(self._codes(text), ["empty-body"])

if __name__ == "__main__":
    unittest.main()
