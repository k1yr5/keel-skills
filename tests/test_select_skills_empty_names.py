"""Edge cases for keel.installer._select_skills name handling."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from keel.catalog import KeelError, load_catalog
from keel.installer import _select_skills
from keel.scaffold import scaffold_skill


def _make_pack(root: Path) -> None:
    (root / "skills").mkdir()
    scaffold_skill(root, "alpha-skill")
    scaffold_skill(root, "beta-skill")


class SelectSkillsEdgeTests(unittest.TestCase):
    def test_duplicate_names_are_selected_once_in_request_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_pack(root)
            catalog = load_catalog(root)
            selected = _select_skills(
                catalog, ["beta-skill", "alpha-skill", "beta-skill"]
            )
            self.assertEqual([s.name for s in selected], ["beta-skill", "alpha-skill"])

    def test_all_combined_with_blank_argument_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_pack(root)
            catalog = load_catalog(root)
            for names in (["all", ""], ["", "all"], ["all", "alpha-skill", ""]):
                with self.subTest(names=names):
                    with self.assertRaisesRegex(KeelError, r"not both"):
                        _select_skills(catalog, names)

    def test_blank_only_request_names_no_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_pack(root)
            catalog = load_catalog(root)
            with self.assertRaisesRegex(KeelError, r"no skill name given"):
                _select_skills(catalog, ["", ""])

    def test_padded_name_is_rejected_not_trimmed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_pack(root)
            catalog = load_catalog(root)
            for name in (" alpha-skill", "alpha-skill "):
                with self.subTest(name=name):
                    with self.assertRaisesRegex(KeelError, r"invalid skill name"):
                        _select_skills(catalog, [name])


if __name__ == "__main__":
    unittest.main()
