"""lint_pack must report a missing skills directory without raising."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.lint import lint_pack  # noqa: E402

class LintMissingSkillsDirTests(unittest.TestCase):
    def test_missing_skills_directory_is_a_single_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = lint_pack(Path(tmp), check_index=False)
        self.assertEqual(len(report.issues), 1)
        issue = report.issues[0]
        self.assertEqual((issue.severity, issue.code, issue.subject), ("error", "missing-skills-dir", "skills"))
        self.assertEqual(report.skills, [])

if __name__ == "__main__":
    unittest.main()
