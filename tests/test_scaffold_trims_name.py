"""Padded skill names are trimmed before validation and directory creation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from keel.catalog import KeelError
from keel.scaffold import scaffold_skill


class ScaffoldTrimsNameTests(unittest.TestCase):
    def test_padded_name_creates_trimmed_skill_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            skill_path, count = scaffold_skill(root, "  padded-skill  ")
            self.assertEqual(skill_path, root / "skills" / "padded-skill" / "SKILL.md")
            self.assertEqual(count, 1)
            self.assertIn("name: padded-skill", skill_path.read_text(encoding="utf-8"))
            self.assertEqual(
                [path.name for path in (root / "skills").iterdir()], ["padded-skill"]
            )

    def test_padded_reserved_name_is_still_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            with self.assertRaisesRegex(KeelError, r"reserved"):
                scaffold_skill(root, "  con  ")
            self.assertEqual(list((root / "skills").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
