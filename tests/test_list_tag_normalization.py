"""`keel list --tag` trims whitespace and folds case before matching tags."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from keel.cli import main
from keel.scaffold import scaffold_skill

SKILL_TEMPLATE = """---
name: {name}
description: "Starter skill for {name}: replace this line with what the skill enforces and when an agent should load it."
when_to_use: "Replace with concrete triggers: task types, files, risk signals, or phrases that mean this skill applies."
tags: [{tag}]
version: 0.1.0
---

# {name}

Body.
"""


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class ListTagNormalizationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "skills").mkdir()
        scaffold_skill(self.root, "debug-helper")
        scaffold_skill(self.root, "other-helper")
        target = self.root / "skills" / "debug-helper" / "SKILL.md"
        text = target.read_text(encoding="utf-8")
        target.write_text(
            text.replace("tags: [draft]", "tags: [debug, testing]"),
            encoding="utf-8",
            newline="\n",
        )

    def test_uppercase_and_padded_tag_matches_in_table_output(self) -> None:
        code, out, err = _run(["--root", str(self.root), "list", "--tag", "  DeBuG \t"])
        self.assertEqual(code, 0, err)
        self.assertIn("debug-helper", out)
        self.assertNotIn("other-helper", out)
        self.assertIn("1 skill(s) tagged 'debug'", out)

    def test_uppercase_tag_matches_in_json_output(self) -> None:
        code, out, err = _run(
            ["--root", str(self.root), "list", "--tag", "TESTING", "--json"]
        )
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual([item["name"] for item in payload], ["debug-helper"])

    def test_blank_tag_matches_nothing_and_is_reported_trimmed(self) -> None:
        code, out, err = _run(["--root", str(self.root), "list", "--tag", "   "])
        self.assertEqual(code, 0, err)
        self.assertIn("No skills tagged ''", out)


if __name__ == "__main__":
    unittest.main()
