"""A dry-run install must report destination conflicts, not claim it would write."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import KeelError  # noqa: E402
from keel.installer import install_skills  # noqa: E402

class DryRunPreflightTests(unittest.TestCase):
    def test_dry_run_rejects_destination_that_is_a_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            collision = dest / ".claude" / "skills" / "api-contract-guard" / "SKILL.md"
            collision.mkdir(parents=True)
            with self.assertRaisesRegex(KeelError, "destination is a directory"):
                install_skills(
                    REPO_ROOT,
                    ["api-contract-guard"],
                    "claude",
                    dest_root=dest,
                    dry_run=True,
                )

if __name__ == "__main__":
    unittest.main()
