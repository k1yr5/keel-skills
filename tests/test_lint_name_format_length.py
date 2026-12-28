"""Lint flags malformed and too-short skill names with dedicated codes."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.lint import lint_pack  # noqa: E402

TEMPLATE = """---
name: {name}
description: "A valid sample description for lint testing."
when_to_use: "Use when checking malformed skill names in a temporary pack."
tags: [sample]
version: "1.0.0"
---

# Sample
"""

class LintNameRuleTests(unittest.TestCase):
    def _codes(self, directory: str, name: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp)
            skill_dir = pack / "skills" / directory
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                TEMPLATE.format(name=name), encoding="utf-8", newline="\n"
            )
            return [issue.code for issue in lint_pack(pack, check_index=False).issues]

    def test_uppercase_and_underscore_name_reports_name_format(self) -> None:
        self.assertIn("name-format", self._codes("Bad_Name", "Bad_Name"))

    def test_one_character_name_reports_name_length(self) -> None:
        self.assertIn("name-length", self._codes("a", "a"))

if __name__ == "__main__":
    unittest.main()
