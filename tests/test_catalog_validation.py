"""Cover validation errors in keel.catalog that the CLI tests do not reach."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import (  # noqa: E402
    KeelError,
    extract_sections,
    iter_skill_entries,
    load_catalog,
    load_skill_file,
)

def write_skill(root: Path, dirname: str, frontmatter: str) -> Path:
    skill_dir = root / "skills" / dirname
    skill_dir.mkdir(parents=True)
    path = skill_dir / "SKILL.md"
    path.write_text(f"---\n{frontmatter}\n---\n\n# Title\n\n## Section\n\nbody\n", encoding="utf-8")
    return path

class CatalogValidationTests(unittest.TestCase):
    def test_extract_sections_keeps_first_duplicate_and_reports_it(self) -> None:
        sections, order, duplicates = extract_sections(
            "## Rule\nfirst\n## Notes\nnote\n## Rule\nsecond\n"
        )
        self.assertEqual(sections, {"Rule": "first", "Notes": "note"})
        self.assertEqual(order, ["Rule", "Notes"])
        self.assertEqual(duplicates, ["Rule"])

    def test_load_skill_file_falls_back_when_path_is_outside_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
            path = write_skill(Path(tmp_a), "sample", "name: sample\ndescription: x")
            skill = load_skill_file(path, Path(tmp_b))
            self.assertEqual(skill.rel_path, path.as_posix())
            self.assertEqual(skill.directory, "sample")

    def test_load_skill_file_without_root_uses_file_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_skill(Path(tmp), "sample", "name: sample\ndescription: x")
            skill = load_skill_file(path)
            self.assertEqual(skill.rel_path, path.as_posix())
            self.assertEqual(skill.directory, "sample")

    def test_iter_skill_entries_returns_empty_without_skills_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(iter_skill_entries(Path(tmp)), [])

    def test_load_catalog_reports_missing_and_empty_skills_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(KeelError, r"no skills/ directory"):
                load_catalog(root)
            (root / "skills").mkdir()
            with self.assertRaisesRegex(KeelError, r"no skills found"):
                load_catalog(root)

    def test_load_catalog_rejects_bad_entries(self) -> None:
        cases = [
            ("unexpected file", lambda r: (r / "skills" / "notes.txt").write_text("x", encoding="utf-8"),
             "unexpected file in skills/"),
            ("missing file", lambda r: (r / "skills" / "empty").mkdir(parents=True),
             "has no SKILL.md"),
            ("missing name", lambda r: write_skill(r, "noname", "description: x"),
             "missing string 'name'"),
            ("invalid name", lambda r: write_skill(r, "bad_name", "name: Bad_Name\ndescription: x"),
             "invalid skill name"),
            ("mismatch", lambda r: write_skill(r, "good-dir", "name: other-name\ndescription: x"),
             "does not match directory"),
        ]
        for label, build, pattern in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "skills").mkdir()
                build(root)
                with self.assertRaisesRegex(KeelError, pattern):
                    load_catalog(root)

    def test_load_catalog_rejects_duplicate_names_before_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_skill(root, "first-dir", "name: shared\ndescription: x")
            write_skill(root, "second-dir", "name: shared\ndescription: x")
            with self.assertRaisesRegex(KeelError, "duplicate skill name 'shared'"):
                load_catalog(root)

if __name__ == "__main__":
    unittest.main()
