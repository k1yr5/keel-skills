"""Scaffold accepts names at the length bounds and rejects just outside them."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from keel.catalog import NAME_MAX_LENGTH, NAME_MIN_LENGTH, KeelError
from keel.scaffold import scaffold_skill

class ScaffoldNameBoundTests(unittest.TestCase):
    def _scaffold(self, name: str) -> tuple[Path, int]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            path, count = scaffold_skill(root, name)
            self.assertEqual(path.read_text(encoding="utf-8").count(f"name: {name}\n"), 1)
            return path, count

    def test_names_at_the_min_and_max_length_are_accepted(self) -> None:
        shortest = "ab"
        longest = "a" * NAME_MAX_LENGTH
        self.assertEqual(len(shortest), NAME_MIN_LENGTH)
        path, count = self._scaffold(shortest)
        self.assertEqual(path.parent.name, shortest)
        self.assertEqual(count, 1)
        path, count = self._scaffold(longest)
        self.assertEqual(path.parent.name, longest)
        self.assertEqual(count, 1)

    def test_names_one_character_outside_the_bounds_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            for name in ("a", "a" * (NAME_MAX_LENGTH + 1)):
                expected = f"is {len(name)} characters; required {NAME_MIN_LENGTH}-{NAME_MAX_LENGTH} characters"
                with self.assertRaisesRegex(KeelError, expected):
                    scaffold_skill(root, name)
            self.assertEqual(list((root / "skills").iterdir()), [])

    def test_slug_shape_rules_reject_bad_hyphens_separators_and_case(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            for name in ("-ab", "ab-", "a--b", "a_b", "a.b", "a/b", "Upper"):
                with self.assertRaisesRegex(KeelError, "lowercase letters, digits, and single hyphens"):
                    scaffold_skill(root, name)
            self.assertEqual(list((root / "skills").iterdir()), [])

if __name__ == "__main__":
    unittest.main()
