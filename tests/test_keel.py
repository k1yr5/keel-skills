"""Stdlib unittest suite for Keel Skills.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import (  # noqa: E402
    INDEX_FILENAME,
    REQUIRED_FRONTMATTER,
    REQUIRED_SECTIONS,
    build_index,
    find_pack_root,
    load_catalog,
    read_index,
    scan_headings,
)
from keel.cli import main  # noqa: E402
from keel.frontmatter import FrontmatterError, estimate_tokens, parse_frontmatter  # noqa: E402
from keel.installer import install_skills  # noqa: E402
from keel.lint import lint_pack  # noqa: E402
from keel.scaffold import scaffold_skill, scaffold_text  # noqa: E402
from keel.stats import compute_stats  # noqa: E402
from keel.targets import TARGET_NAMES, render_export, render_skill  # noqa: E402

EXPECTED_SKILLS = [
    "api-contract-guard",
    "code-review-checklist",
    "commit-hygiene",
    "context-budget",
    "debugger-loop",
    "dependency-skeptic",
    "doc-writer",
    "error-handling-real",
    "lazy-senior-dev",
    "migration-safe",
    "minimal-diff",
    "no-unrequested-abstraction",
    "perf-profile-first",
    "plan-then-build",
    "read-before-write",
    "refactor-without-breaking",
    "root-cause-first",
    "security-review",
    "ship-checklist",
    "test-before-claim",
]


def run_cli(argv: list[object]) -> tuple[int, str, str]:
    """Run keel.cli.main in-process and capture output."""

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main([str(item) for item in argv])
    return code, out.getvalue(), err.getvalue()


def copy_pack(parent: Path) -> Path:
    """Create a disposable copy of skills/ and skills.json under ``parent``."""

    pack = parent / "pack"
    shutil.copytree(REPO_ROOT / "skills", pack / "skills")
    shutil.copy2(REPO_ROOT / INDEX_FILENAME, pack / INDEX_FILENAME)
    return pack


def issue_codes(report) -> set[str]:
    return {issue.code for issue in report.issues}


class FrontmatterTests(unittest.TestCase):
    def test_parses_supported_yaml_subset(self) -> None:
        text = (
            "---\n"
            "name: sample-skill\n"
            'description: "Does a thing: with colon, \'quotes\', and #hash"\n'
            "when_to_use: 'It''s needed when parsing'\n"
            'tags: [alpha, "beta, gamma", delta]\n'
            "version: 1.2.3\n"
            "enabled: true\n"
            "count: 3  # inline comment\n"
            "empty:\n"
            "literal: |\n"
            "  line one\n"
            "  line two\n"
            "folded: >-\n"
            "  first line\n"
            "  second line\n"
            "---\n"
            "\n"
            "# Title\n"
            "\n"
            "Body line.\n"
        )
        data, body = parse_frontmatter(text)
        self.assertEqual(data["name"], "sample-skill")
        self.assertEqual(
            data["description"], "Does a thing: with colon, 'quotes', and #hash"
        )
        self.assertEqual(data["when_to_use"], "It's needed when parsing")
        self.assertEqual(data["tags"], ["alpha", "beta, gamma", "delta"])
        self.assertEqual(data["version"], "1.2.3")
        self.assertIs(data["enabled"], True)
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["empty"], "")
        self.assertEqual(data["literal"], "line one\nline two\n")
        self.assertEqual(data["folded"], "first line second line")
        self.assertEqual(body, "\n# Title\n\nBody line.\n")

    def test_parses_block_list_and_crlf(self) -> None:
        text = "---\r\nname: block-list\r\ntags:\r\n  - one\r\n  - two\r\n---\r\nBody\r\n"
        data, body = parse_frontmatter(text)
        self.assertEqual(data["tags"], ["one", "two"])
        self.assertIn("Body", body)

    def test_frontmatter_errors_are_explicit(self) -> None:
        cases = {
            "missing": "# no frontmatter\n",
            "unterminated": "---\nname: x\nbody\n",
            "duplicate key": "---\nname: x\nname: y\n---\n",
            "bad line": "---\nname: x\nnot a key value line\n---\n",
            "flow mapping": "---\ntags: {a: 1}\n---\n",
            "unterminated quote": '---\nname: "oops\n---\n',
            "bad indentation": "---\n  orphan: value\n---\n",
        }
        for label, text in cases.items():
            with self.subTest(label=label):
                with self.assertRaises(FrontmatterError):
                    parse_frontmatter(text)

    def test_token_estimator(self) -> None:
        self.assertEqual(estimate_tokens(""), 0)
        self.assertEqual(estimate_tokens("a"), 1)
        self.assertEqual(estimate_tokens("abcd"), 1)
        self.assertEqual(estimate_tokens("abcde"), 2)
        self.assertEqual(estimate_tokens("a" * 8), 2)
        self.assertEqual(estimate_tokens("a" * 9), 3)


class PackQualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = load_catalog(REPO_ROOT)
        cls.report = lint_pack(REPO_ROOT)

    def test_pack_contains_exactly_the_required_20_skills(self) -> None:
        names = [skill.name for skill in self.catalog]
        self.assertEqual(names, EXPECTED_SKILLS)
        self.assertEqual(len(set(names)), 20)

    def test_pack_lints_clean_with_index_in_sync(self) -> None:
        self.assertTrue(self.report.ok, [issue.format() for issue in self.report.errors])
        self.assertEqual(self.report.warnings, [])
        self.assertEqual(len(self.report.skills), 20)
        self.assertTrue(self.report.index_checked)
        self.assertTrue(self.report.index_ok)
        self.assertEqual(self.report.total_tokens, sum(s.tokens for s in self.catalog))

    def test_every_skill_has_required_frontmatter_and_sections(self) -> None:
        for skill in self.catalog:
            with self.subTest(skill=skill.name):
                for field in REQUIRED_FRONTMATTER:
                    self.assertIn(field, skill.frontmatter)
                self.assertGreaterEqual(len(skill.description), 40)
                self.assertLessEqual(len(skill.description), 240)
                self.assertTrue(skill.when_to_use)
                self.assertTrue(skill.tags)
                headings, _ = scan_headings(skill.body, level=2)
                self.assertEqual([h.title for h in headings], list(REQUIRED_SECTIONS))

    def test_skills_json_matches_generated_index(self) -> None:
        existing, error = read_index(REPO_ROOT)
        self.assertIsNone(error)
        self.assertEqual(existing, build_index(self.catalog))
        self.assertEqual(existing["count"], 20)
        self.assertEqual(existing["generator"], "keel")
        self.assertEqual(existing["total_tokens"], sum(s.tokens for s in self.catalog))
        self.assertEqual(
            [entry["name"] for entry in existing["skills"]], EXPECTED_SKILLS
        )

    def test_find_pack_root_explicit_and_auto(self) -> None:
        self.assertEqual(find_pack_root(REPO_ROOT), REPO_ROOT.resolve())
        self.assertEqual(find_pack_root(), REPO_ROOT.resolve())

    def test_checked_in_examples_match_cli_export(self) -> None:
        examples = REPO_ROOT / "examples"
        mapping = {
            examples / "AGENTS.md": "codex",
            examples / "CLAUDE.md": "claude",
            examples / "GEMINI.md": "gemini",
            examples / "cursor" / "keel-skills.mdc": "cursor",
            examples / "opencode" / "AGENTS.md": "opencode",
        }
        for path, target in mapping.items():
            with self.subTest(path=path.name, target=target):
                self.assertTrue(path.is_file(), f"missing example export: {path}")
                self.assertEqual(
                    path.read_text(encoding="utf-8"), render_export(self.catalog, target)
                )


class LintFailureTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.pack = copy_pack(self.tmp)
        self.skill_path = self.pack / "skills" / "lazy-senior-dev" / "SKILL.md"

    def replace_in_skill(self, old: str, new: str) -> None:
        text = self.skill_path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.skill_path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")

    def test_valid_copy_passes(self) -> None:
        report = lint_pack(self.pack)
        self.assertTrue(report.ok)
        self.assertTrue(report.index_ok)

    def test_missing_frontmatter_field(self) -> None:
        self.replace_in_skill("version: 1.0.0\n", "")
        report = lint_pack(self.pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertIn("missing-field", issue_codes(report))
        summary = next(s for s in report.skills if s.name == "lazy-senior-dev")
        self.assertEqual(summary.errors, 1)

    def test_unknown_frontmatter_field(self) -> None:
        self.replace_in_skill("version: 1.0.0\n", "version: 1.0.0\nowner: platform\n")
        report = lint_pack(self.pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertIn("unknown-field", issue_codes(report))

    def test_description_length_bounds(self) -> None:
        self.replace_in_skill(
            'description: "Apply YAGNI and delete-before-add discipline: ship the smallest change that solves today\'s problem. Load when a task invites new abstractions, config, or \'just in case\' code."',
            'description: "Too short."',
        )
        report = lint_pack(self.pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertIn("description-length", issue_codes(report))
        issue = next(i for i in report.issues if i.code == "description-length")
        self.assertIn("required 40-240", issue.message)

    def test_missing_required_section(self) -> None:
        self.replace_in_skill("## Checklist", "## Checks")
        report = lint_pack(self.pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertIn("missing-section", issue_codes(report))
        self.assertIn("extra-section", issue_codes(report))
        self.assertIn("Checklist", next(i for i in report.issues if i.code == "missing-section").message)

    def test_duplicate_skill_names_and_name_mismatch(self) -> None:
        clone_dir = self.pack / "skills" / "second-copy"
        clone_dir.mkdir()
        (clone_dir / "SKILL.md").write_text(
            self.skill_path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n"
        )
        report = lint_pack(self.pack, check_index=False)
        self.assertFalse(report.ok)
        codes = issue_codes(report)
        self.assertIn("duplicate-name", codes)
        self.assertIn("name-mismatch", codes)
        duplicate = next(i for i in report.issues if i.code == "duplicate-name")
        self.assertEqual(duplicate.subject, "second-copy")

    def test_malformed_frontmatter(self) -> None:
        text = self.skill_path.read_text(encoding="utf-8")
        self.skill_path.write_text(text.replace("\n---\n\n#", "\n\n#", 1), encoding="utf-8", newline="\n")
        report = lint_pack(self.pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertIn("frontmatter", issue_codes(report))

    def test_procedure_must_be_numbered(self) -> None:
        text = self.skill_path.read_text(encoding="utf-8")
        for number in range(1, 7):
            text = text.replace(f"\n{number}. ", "\n- ", 1)
        self.skill_path.write_text(text, encoding="utf-8", newline="\n")
        report = lint_pack(self.pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertIn("procedure-numbered", issue_codes(report))

    def test_checklist_requires_unchecked_boxes(self) -> None:
        text = self.skill_path.read_text(encoding="utf-8")
        self.skill_path.write_text(text.replace("- [ ] ", "- "), encoding="utf-8", newline="\n")
        report = lint_pack(self.pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertIn("checklist-items", issue_codes(report))

    def test_tag_and_version_validation(self) -> None:
        self.replace_in_skill("tags: [yagni, minimalism, code-quality, over-engineering]", "tags: [YAGNI, bad tag]")
        self.replace_in_skill("version: 1.0.0", "version: v1")
        report = lint_pack(self.pack, check_index=False)
        codes = issue_codes(report)
        self.assertIn("tag-format", codes)
        self.assertIn("version-format", codes)

    def test_token_warning_then_hard_error(self) -> None:
        original = self.skill_path.read_text(encoding="utf-8")
        self.skill_path.write_text(
            original + "\n" + (" detail" * 300) + "\n", encoding="utf-8", newline="\n"
        )
        warning_report = lint_pack(self.pack, check_index=False)
        self.assertTrue(warning_report.ok, [i.format() for i in warning_report.errors])
        self.assertIn("token-budget", issue_codes(warning_report))
        warning_summary = next(
            s for s in warning_report.skills if s.name == "lazy-senior-dev"
        )
        self.assertEqual(warning_summary.errors, 0)
        self.assertEqual(warning_summary.warnings, 1)

        self.skill_path.write_text(
            original + "\n" + (" detail" * 300) + (" extra" * 500) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        error_report = lint_pack(self.pack, check_index=False)
        self.assertFalse(error_report.ok)
        self.assertIn("token-budget", issue_codes(error_report))
        error_summary = next(s for s in error_report.skills if s.name == "lazy-senior-dev")
        self.assertGreaterEqual(error_summary.errors, 1)

    def test_stale_index_detected_then_fixed_by_lint_flag(self) -> None:
        self.replace_in_skill("Load when a task invites", "Load whenever a task invites")
        stale = lint_pack(self.pack)
        self.assertFalse(stale.ok)
        self.assertIn("index-stale", issue_codes(stale))
        self.assertFalse(stale.index_ok)

        code, out, err = run_cli(["--root", self.pack, "lint", "--fix-index"])
        self.assertEqual(code, 0, err)
        self.assertIn("Updated skills.json", out)
        self.assertIn("Lint passed", out)
        self.assertIn("skills.json in sync", out)
        fresh = lint_pack(self.pack)
        self.assertTrue(fresh.ok)
        self.assertTrue(fresh.index_ok)

    def test_missing_index_fails_default_lint_but_json_reports_it(self) -> None:
        (self.pack / INDEX_FILENAME).unlink()
        code, out, err = run_cli(["--root", self.pack, "lint", "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        payload = json.loads(out)
        self.assertFalse(payload["ok"])
        self.assertIn("index-missing", {issue["code"] for issue in payload["issues"]})

    def test_lint_json_reports_structural_failures(self) -> None:
        self.replace_in_skill("## Checklist", "## Checks")
        code, out, err = run_cli(["--root", self.pack, "lint", "--no-index", "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        payload = json.loads(out)
        self.assertFalse(payload["ok"])
        issue = next(i for i in payload["issues"] if i["code"] == "missing-section")
        self.assertEqual(issue["subject"], "lazy-senior-dev")
        self.assertEqual(issue["severity"], "error")


class InstallTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.catalog = load_catalog(REPO_ROOT)

    def test_install_each_named_target_writes_correct_layout(self) -> None:
        layouts = {
            "claude": ".claude/skills/lazy-senior-dev/SKILL.md",
            "codex": ".agents/skills/lazy-senior-dev/SKILL.md",
            "opencode": ".opencode/skills/lazy-senior-dev/SKILL.md",
            "cursor": ".cursor/rules/lazy-senior-dev.mdc",
            "gemini": ".gemini/skills/lazy-senior-dev/SKILL.md",
        }
        source = (REPO_ROOT / "skills" / "lazy-senior-dev" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        for target, rel in layouts.items():
            with self.subTest(target=target):
                dest = self.tmp / f"project-{target}"
                result = install_skills(
                    REPO_ROOT, ["lazy-senior-dev"], target, dest_root=dest
                )
                self.assertFalse(result.dry_run)
                self.assertEqual(len(result.files), 1)
                self.assertEqual(result.files[0].display, rel)
                written = dest / rel
                self.assertTrue(written.is_file(), written)
                content = written.read_text(encoding="utf-8")
                self.assertEqual(content, result.files[0].path.read_text(encoding="utf-8"))
                if target == "cursor":
                    data, body = parse_frontmatter(content)
                    self.assertIs(data["alwaysApply"], False)
                    self.assertEqual(data["globs"], "")
                    self.assertIn("description", data)
                    self.assertNotIn("version", data)
                    self.assertIn("## The Rule", body)
                    lazy = next(s for s in self.catalog if s.name == "lazy-senior-dev")
                    self.assertEqual(content, render_skill(lazy, "cursor"))
                else:
                    self.assertEqual(content, source)

    def test_install_all_for_every_target_via_cli(self) -> None:
        expected = {
            "claude": lambda root, name: root / ".claude" / "skills" / name / "SKILL.md",
            "codex": lambda root, name: root / ".agents" / "skills" / name / "SKILL.md",
            "opencode": lambda root, name: root / ".opencode" / "skills" / name / "SKILL.md",
            "cursor": lambda root, name: root / ".cursor" / "rules" / f"{name}.mdc",
            "gemini": lambda root, name: root / ".gemini" / "skills" / name / "SKILL.md",
        }
        for target, path_for in expected.items():
            with self.subTest(target=target):
                dest = self.tmp / f"all-{target}"
                code, out, err = run_cli(
                    ["--root", REPO_ROOT, "install", "all", "--target", target, "--dest", dest]
                )
                self.assertEqual(code, 0, err)
                self.assertEqual(err, "")
                wrote_lines = [line for line in out.splitlines() if line.startswith("wrote ")]
                self.assertEqual(len(wrote_lines), 20)
                self.assertIn("Installed 20 skill(s)", out)
                self.assertIn(f"for target {target}", out)
                for name in EXPECTED_SKILLS:
                    path = path_for(dest, name)
                    self.assertTrue(path.is_file(), path)
                    self.assertIn(f"{name}{'.mdc' if target == 'cursor' else '/SKILL.md'}", out)

    def test_install_path_target_via_cli(self) -> None:
        custom = self.tmp / "custom-skills"
        unused_dest = self.tmp / "unused-dest"
        code, out, err = run_cli(
            [
                "--root", REPO_ROOT, "install", "lazy-senior-dev", "root-cause-first",
                "--target", "path", "--path", custom, "--dest", unused_dest,
            ]
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(err, "")
        for name in ("lazy-senior-dev", "root-cause-first"):
            path = custom / name / "SKILL.md"
            self.assertTrue(path.is_file(), path)
        self.assertFalse(unused_dest.exists())
        self.assertIn("lazy-senior-dev/SKILL.md", out)
        self.assertIn("Installed 2 skill(s) for target path", out)

    def test_dry_run_does_not_write(self) -> None:
        dest = self.tmp / "dry"
        code, out, err = run_cli(
            ["--root", REPO_ROOT, "install", "all", "--target", "claude", "--dest", dest, "--dry-run"]
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(len([l for l in out.splitlines() if l.startswith("would write ")]), 20)
        self.assertIn("Would install 20 skill(s)", out)
        self.assertFalse(dest.exists())

    def test_install_error_cases(self) -> None:
        dest = self.tmp / "errors"
        with self.assertRaisesRegex(Exception, "unknown skill"):
            install_skills(REPO_ROOT, ["not-a-real-skill"], "claude", dest_root=dest)
        with self.assertRaisesRegex(Exception, "--target path requires --path"):
            install_skills(REPO_ROOT, ["lazy-senior-dev"], "path", dest_root=dest)
        with self.assertRaisesRegex(Exception, "--path is only valid"):
            install_skills(
                REPO_ROOT, ["lazy-senior-dev"], "claude", dest_root=dest, path=self.tmp / "x"
            )
        with self.assertRaisesRegex(Exception, "not both"):
            install_skills(REPO_ROOT, ["all", "lazy-senior-dev"], "claude", dest_root=dest)
        with self.assertRaisesRegex(Exception, "unknown target"):
            install_skills(REPO_ROOT, ["lazy-senior-dev"], "not-an-agent", dest_root=dest)

        code, out, err = run_cli(
            ["--root", REPO_ROOT, "install", "lazy-senior", "--target", "claude", "--dest", dest]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("unknown skill", err)
        self.assertIn("Did you mean", err)
        self.assertIn("lazy-senior-dev", err)
        self.assertFalse(dest.exists())

        code, out, err = run_cli(
            ["--root", REPO_ROOT, "install", "lazy-senior-dev", "--target", "path"]
        )
        self.assertEqual(code, 1)
        self.assertIn("--target path requires --path", err)


class ExportTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.catalog = load_catalog(REPO_ROOT)

    def test_export_contains_every_skill_and_demotes_sections(self) -> None:
        for target in TARGET_NAMES:
            with self.subTest(target=target):
                text = render_export(self.catalog, target)
                self.assertTrue(text.endswith("\n"))
                self.assertIn("<!-- keel-skills:begin", text)
                self.assertIn(f"target={target}", text)
                self.assertIn("<!-- keel-skills:end -->", text)
                if target == "cursor":
                    data, body = parse_frontmatter(text)
                    self.assertIs(data["alwaysApply"], False)
                    self.assertIn("Bundled Keel engineering guardrails", data["description"])
                else:
                    self.assertTrue(text.startswith("<!-- keel-skills:begin"))
                    body = text
                headings, _ = scan_headings(body, level=2)
                self.assertEqual([h.title for h in headings], EXPECTED_SKILLS)
                self.assertIn("### The Rule", text)
                self.assertIn("### Procedure", text)
                self.assertIn("### Checklist", text)
                for skill in self.catalog:
                    self.assertIn(f"## {skill.name}", text)
                    self.assertIn(skill.description, text)
                self.assertGreater(estimate_tokens(text), 15000)

    def test_export_stdout_matches_file_and_directory_output(self) -> None:
        expected_claude = render_export(self.catalog, "claude")
        code, out, err = run_cli(["--root", REPO_ROOT, "export", "--target", "claude"])
        self.assertEqual(code, 0, err)
        self.assertEqual(err, "")
        self.assertEqual(out, expected_claude)

        file_path = self.tmp / "nested" / "CLAUDE.md"
        code, out, err = run_cli(
            ["--root", REPO_ROOT, "export", "--target", "claude", "--output", file_path]
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(file_path.read_text(encoding="utf-8"), expected_claude)
        self.assertTrue(out.startswith("wrote "))
        self.assertIn("20 skill(s)", out)

        out_dir = self.tmp / "out-dir"
        out_dir.mkdir()
        code, out, err = run_cli(
            ["--root", REPO_ROOT, "export", "--target", "codex", "--output", out_dir]
        )
        self.assertEqual(code, 0, err)
        target_file = out_dir / "AGENTS.md"
        self.assertTrue(target_file.is_file())
        self.assertEqual(
            target_file.read_text(encoding="utf-8"), render_export(self.catalog, "codex")
        )
        self.assertIn("AGENTS.md", out)

        cursor_file = self.tmp / "keel-skills.mdc"
        code, out, err = run_cli(
            ["--root", REPO_ROOT, "export", "--target", "cursor", "-o", cursor_file]
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(
            cursor_file.read_text(encoding="utf-8"), render_export(self.catalog, "cursor")
        )


class NewSkillTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pack = copy_pack(Path(self._tmp.name))

    def test_new_scaffolds_indexes_and_passes_lint(self) -> None:
        code, out, err = run_cli(["--root", self.pack, "new", "review-my-code"])
        self.assertEqual(code, 0, err)
        self.assertEqual(err, "")
        self.assertIn("Created skills/review-my-code/SKILL.md", out)
        self.assertIn("Updated skills.json (21 skill(s))", out)

        skill_path = self.pack / "skills" / "review-my-code" / "SKILL.md"
        text = skill_path.read_text(encoding="utf-8")
        data, body = parse_frontmatter(text)
        self.assertEqual(data["name"], "review-my-code")
        self.assertEqual(data["version"], "0.1.0")
        self.assertEqual(data["tags"], ["draft"])
        headings, _ = scan_headings(body, level=2)
        self.assertEqual([h.title for h in headings], list(REQUIRED_SECTIONS))

        index, error = read_index(self.pack)
        self.assertIsNone(error)
        self.assertEqual(index["count"], 21)
        self.assertIn("review-my-code", [entry["name"] for entry in index["skills"]])
        self.assertIn("review-my-code", out)

        report = lint_pack(self.pack)
        self.assertTrue(report.ok, [i.format() for i in report.errors])
        self.assertEqual(report.warnings, [])
        self.assertTrue(report.index_ok)
        self.assertEqual(len(report.skills), 21)

    def test_new_refuses_to_overwrite(self) -> None:
        first = run_cli(["--root", self.pack, "new", "review-my-code"])
        self.assertEqual(first[0], 0)
        original = (self.pack / "skills" / "review-my-code" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        second = run_cli(["--root", self.pack, "new", "review-my-code"])
        self.assertEqual(second[0], 1)
        self.assertEqual(second[1], "")
        self.assertIn("already exists", second[2])
        self.assertEqual(
            (self.pack / "skills" / "review-my-code" / "SKILL.md").read_text(encoding="utf-8"),
            original,
        )

    def test_new_rejects_invalid_and_reserved_names(self) -> None:
        for name in ("Bad_Name", "has space", "trailing-", "double--dash", "all", "a", "x" * 65):
            with self.subTest(name=name):
                code, out, err = run_cli(["--root", self.pack, "new", name])
                self.assertEqual(code, 1)
                self.assertEqual(out, "")
                self.assertTrue(err.startswith("keel: error:"), err)
                self.assertFalse((self.pack / "skills" / name).exists())
        # A leading hyphen is still rejected by the name validator once argparse
        # is told to treat it as a positional value.
        code, out, err = run_cli(["--root", self.pack, "new", "--", "-leading"])
        self.assertEqual(code, 1)
        self.assertIn("lowercase letters, digits, and single hyphens", err)
        with self.assertRaises(Exception):
            scaffold_skill(self.pack, "Bad_Name")

    def test_scaffold_text_is_deterministic_and_lint_clean(self) -> None:
        text = scaffold_text("my-new-skill")
        self.assertEqual(text, scaffold_text("my-new-skill"))
        self.assertIn("# My New Skill", text)
        self.assertNotIn("TODO", text)


class CliAndStatsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def test_list_all_tag_filter_and_json(self) -> None:
        code, out, err = run_cli(["--root", REPO_ROOT, "list"])
        self.assertEqual(code, 0, err)
        for name in EXPECTED_SKILLS:
            self.assertIn(name, out)
        self.assertIn("20 skill(s). Total:", out)

        code, out, err = run_cli(["--root", REPO_ROOT, "list", "--tag", "git"])
        self.assertEqual(code, 0, err)
        self.assertIn("commit-hygiene", out)
        self.assertNotIn("lazy-senior-dev", out)
        self.assertIn("1 skill(s) tagged 'git'", out)

        code, out, err = run_cli(["--root", REPO_ROOT, "list", "--tag", "does-not-exist"])
        self.assertEqual(code, 0)
        self.assertIn("No skills tagged 'does-not-exist'", out)

        code, out, err = run_cli(["--root", REPO_ROOT, "list", "--json"])
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(len(payload), 20)
        self.assertEqual([item["name"] for item in payload], EXPECTED_SKILLS)
        self.assertEqual(
            set(payload[0]), {"name", "version", "description", "when_to_use", "tags", "tokens", "path"}
        )

    def test_show_prints_skill_and_reports_unknown(self) -> None:
        raw = (REPO_ROOT / "skills" / "lazy-senior-dev" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        code, out, err = run_cli(["--root", REPO_ROOT, "show", "lazy-senior-dev"])
        self.assertEqual(code, 0, err)
        self.assertEqual(out, raw)
        self.assertIn("## The Rule", out)

        code, out, err = run_cli(["--root", REPO_ROOT, "show", "lazy-senior"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("unknown skill", err)
        self.assertIn("Did you mean", err)
        self.assertIn("lazy-senior-dev", err)

    def test_stats_core_and_cli(self) -> None:
        stats = compute_stats(REPO_ROOT)
        self.assertEqual(stats.count, 20)
        self.assertEqual(stats.targets.keys(), set(TARGET_NAMES))
        self.assertEqual(stats.body_tokens, sum(s.body_tokens for s in stats.skills))
        self.assertEqual(stats.canonical_tokens, sum(s.canonical_tokens for s in stats.skills))
        for target_name, target in stats.targets.items():
            with self.subTest(target=target_name):
                self.assertEqual(
                    target.overhead_tokens, target.rendered_tokens - stats.body_tokens
                )
                self.assertAlmostEqual(
                    target.avg_overhead_per_skill, target.overhead_tokens / 20, places=6
                )
                self.assertGreater(target.overhead_tokens, 0)
        self.assertEqual(
            stats.targets["claude"].rendered_tokens, stats.canonical_tokens
        )
        self.assertEqual(stats.targets["codex"].rendered_tokens, stats.canonical_tokens)
        self.assertEqual(
            stats.targets["gemini"].rendered_tokens, stats.canonical_tokens
        )
        self.assertEqual(stats.targets["path"].rendered_tokens, stats.canonical_tokens)
        self.assertLess(
            stats.targets["cursor"].rendered_tokens, stats.targets["claude"].rendered_tokens
        )

        code, out, err = run_cli(["--root", REPO_ROOT, "stats"])
        self.assertEqual(code, 0, err)
        self.assertIn("Skill token cost", out)
        self.assertIn("Per-target overhead", out)
        self.assertIn("TOTAL", out)
        for target_name in TARGET_NAMES:
            self.assertIn(target_name, out)

        code, out, err = run_cli(["--root", REPO_ROOT, "stats", "--json"])
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["count"], 20)
        self.assertEqual(payload["canonical_tokens"], stats.canonical_tokens)
        self.assertEqual(set(payload["targets"]), set(TARGET_NAMES))

    def test_index_write_and_check_commands(self) -> None:
        pack = copy_pack(self.tmp)
        code, out, err = run_cli(["--root", pack, "index", "--check"])
        self.assertEqual(code, 0, err)
        self.assertIn("up to date", out)

        skill_file = pack / "skills" / "lazy-senior-dev" / "SKILL.md"
        text = skill_file.read_text(encoding="utf-8").replace(
            "Load when a task invites", "Load whenever a task invites", 1
        )
        skill_file.write_text(text, encoding="utf-8", newline="\n")

        code, out, err = run_cli(["--root", pack, "index", "--check"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("out of date", err)

        code, out, err = run_cli(["--root", pack, "index"])
        self.assertEqual(code, 0, err)
        self.assertIn("Wrote skills.json", out)

        code, out, err = run_cli(["--root", pack, "index", "--check"])
        self.assertEqual(code, 0, err)

    def test_bad_root_is_reported_cleanly(self) -> None:
        code, out, err = run_cli(["--root", self.tmp / "missing", "list"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("no skills/ directory found", err)

    def test_lint_conflicting_flags(self) -> None:
        code, out, err = run_cli(
            ["--root", REPO_ROOT, "lint", "--fix-index", "--no-index"]
        )
        self.assertEqual(code, 1)
        self.assertIn("--fix-index cannot be combined with --no-index", err)


class EntryPointAndBenchTests(unittest.TestCase):
    def test_python_m_keel_subprocess(self) -> None:
        proc = subprocess.run(
            [
                sys.executable, "-m", "keel", "--root", str(REPO_ROOT),
                "index", "--check",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("skills.json is up to date (20 skill(s)", proc.stdout)

    def test_bench_script_default_and_budget_options(self) -> None:
        script = REPO_ROOT / "scripts" / "bench_prompts.py"
        proc = subprocess.run(
            [sys.executable, str(script), "--root", str(REPO_ROOT)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Budget: 24,000 tokens", proc.stdout)
        self.assertIn("Per-skill cost (canonical SKILL.md)", proc.stdout)
        self.assertIn("Scenarios", proc.stdout)
        self.assertNotIn("OVER", proc.stdout)
        self.assertIn("Skill metadata (name + description)", proc.stdout)
        self.assertIn("Bundled export: cursor (.cursor/rules/keel-skills.mdc)", proc.stdout)

        tight = subprocess.run(
            [sys.executable, str(script), "--root", str(REPO_ROOT), "--budget", "8k"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(tight.returncode, 0, tight.stderr)
        self.assertIn("Budget: 8,000 tokens", tight.stdout)
        self.assertIn("OVER", tight.stdout)
        self.assertIn("FITS", tight.stdout)

        failing = subprocess.run(
            [
                sys.executable, str(script), "--root", str(REPO_ROOT),
                "--budget", "8k", "--fail-over",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(failing.returncode, 1)

        invalid = subprocess.run(
            [sys.executable, str(script), "--budget", "zero"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("invalid budget", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
