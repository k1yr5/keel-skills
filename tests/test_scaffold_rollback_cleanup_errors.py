"""Rollback cleanup failures must not hide the original scaffold error."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import KeelError  # noqa: E402
from keel.scaffold import scaffold_skill, scaffold_text  # noqa: E402


class ScaffoldRollbackCleanupErrorTests(unittest.TestCase):
    def test_cleanup_oserror_keeps_original_index_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skills_dir = root / "skills"
            skills_dir.mkdir()
            existing = skills_dir / "existing-skill"
            existing.mkdir()
            (existing / "SKILL.md").write_text(
                scaffold_text("existing-skill"), encoding="utf-8", newline="\n"
            )
            stray = skills_dir / "notes.txt"
            stray.write_text("keep me\n", encoding="utf-8", newline="\n")

            with mock.patch.object(Path, "unlink", side_effect=OSError("unlink busy")), mock.patch.object(
                Path, "rmdir", side_effect=OSError("rmdir busy")
            ):
                with self.assertRaisesRegex(KeelError, r"unexpected file in skills/: notes\.txt"):
                    scaffold_skill(root, "new-skill")

            # The OS-level cleanup failures were swallowed; the real index
            # error survived instead of being replaced by a cleanup error.
            self.assertEqual(stray.read_text(encoding="utf-8"), "keep me\n")
            self.assertTrue((skills_dir / "new-skill").exists())


if __name__ == "__main__":
    unittest.main()
