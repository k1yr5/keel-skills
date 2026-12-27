"""CLI error paths: unreadable index checks and failed lint/export reporting."""

from __future__ import annotations

import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import INDEX_FILENAME  # noqa: E402
from keel.cli import main  # noqa: E402


def run_cli(argv: list[object]) -> tuple[int, str, str]:
    """Run keel.cli.main in-process and capture output."""

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main([str(item) for item in argv])
    return code, out.getvalue(), err.getvalue()


class CliErrorPathTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.pack = self.tmp / "pack"
        shutil.copytree(REPO_ROOT / "skills", self.pack / "skills")
        shutil.copy2(REPO_ROOT / INDEX_FILENAME, self.pack / INDEX_FILENAME)

    def _break_one_skill(self) -> None:
        skill_file = self.pack / "skills" / "lazy-senior-dev" / "SKILL.md"
        text = skill_file.read_text(encoding="utf-8")
        updated = text.replace("\n## Checklist\n", "\n## Checklist Renamed\n", 1)
        self.assertNotEqual(updated, text)
        skill_file.write_text(updated, encoding="utf-8", newline="\n")

    def test_index_check_reports_missing_index(self) -> None:
        (self.pack / INDEX_FILENAME).unlink()
        code, out, err = run_cli(["--root", self.pack, "index", "--check"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertEqual(
            err,
            f"{INDEX_FILENAME} check failed: {INDEX_FILENAME} is missing\n",
        )

    def test_index_check_reports_malformed_and_non_object_index(self) -> None:
        for payload, message in (
            ("{not json", "is not valid JSON"),
            ("[]", "must contain a JSON object"),
        ):
            with self.subTest(payload=payload):
                (self.pack / INDEX_FILENAME).write_text(
                    payload, encoding="utf-8", newline="\n"
                )
                code, out, err = run_cli(["--root", self.pack, "index", "--check"])
                self.assertEqual(code, 1)
                self.assertEqual(out, "")
                self.assertTrue(
                    err.startswith(f"{INDEX_FILENAME} check failed: "), err
                )
                self.assertIn(message, err)
                self.assertNotIn("Traceback", err)

    def test_lint_failure_prints_issues_and_stale_index_note(self) -> None:
        self._break_one_skill()
        code, out, err = run_cli(["--root", self.pack, "lint"])
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        self.assertRegex(
            out,
            r"FAIL lazy-senior-dev\s+v1\.0\.0\s+\d+ tok\s+1 err\s+1 warn",
        )
        self.assertIn(
            "ERROR [missing-section] lazy-senior-dev: "
            "missing required section '## Checklist'",
            out,
        )
        self.assertIn(
            "WARNING [extra-section] lazy-senior-dev: "
            "extra section '## Checklist Renamed'",
            out,
        )
        self.assertIn("ERROR [index-stale] skills.json:", out)
        self.assertIn(
            "Lint failed: 2 error(s), 1 warning(s); 20 skill(s), ", out
        )
        self.assertIn("; skills.json stale", out)
        self.assertNotIn("Lint passed", out)

    def test_lint_failure_with_no_index_skips_stale_note(self) -> None:
        self._break_one_skill()
        code, out, err = run_cli(["--root", self.pack, "lint", "--no-index"])
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        self.assertIn("ERROR [missing-section] lazy-senior-dev", out)
        self.assertNotIn("index-stale", out)
        self.assertIn(
            "Lint failed: 1 error(s), 1 warning(s); 20 skill(s), ", out
        )
        self.assertTrue(out.rstrip("\n").endswith("; skills.json check skipped"))

    def test_export_oserror_is_reported_without_traceback(self) -> None:
        blocker = self.tmp / "blocker"
        blocker.write_text("not a directory", encoding="utf-8")
        code, out, err = run_cli(
            [
                "--root",
                REPO_ROOT,
                "export",
                "--target",
                "claude",
                "-o",
                blocker / "AGENTS.md",
            ]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("keel: error: "), err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
