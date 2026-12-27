"""`keel export -o -` writes the bundle to stdout and never creates a file named '-'."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

class ExportStdoutDashTests(unittest.TestCase):
    def test_dash_output_stays_on_stdout_and_leaves_cwd_untouched(self) -> None:
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            part for part in (str(REPO_ROOT), env.get("PYTHONPATH", "")) if part
        )
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, "-m", "keel", "--root", str(REPO_ROOT), "export", "--target", "claude", "-o", "-"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("<!-- keel-skills:begin target=claude", proc.stdout)
            self.assertIn("# Keel Skills: bundled rules", proc.stdout)
            self.assertEqual(proc.stderr, "")
            self.assertEqual(list(Path(tmp).iterdir()), [])

if __name__ == "__main__":
    unittest.main()
