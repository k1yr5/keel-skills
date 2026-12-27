"""Scaffolding reports a missing skills directory instead of creating one silently."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import KeelError  # noqa: E402
from keel.scaffold import scaffold_skill  # noqa: E402


class ScaffoldMissingDirTests(unittest.TestCase):
    def test_scaffold_skill_requires_existing_skills_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(KeelError, r"no skills/ directory found"):
                scaffold_skill(root, "sample-skill")
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
