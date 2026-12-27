"""Singular wording for packs that contain exactly one skill."""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import load_catalog  # noqa: E402
from keel.stats import compute_stats, format_stats_text  # noqa: E402
from keel.targets import render_export  # noqa: E402


def make_single_skill_pack(root: Path, name: str = "minimal-diff") -> None:
    shutil.copytree(REPO_ROOT / "skills" / name, root / "skills" / name)


class SingleSkillPluralizationTests(unittest.TestCase):
    def test_stats_header_uses_singular_skill_for_one_skill_pack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp)
            make_single_skill_pack(pack)
            stats = compute_stats(pack)
            self.assertEqual(stats.count, 1)
            text = format_stats_text(stats)
            self.assertIn("Keel stats: 1 skill |", text)
            self.assertNotIn("1 skills", text)

    def test_stats_header_still_uses_plural_for_two_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp)
            make_single_skill_pack(pack, "minimal-diff")
            make_single_skill_pack(pack, "commit-hygiene")
            stats = compute_stats(pack)
            self.assertEqual(stats.count, 2)
            self.assertIn("Keel stats: 2 skills |", format_stats_text(stats))

    def test_cursor_export_description_uses_singular_skill_for_one_skill_pack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp)
            make_single_skill_pack(pack)
            catalog = load_catalog(pack)
            text = render_export(catalog, "cursor")
            self.assertIn("(1 skill) that stop coding", text)
            self.assertNotIn("(1 skills)", text)
            self.assertIn("skills=1 -->", text)


if __name__ == "__main__":
    unittest.main()
