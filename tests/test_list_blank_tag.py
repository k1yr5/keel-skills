"""A blank --tag filter must not silently list every skill."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

class BlankTagFilterTests(unittest.TestCase):
    def test_whitespace_only_tag_filters_out_every_skill(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "keel", "--root", str(REPO_ROOT), "list", "--tag", "   "],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("No skills tagged ''", proc.stdout)
        self.assertNotIn("api-contract-guard", proc.stdout)

if __name__ == "__main__":
    unittest.main()
