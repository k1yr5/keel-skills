"""A failed scaffold leaves the pack untouched when skills.json cannot rebuild."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import KeelError  # noqa: E402
from keel.scaffold import scaffold_skill, scaffold_text  # noqa: E402

class ScaffoldRollbackTests(unittest.TestCase):
    def test_failed_index_rebuild_removes_starter_and_keeps_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skills_dir = root / "skills"
            skills_dir.mkdir()
            first = skills_dir / "existing-skill"
            first.mkdir()
            (first / "SKILL.md").write_text(
                scaffold_text("existing-skill"), encoding="utf-8", newline="\n"
            )
            stray = skills_dir / "notes.txt"
            stray.write_text("keep me\n", encoding="utf-8", newline="\n")
            before = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))

            with self.assertRaisesRegex(KeelError, r"unexpected file in skills/: notes\.txt"):
                scaffold_skill(root, "new-skill")

            self.assertFalse((skills_dir / "new-skill").exists())
            self.assertEqual(stray.read_text(encoding="utf-8"), "keep me\n")
            after = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
            self.assertEqual(after, before)
            self.assertFalse((root / "skills.json").exists())

    def test_overwrite_refusal_leaves_existing_skill_bytes_alone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skills_dir = root / "skills"
            skills_dir.mkdir()
            target = skills_dir / "keep-me"
            target.mkdir()
            original = scaffold_text("keep-me") + "\nCustom tail\n"
            (target / "SKILL.md").write_text(original, encoding="utf-8", newline="\n")

            with self.assertRaisesRegex(KeelError, r"already exists"):
                scaffold_skill(root, "  keep-me  ")

            self.assertEqual(
                (target / "SKILL.md").read_text(encoding="utf-8"), original
            )
            self.assertEqual([p.name for p in skills_dir.iterdir()], ["keep-me"])

if __name__ == "__main__":
    unittest.main()
