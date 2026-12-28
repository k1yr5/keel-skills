"""Empty-pack and iterator inputs for keel.targets.render_export."""

from __future__ import annotations

import unittest

from keel.catalog import load_catalog
from keel.frontmatter import parse_frontmatter
from keel.targets import TARGET_NAMES, render_export

from tests.test_keel import REPO_ROOT


class ExportEmptyAndIterableTests(unittest.TestCase):
    def test_empty_bundle_is_well_formed_for_every_target(self) -> None:
        for target in TARGET_NAMES:
            with self.subTest(target=target):
                text = render_export([], target)
                if target == "cursor":
                    self.assertTrue(text.startswith("---\n"))
                else:
                    self.assertTrue(text.startswith("<!-- keel-skills:begin"))
                self.assertIn(f"target={target}", text)
                self.assertIn("skills=0 -->", text)
                self.assertTrue(text.rstrip("\n").endswith("<!-- keel-skills:end -->"))
                self.assertTrue(text.endswith("\n"))
                self.assertFalse(text.endswith("\n\n"))

    def test_empty_cursor_bundle_declares_zero_skills(self) -> None:
        data, body = parse_frontmatter(render_export([], "cursor"))
        self.assertIn("(0 skills)", data["description"])
        self.assertEqual(data["alwaysApply"], False)
        self.assertIn("skills=0 -->", body)

    def test_skill_iterator_matches_list_input(self) -> None:
        catalog = load_catalog(REPO_ROOT)
        expected = render_export(catalog, "claude")
        from_iterator = render_export((skill for skill in catalog), "claude")
        self.assertEqual(from_iterator, expected)


if __name__ == "__main__":
    unittest.main()
