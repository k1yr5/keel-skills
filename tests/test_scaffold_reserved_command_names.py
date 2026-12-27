"""Reserved CLI/command names are rejected by the scaffolder on every platform."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from keel.catalog import KeelError
from keel.scaffold import scaffold_skill

COMMAND_NAMES = (
    "all",
    "new",
    "list",
    "show",
    "install",
    "lint",
    "stats",
    "export",
    "index",
)

class ScaffoldReservedCommandNamesTests(unittest.TestCase):
    def test_command_names_are_rejected_and_leave_no_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            for name in COMMAND_NAMES:
                with self.subTest(name=name):
                    with self.assertRaisesRegex(KeelError, r"is reserved"):
                        scaffold_skill(root, name)
            self.assertEqual(list((root / "skills").iterdir()), [])

    def test_reserved_name_with_padding_is_still_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            with self.assertRaisesRegex(KeelError, r"is reserved"):
                scaffold_skill(root, "  stats\t")
            self.assertEqual(list((root / "skills").iterdir()), [])

    def test_similar_but_non_reserved_names_still_scaffold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            for name in ("stats-report", "listing", "new-skill"):
                with self.subTest(name=name):
                    path, count = scaffold_skill(root, name)
                    self.assertEqual(path.parent.name, name)
                    self.assertEqual(count, len(list((root / "skills").iterdir())))

if __name__ == "__main__":
    unittest.main()
