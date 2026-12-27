"""Stdlib unittest suite for Keel Skills.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel import installer as installer_module  # noqa: E402
from keel.catalog import (  # noqa: E402
    INDEX_FILENAME,
    NAME_RE,
    REQUIRED_FRONTMATTER,
    REQUIRED_SECTIONS,
    TAG_RE,
    VERSION_RE,
    KeelError,
    Skill,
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
from keel.table import display_width, format_table  # noqa: E402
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

    def test_folded_block_scalars_follow_yaml_paragraph_rules(self) -> None:
        cases = {
            "paragraph break": (
                "---\na: >\n  folded\n  text\n\n  next\n---\n",
                "folded text\nnext\n",
            ),
            "two blank lines": (
                "---\na: >\n  p1\n\n\n  p2\n---\n",
                "p1\n\np2\n",
            ),
            "strip with blank line": (
                "---\na: >-\n  p1\n\n  p2\n---\n",
                "p1\np2",
            ),
            "keep with blank line": (
                "---\na: >+\n  p1\n\n  p2\n\n---\n",
                "p1\np2\n\n",
            ),
            "more-indented lines keep their breaks": (
                "---\na: >\n  intro\n    code\n    more\n  outro\n---\n",
                "intro\n  code\n  more\noutro\n",
            ),
            "blank line before a more-indented line": (
                "---\na: >\n  intro\n\n    code\n  outro\n---\n",
                "intro\n\n  code\noutro\n",
            ),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(label=label):
                data, _ = parse_frontmatter(text)
                self.assertEqual(data["a"], expected)

    def test_double_quoted_scalars_use_yaml_escapes(self) -> None:
        text = (
            "---\n"
            'a: "runs \\x60code\\x60 blocks"\n'
            'b: "bell \\a, escape \\e, nbsp \\_, nel \\N"\n'
            'c: "emoji \\U0001F600 and \\u00e9"\n'
            'd: "a\tb"\n'
            'e: "keep \\ space and \\/ slash"\n'
            "---\n"
        )
        data, _ = parse_frontmatter(text)
        self.assertEqual(data["a"], "runs `code` blocks")
        self.assertEqual(data["b"], "bell \a, escape \x1b, nbsp \xa0, nel \x85")
        self.assertEqual(data["c"], "emoji \U0001F600 and \xe9")
        self.assertEqual(data["d"], "a\tb")
        self.assertEqual(data["e"], "keep  space and / slash")

    def test_double_quoted_scalar_rejects_invalid_yaml_escapes(self) -> None:
        cases = {
            "unknown escape": '---\na: "bad \\q escape"\n---\n',
            "short hex": '---\na: "bad \\x6"\n---\n',
            "lone surrogate": '---\na: "bad \\uD800"\n---\n',
            "out of range": '---\na: "bad \\U00110000"\n---\n',
            "raw control": '---\na: "bad \x01 char"\n---\n',
            "text after quote": '---\na: "one" "two"\n---\n',
            "dangling escape": '---\na: "ends with \\"\n---\n',
        }
        for label, text in cases.items():
            with self.subTest(label=label):
                with self.assertRaises(FrontmatterError):
                    parse_frontmatter(text)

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

    def test_export_keeps_blank_lines_inside_code_fences(self) -> None:
        code = "```python\ndef first():\n    return 1\n\n\ndef second():\n    return 2\n```"
        body = (
            "# Fence blanks\n\n"
            "## The Rule\n\n"
            "First paragraph.\n\n\n\nSecond paragraph.\n\n"
            "## Example\n\n"
            f"{code}\n\n\n\n"
            "~~~text\nline one\n\n\nline two\n~~~\n\n\n\n"
            "After the tilde fence.\n"
        )
        skill = Skill(
            directory="fence-blanks",
            rel_path="skills/fence-blanks/SKILL.md",
            path=Path("unused"),
            raw="unused",
            frontmatter={
                "name": "fence-blanks",
                "description": "x" * 40,
                "when_to_use": "y" * 20,
                "tags": ["draft"],
                "version": "0.1.0",
            },
            body=body,
            tokens=1,
        )
        text = render_export([skill], "claude")
        # Code samples keep their blank lines, backtick and tilde fences alike.
        self.assertIn(code, text)
        self.assertIn("~~~text\nline one\n\n\nline two\n~~~", text)
        # Prose outside fences is still compacted to a single blank line.
        self.assertIn("First paragraph.\n\nSecond paragraph.\n\n", text)
        self.assertIn("~~~\n\nAfter the tilde fence.\n", text)
        self.assertNotIn("First paragraph.\n\n\n", text)
        self.assertNotIn("After the tilde fence.\n\n\n", text)

    def test_export_drops_h1_and_demotes_indented_or_tab_headings(self) -> None:
        body = (
            "#\tTab Title\n\n"
            "Intro.\n\n"
            " ## Indented Sub\n\n"
            "  ### Deeper\n\n"
            "   #### Deepest\n\n"
            "    # Indented code, not a heading\n\n"
            "###### Already six\n"
        )
        skill = Skill(
            directory="heading-shapes",
            rel_path="skills/heading-shapes/SKILL.md",
            path=Path("unused"),
            raw="unused",
            frontmatter={
                "name": "heading-shapes",
                "description": "x" * 40,
                "when_to_use": "y" * 20,
                "tags": ["draft"],
                "version": "0.1.0",
            },
            body=body,
            tokens=1,
        )
        text = render_export([skill], "claude")
        # The tab-separated H1 is the skill title and is dropped like "# Title".
        self.assertNotIn("Tab Title", text)
        self.assertIn("Intro.\n", text)
        # Headings indented by up to three spaces are still demoted.
        self.assertIn(" ### Indented Sub\n", text)
        self.assertIn("  #### Deeper\n", text)
        self.assertIn("   ##### Deepest\n", text)
        # Four spaces is an indented code block, and H6 cannot go deeper.
        self.assertIn("    # Indented code, not a heading\n", text)
        self.assertIn("###### Already six\n", text)
        self.assertNotIn("####### Already six", text)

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

    def test_show_json_emits_metadata_and_content(self) -> None:
        raw = (REPO_ROOT / "skills" / "lazy-senior-dev" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        code, out, err = run_cli(
            ["--root", REPO_ROOT, "show", "lazy-senior-dev", "--json"]
        )
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(
            set(payload),
            {
                "name",
                "version",
                "description",
                "when_to_use",
                "tags",
                "tokens",
                "path",
                "content",
            },
        )
        self.assertEqual(payload["name"], "lazy-senior-dev")
        self.assertEqual(payload["path"], "skills/lazy-senior-dev/SKILL.md")
        self.assertEqual(payload["content"], raw)

        code, out, err = run_cli(
            ["--root", REPO_ROOT, "show", "lazy-senior", "--json"]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("unknown skill", err)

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

    def test_empty_skills_dir_reports_clean_errors(self) -> None:
        pack = Path(self.tmp)
        (pack / "skills").mkdir(exist_ok=True)
        with self.assertRaises(KeelError) as ctx:
            compute_stats(pack)
        self.assertIn("no skills found", str(ctx.exception))

        code, out, err = run_cli(["--root", str(pack), "stats"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("no skills found", err)

        report = lint_pack(pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertIn("no-skills", [issue.code for issue in report.issues])

    def test_table_padding_counts_terminal_columns(self) -> None:
        self.assertEqual(display_width("plain"), 5)
        self.assertEqual(display_width("\u68c0\u67e5"), 4)
        self.assertEqual(display_width("cafe\u0301"), 4)
        self.assertEqual(display_width("\U0001f680 launch"), 9)
        self.assertEqual(display_width("\uff21\uff22"), 4)
        self.assertEqual(display_width("a\u200db"), 2)

        headers = ["Skill", "Version", "Tokens", "Value", "Tags"]
        rows = [
            [
                "cjk-demo",
                "1.0.0",
                "120",
                "\u68c0\u67e5 PR \u65f6\u4f7f\u7528\uff0c\u786e\u4fdd\u4e2d\u6587\u63cf\u8ff0\u4e0d\u4f1a\u6491\u7834\u8868\u683c\u5bf9\u9f50",
                "review,i18n",
            ],
            ["ascii-demo", "1.0.0", "99", "plain ascii description here", "review"],
        ]
        table = format_table(headers, rows, right=(2,))
        lines = table.splitlines()
        # len() counts the CJK row as 66 characters wide, but it occupies 86
        # columns. Before the fix its padding followed len(), so the row printed
        # 90 columns wide under a 63-column header and Tags did not line up.
        self.assertEqual(len(lines[2]), 66)
        self.assertEqual(display_width(lines[2]), 86)
        # Header, underline and both data rows carry Tags/review in the same column (75).
        last_cell_columns = [
            display_width(line) - display_width(line.rsplit("  ", 1)[-1]) for line in lines
        ]
        self.assertEqual(last_cell_columns, [75, 75, 75, 75])

        # ASCII tables render exactly as they did with len()-based padding.
        self.assertEqual(
            format_table(["Name", "Count"], [["alpha", "1"], ["b", "22"]], right=(1,)),
            "\n".join(
                [
                    "Name   Count",
                    "-----  -----",
                    "alpha      1",
                    "b         22",
                ]
            ),
        )

    def test_table_handles_empty_body_right_aligned_cjk_and_non_string_cells(self) -> None:
        self.assertEqual(display_width("a\tb\nc"), 3)
        self.assertEqual(display_width("x\ufe0fy"), 2)
        self.assertEqual(
            format_table(["Name", "Count"], [], right=(1,)),
            "Name  Count\n----  -----",
        )
        table = format_table(["Name", "Count"], [["\u68c0\u67e5", 7], ["b", None]], right=(1,))
        lines = table.splitlines()
        self.assertEqual(len(lines), 4)
        self.assertEqual(display_width(lines[2]), display_width(lines[0]))
        self.assertEqual(display_width(lines[3]), display_width(lines[0]))
        self.assertTrue(lines[3].endswith("  None"))
        self.assertTrue(all(line == line.rstrip() for line in lines))

    def test_format_table_strips_trailing_whitespace_from_underline(self) -> None:
        table = format_table(["Name", ""], [["alpha", ""], ["b", ""]])
        self.assertEqual(table, "\n".join(["Name", "-----", "alpha", "b"]))
        self.assertTrue(all(line == line.rstrip() for line in table.splitlines()))

    def test_format_table_rejects_mismatched_rows(self) -> None:
        with self.assertRaisesRegex(ValueError, "same number of columns"):
            format_table(["Name", "Count"], [["alpha"]])
        with self.assertRaisesRegex(ValueError, "same number of columns"):
            format_table(["Name", "Count"], [["alpha", "1", "extra"]])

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


def _rewrite_frontmatter_name(skill_path: Path, literal: str) -> None:
    """Replace the first ``name:`` line of a SKILL.md with ``literal``."""

    lines = skill_path.read_text(encoding="utf-8").split("\n")
    for index, line in enumerate(lines):
        if line.startswith("name:"):
            lines[index] = f"name: {literal}"
            break
    else:  # pragma: no cover - helper misuse
        raise AssertionError(f"no name: line in {skill_path}")
    skill_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _files_under(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(path for path in root.rglob("*") if path.is_file())


class InstallSecurityRegressionTests(unittest.TestCase):
    """P0: names cannot escape destinations; installs are all-or-nothing."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def _pack_with_corrupt_name(self, label: str, literal: str) -> Path:
        pack = copy_pack(self.tmp / f"case-{label}")
        # Alphabetically last skill: a non-fail-fast installer would have
        # written the other 19 skills before reaching this one.
        _rewrite_frontmatter_name(
            pack / "skills" / "test-before-claim" / "SKILL.md", literal
        )
        return pack

    def test_corrupt_frontmatter_name_cannot_write_anywhere(self) -> None:
        abs_target = self.tmp / "abs-escape" / "g3_abs_target"
        cases = [
            ("relative", "../../../pwned-outside", "claude"),
            ("absolute", json.dumps(abs_target.as_posix()), "claude"),
            ("nested", "sub/evil", "claude"),
            ("cursor", "../../cursor-escape", "cursor"),
            ("path", "../path-escape", "path"),
        ]
        for label, literal, target in cases:
            with self.subTest(label=label):
                pack = self._pack_with_corrupt_name(label, literal)
                holder = self.tmp / f"holder-{label}"
                holder.mkdir()
                dest = holder / "dest"
                args: list[object] = [
                    "--root", pack, "install", "all", "--target", target,
                ]
                if target == "path":
                    args.extend(["--path", holder / "sub" / "custom"])
                else:
                    args.extend(["--dest", dest])
                code, out, err = run_cli(args)
                self.assertEqual(code, 1, err)
                self.assertEqual(out, "")
                self.assertTrue(err.startswith("keel: error:"), err)
                self.assertNotIn("Traceback", err)
                self.assertEqual(_files_under(holder), [])
                self.assertFalse((holder / "dest").exists())
                self.assertFalse((holder / "sub").exists())
        self.assertFalse(abs_target.exists())
        self.assertFalse(abs_target.parent.exists())

    def test_invalid_names_from_cli_are_rejected_without_writes(self) -> None:
        dest = self.tmp / "cli-dest"
        for bad in (
            "../escape",
            "sub/evil",
            "..\\escape",
            "C:/absolute",
            " lazy-senior-dev ",
            "lazy-senior-dev\n",
        ):
            with self.subTest(name=bad):
                code, out, err = run_cli(
                    [
                        "--root", REPO_ROOT, "install", bad,
                        "--target", "claude", "--dest", dest,
                    ]
                )
                self.assertEqual(code, 1)
                self.assertEqual(out, "")
                self.assertIn("keel: error:", err)
                self.assertIn("invalid skill name", err)
                self.assertNotIn("Traceback", err)
                self.assertFalse(dest.exists())

    def test_installer_defense_in_depth_rejects_bad_skill_objects(self) -> None:
        dest = self.tmp / "iso-dest"
        bad_name = Skill(
            directory="lazy-senior-dev",
            rel_path="skills/lazy-senior-dev/SKILL.md",
            path=Path("unused"),
            raw="unused",
            frontmatter={"name": "../escape"},
            body="",
            tokens=1,
        )
        with mock.patch.object(installer_module, "load_catalog", return_value=[bad_name]):
            with self.assertRaisesRegex(KeelError, "invalid name"):
                install_skills(REPO_ROOT, ["all"], "claude", dest_root=dest)
        self.assertFalse(dest.exists())

        mismatched = Skill(
            directory="minimal-diff",
            rel_path="skills/minimal-diff/SKILL.md",
            path=Path("unused"),
            raw="unused",
            frontmatter={"name": "lazy-senior-dev"},
            body="",
            tokens=1,
        )
        with mock.patch.object(installer_module, "load_catalog", return_value=[mismatched]):
            with self.assertRaisesRegex(KeelError, "does not match directory"):
                install_skills(REPO_ROOT, ["all"], "claude", dest_root=dest)
        self.assertFalse(dest.exists())

    def test_readonly_destination_aborts_install_all_with_no_partial_files(self) -> None:
        dest = self.tmp / "readonly-dest"
        target = dest / ".claude" / "skills" / "minimal-diff" / "SKILL.md"
        target.parent.mkdir(parents=True)
        target.write_text("ORIGINAL CONTENT\n", encoding="utf-8", newline="\n")
        os.chmod(target, stat.S_IREAD)
        try:
            code, out, err = run_cli(
                ["--root", REPO_ROOT, "install", "all", "--target", "claude", "--dest", dest]
            )
        finally:
            os.chmod(target, stat.S_IREAD | stat.S_IWRITE)
        self.assertEqual(code, 1, err)
        self.assertEqual(out, "")
        self.assertIn("destination is not writable", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(target.read_text(encoding="utf-8"), "ORIGINAL CONTENT\n")
        self.assertEqual(_files_under(dest), [target])
        leftovers = [p.name for p in dest.rglob(".keel-*")]
        self.assertEqual(leftovers, [])

    def test_failed_commit_rolls_back_new_files(self) -> None:
        dest = self.tmp / "rollback-new"
        real_replace = os.replace
        calls = {"count": 0}

        def flaky_replace(src: object, dst: object) -> None:
            calls["count"] += 1
            if calls["count"] == 3:
                raise PermissionError("simulated replace failure")
            real_replace(src, dst)

        with mock.patch.object(installer_module.os, "replace", side_effect=flaky_replace):
            with self.assertRaises(PermissionError):
                install_skills(
                    REPO_ROOT,
                    ["lazy-senior-dev", "minimal-diff", "root-cause-first"],
                    "cursor",
                    dest_root=dest,
                )
        self.assertGreaterEqual(calls["count"], 3)
        self.assertEqual(_files_under(dest), [])
        self.assertEqual(list(dest.rglob(".keel-*")) if dest.exists() else [], [])

    def test_failed_commit_restores_overwritten_files(self) -> None:
        dest = self.tmp / "rollback-old"
        lazy = dest / ".claude" / "skills" / "lazy-senior-dev" / "SKILL.md"
        minimal = dest / ".claude" / "skills" / "minimal-diff" / "SKILL.md"
        for path, content in ((lazy, "ORIGINAL LAZY\n"), (minimal, "ORIGINAL MINIMAL\n")):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")

        real_replace = os.replace
        calls = {"count": 0}
        failed = {"done": False}

        def flaky_replace(src: object, dst: object) -> None:
            calls["count"] += 1
            if calls["count"] == 3 and not failed["done"]:
                failed["done"] = True
                raise PermissionError("simulated replace failure")
            real_replace(src, dst)

        with mock.patch.object(installer_module.os, "replace", side_effect=flaky_replace):
            with self.assertRaises(PermissionError):
                install_skills(
                    REPO_ROOT,
                    ["lazy-senior-dev", "minimal-diff", "root-cause-first"],
                    "claude",
                    dest_root=dest,
                )
        self.assertTrue(failed["done"])
        self.assertEqual(lazy.read_text(encoding="utf-8"), "ORIGINAL LAZY\n")
        self.assertEqual(minimal.read_text(encoding="utf-8"), "ORIGINAL MINIMAL\n")
        self.assertEqual(_files_under(dest), sorted([lazy, minimal]))
        self.assertEqual(list(dest.rglob(".keel-*")), [])


class FrontmatterRobustnessRegressionTests(unittest.TestCase):
    """P2 parser, lint, and index edge cases from the QA reports."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def test_deep_inline_list_raises_frontmatter_error(self) -> None:
        nested = "[" * 3000 + "x" + "]" * 3000
        with self.assertRaisesRegex(FrontmatterError, "nesting"):
            parse_frontmatter(f"---\ntags: {nested}\n---\n")
        data, _ = parse_frontmatter("---\ntags: [a, [b, c]]\n---\n")
        self.assertEqual(data["tags"], ["a", ["b", "c"]])
        # _parse_scalar is not public; reach it only through the documented entry.
        with self.assertRaisesRegex(FrontmatterError, "nesting"):
            parse_frontmatter("---\na: " + "[" * 33 + "x" + "]" * 33 + "\n---\n")

    def test_lint_and_list_handle_deep_inline_list_without_traceback(self) -> None:
        pack = copy_pack(self.tmp)
        skill_path = pack / "skills" / "lazy-senior-dev" / "SKILL.md"
        text = skill_path.read_text(encoding="utf-8")
        nested = "[" * 1500 + "x" + "]" * 1500
        old_tags = "tags: [yagni, minimalism, code-quality, over-engineering]"
        self.assertIn(old_tags, text)
        skill_path.write_text(
            text.replace(old_tags, f"tags: {nested}", 1), encoding="utf-8", newline="\n"
        )
        code, out, err = run_cli(["--root", pack, "lint", "--no-index", "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        payload = json.loads(out)
        self.assertFalse(payload["ok"])
        self.assertIn("frontmatter", {issue["code"] for issue in payload["issues"]})

        code, out, err = run_cli(["--root", pack, "list"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("keel: error:", err)
        self.assertNotIn("Traceback", err)

    def test_regexes_reject_trailing_newline_and_lint_flags_it(self) -> None:
        self.assertIsNone(NAME_RE.match("foo\n"))
        self.assertIsNone(TAG_RE.match("draft\n"))
        self.assertIsNone(VERSION_RE.match("1.0.0\n"))

        pack = copy_pack(self.tmp)
        skill_path = pack / "skills" / "lazy-senior-dev" / "SKILL.md"
        text = skill_path.read_text(encoding="utf-8")
        text = text.replace(
            "tags: [yagni, minimalism, code-quality, over-engineering]",
            'tags: ["yagni\\n", minimalism, code-quality, over-engineering]',
            1,
        )
        text = text.replace("version: 1.0.0", 'version: "1.0.0\\n"', 1)
        skill_path.write_text(text, encoding="utf-8", newline="\n")
        report = lint_pack(pack, check_index=False)
        codes = {issue.code for issue in report.issues}
        self.assertFalse(report.ok)
        self.assertIn("tag-format", codes)
        self.assertIn("version-format", codes)

    def test_padded_description_fails_raw_length_check(self) -> None:
        pack = copy_pack(self.tmp)
        skill_path = pack / "skills" / "lazy-senior-dev" / "SKILL.md"
        lines = skill_path.read_text(encoding="utf-8").split("\n")
        padded = " " * 10 + "x" * 240 + " " * 10
        for index, line in enumerate(lines):
            if line.startswith("description:"):
                lines[index] = f'description: "{padded}"'
                break
        skill_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        report = lint_pack(pack, check_index=False)
        self.assertFalse(report.ok)
        issue = next(i for i in report.issues if i.code == "description-length")
        self.assertIn("description is 260 chars", issue.message)

    def test_canonical_tokens_match_between_lint_index_and_stats(self) -> None:
        pack = copy_pack(self.tmp)
        skill_path = pack / "skills" / "lazy-senior-dev" / "SKILL.md"
        canonical = skill_path.read_text(encoding="utf-8")
        # UTF-8 BOM, CRLF line endings, and five trailing blank lines must not
        # change the canonical token count used by lint, index, or stats.
        noisy = b"\xef\xbb\xbf" + (canonical + "\n" * 5).replace("\n", "\r\n").encode("utf-8")
        skill_path.write_bytes(noisy)
        report = lint_pack(pack, check_index=False)
        self.assertTrue(report.ok, [issue.format() for issue in report.errors])
        stats = compute_stats(pack)
        catalog = load_catalog(pack)
        built = build_index(catalog)
        self.assertEqual(report.total_tokens, stats.canonical_tokens)
        self.assertEqual(report.total_tokens, built["total_tokens"])
        self.assertEqual(
            sum(item.tokens for item in report.skills), stats.canonical_tokens
        )
        lazy = next(item for item in built["skills"] if item["name"] == "lazy-senior-dev")
        lazy_report = next(item for item in report.skills if item.name == "lazy-senior-dev")
        self.assertEqual(lazy["tokens"], lazy_report.tokens)
        self.assertEqual(lazy["tokens"], 842)

    def test_block_scalar_dashes_and_tabs_and_indented_open(self) -> None:
        data, body = parse_frontmatter("---\na: |\n  b\n  ---\n  c\n---\nbody\n")
        self.assertEqual(data["a"], "b\n---\nc\n")
        self.assertEqual(body, "body\n")

        with self.assertRaisesRegex(FrontmatterError, "tabs cannot be used"):
            parse_frontmatter("---\ntags:\n\t- yagni\n\t- minimalism\n---\n")
        with self.assertRaisesRegex(FrontmatterError, "missing frontmatter"):
            parse_frontmatter("  ---\nname: x\n---\nbody\n")
        with self.assertRaisesRegex(FrontmatterError, "tabs cannot be used"):
            parse_frontmatter("---\nname: x\n  \t# tab indent\n---\n")

    def test_apostrophe_in_plain_scalar_keeps_inline_comment(self) -> None:
        data, _ = parse_frontmatter(
            "---\ndescription: Don't do this # trailing comment\n---\n"
        )
        self.assertEqual(data["description"], "Don't do this")
        data, _ = parse_frontmatter(
            "---\ntags:\n  - Don't stop # comment\n  - \"keep # hash\" # outer\n---\n"
        )
        self.assertEqual(data["tags"], ["Don't stop", "keep # hash"])
        data, body = parse_frontmatter(
            '---\ndescription: "hash # inside" # outside\n---\nbody # not a comment\n'
        )
        self.assertEqual(data["description"], "hash # inside")
        self.assertEqual(body, "body # not a comment\n")

    def test_flow_list_trailing_comma_and_empty_items(self) -> None:
        data, _ = parse_frontmatter("---\ntags: [a, b,]\n---\n")
        self.assertEqual(data["tags"], ["a", "b"])
        data, _ = parse_frontmatter("---\ntags: [a, b,] # comment\n---\n")
        self.assertEqual(data["tags"], ["a", "b"])
        data, _ = parse_frontmatter("---\ntags: [\"a # b\", it's, c]\n---\n")
        self.assertEqual(data["tags"], ["a # b", "it's", "c"])
        for bad in ("[a, , b]", "[a,,]", "[, a]", "[,]", "[a, [b, , c]]"):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(FrontmatterError, "empty item"):
                    parse_frontmatter(f"---\ntags: {bad}\n---\n")

    def test_deep_json_index_returns_error_instead_of_recursion(self) -> None:
        pack = copy_pack(self.tmp)
        (pack / INDEX_FILENAME).write_text("[" * 50000 + "]" * 50000, encoding="utf-8")
        data, error = read_index(pack)
        self.assertIsNone(data)
        self.assertIsNotNone(error)
        self.assertIn("not valid JSON", error)
        code, out, err = run_cli(["--root", pack, "lint", "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        payload = json.loads(out)
        self.assertFalse(payload["ok"])
        self.assertIn("index-missing", {issue["code"] for issue in payload["issues"]})

    def test_block_scalar_chomping(self) -> None:
        keep, _ = parse_frontmatter("---\na: |+\n  x\n\n\n---\n")
        self.assertEqual(keep["a"], "x\n\n\n")
        strip, _ = parse_frontmatter("---\na: |-\n  x\n\n\n---\n")
        self.assertEqual(strip["a"], "x")
        clip, _ = parse_frontmatter("---\na: |\n  x\n\n\n---\n")
        self.assertEqual(clip["a"], "x\n")
        folded_keep, _ = parse_frontmatter("---\na: >+\n  a\n  b\n\n\n---\n")
        self.assertEqual(folded_keep["a"], "a b\n\n\n")
        folded_strip, _ = parse_frontmatter("---\na: >-\n  a\n  b\n---\n")
        self.assertEqual(folded_strip["a"], "a b")

    def test_block_scalar_indent_comes_from_first_content_line(self) -> None:
        # A comment indented less than the content ends the block scalar; it
        # must not become part of the value or shift the content's indent.
        data, _ = parse_frontmatter("---\na: |\n  x\n # trailing comment\nb: 1\n---\n")
        self.assertEqual(data["a"], "x\n")
        self.assertEqual(data["b"], 1)

        data, _ = parse_frontmatter("---\ndescription: >\n  one\n  two\n # tail\n---\n")
        self.assertEqual(data["description"], "one two\n")

        # Blank lines before the trailing comment stay inside the scalar.
        clip, _ = parse_frontmatter("---\na: |\n  x\n\n # tail\nb: 2\n---\n")
        self.assertEqual(clip["a"], "x\n")
        self.assertEqual(clip["b"], 2)
        keep, _ = parse_frontmatter("---\na: |+\n  x\n\n # tail\n---\n")
        self.assertEqual(keep["a"], "x\n\n")

        # Indentation is fixed by the first non-empty line, not the minimum.
        data, _ = parse_frontmatter("---\na: |\n    x\n    y\n---\n")
        self.assertEqual(data["a"], "x\ny\n")
        data, _ = parse_frontmatter("---\na: |\n  x\n    y\n  z\n---\n")
        self.assertEqual(data["a"], "x\n  y\nz\n")

        # A less-indented non-comment line cannot belong to the scalar.
        with self.assertRaisesRegex(FrontmatterError, "unexpected indentation"):
            parse_frontmatter("---\na: |\n    x\n  y\n---\n")

    def test_block_scalar_keeps_indented_whitespace_lines(self) -> None:
        # YAML keeps the spaces of a whitespace-only line that is indented
        # deeper than the block's content indent (it is content, not a blank).
        data, _ = parse_frontmatter("---\nd: |\n  a\n    \n  b\n---\n")
        self.assertEqual(data["d"], "a\n  \nb\n")
        data, _ = parse_frontmatter("---\nd: |\n  a\n \n  b\n---\n")
        self.assertEqual(data["d"], "a\n\nb\n")
        strip, _ = parse_frontmatter("---\nd: |-\n  a\n    \n---\n")
        self.assertEqual(strip["d"], "a\n  ")
        clip, _ = parse_frontmatter("---\nd: |\n  a\n    \n---\n")
        self.assertEqual(clip["d"], "a\n  \n")
        keep, _ = parse_frontmatter("---\nd: |+\n  a\n    \n---\n")
        self.assertEqual(keep["d"], "a\n  \n")
        folded, _ = parse_frontmatter("---\nd: >\n  a\n    \n  b\n---\n")
        self.assertEqual(folded["d"], "a\n  \nb\n")
        tail, _ = parse_frontmatter("---\nd: |\n  a\n    \nnext: 1\n---\n")
        self.assertEqual(tail["d"], "a\n  \n")
        self.assertEqual(tail["next"], 1)

    def test_block_scalar_tab_content_is_not_indentation(self) -> None:
        # YAML forbids tabs as indentation, but a tab after the block's
        # indentation is content and must survive (PyYAML returns the same).
        data, _ = parse_frontmatter("---\na: |\n  \tfoo\n---\n")
        self.assertEqual(data["a"], "\tfoo\n")
        data, _ = parse_frontmatter("---\na: |\n  foo\n  \tbar\n---\n")
        self.assertEqual(data["a"], "foo\n\tbar\n")
        data, _ = parse_frontmatter("---\na: |-\n  if x:\n  \treturn 1\n  y\n---\n")
        self.assertEqual(data["a"], "if x:\n\treturn 1\ny")
        folded, _ = parse_frontmatter("---\na: >\n  foo\n  \tbar\n  baz\n---\n")
        self.assertEqual(folded["a"], "foo\n\tbar\nbaz\n")

        # Tabs used for indentation are still rejected.
        for bad in (
            "---\ntags:\n\t- a\n---\n",
            "---\na: |\n\tfoo\n---\n",
            "---\na: |\n    x\n  \ty\n---\n",
            "---\na:\n  - x\n  \t- y\n---\n",
        ):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(FrontmatterError, "tabs cannot be used"):
                    parse_frontmatter(bad)

    def test_atx_closing_hashes_require_space(self) -> None:
        headings, _ = scan_headings(
            "## C#\n## F#\n## Title ##\n## Foo # bar\n### nested\nbody\n", 2
        )
        self.assertEqual(
            [heading.title for heading in headings],
            ["C#", "F#", "Title", "Foo # bar"],
        )

    def test_scan_headings_accepts_up_to_three_leading_spaces(self) -> None:
        body = (
            "# Title\n\n"
            "  ## The Rule ##\n\n"
            "   ### Child\n\n"
            "    ## Four spaces is indented code\n"
        )
        headings, _ = scan_headings(body, level=2)
        self.assertEqual([heading.title for heading in headings], ["The Rule"])

        pack = copy_pack(self.tmp)
        skill_path = pack / "skills" / "lazy-senior-dev" / "SKILL.md"
        text = skill_path.read_text(encoding="utf-8")
        self.assertIn("\n## The Rule\n", text)
        skill_path.write_text(
            text.replace("\n## The Rule\n", "\n  ## The Rule\n", 1),
            encoding="utf-8",
            newline="\n",
        )
        report = lint_pack(pack, check_index=False)
        self.assertTrue(report.ok, [issue.format() for issue in report.errors])

    def test_unicode_line_separator_not_split_in_body(self) -> None:
        data, body = parse_frontmatter("---\na: 1\n---\nline1\u2028line2\n")
        self.assertEqual(data["a"], 1)
        self.assertEqual(body, "line1\u2028line2\n")
        data, body = parse_frontmatter("---\na: 1\n---\npara1\u2029para2\n")
        self.assertEqual(data["a"], 1)
        self.assertEqual(body, "para1\u2029para2\n")

    def test_index_with_utf8_bom_is_readable(self) -> None:
        pack = copy_pack(self.tmp)
        index_path = pack / INDEX_FILENAME
        raw = index_path.read_bytes()
        index_path.write_bytes(b"\xef\xbb\xbf" + raw)
        data, error = read_index(pack)
        self.assertIsNone(error)
        self.assertIsNotNone(data)
        self.assertEqual(data["count"], 20)
        # lint_pack compares parsed JSON, so a BOM is fine once it is readable.
        report = lint_pack(pack)
        self.assertTrue(report.ok, [issue.format() for issue in report.errors])
        self.assertTrue(report.index_ok)

    def test_comment_before_first_block_list_item(self) -> None:
        data, _ = parse_frontmatter(
            "---\ntags:\n  # comment\n  - a\n  - b\n---\n"
        )
        self.assertEqual(data["tags"], ["a", "b"])
        data, _ = parse_frontmatter(
            "---\ntags:\n\n  # comment\n\n  - a # inline\n  # between\n  - b\nversion: 1.0.0\n---\n"
        )
        self.assertEqual(data["tags"], ["a", "b"])
        self.assertEqual(data["version"], "1.0.0")

    def test_indentless_block_list_items_parse(self) -> None:
        data, body = parse_frontmatter(
            "---\ntags:\n- alpha\n- beta\nversion: 1.0.0\n---\nbody\n"
        )
        self.assertEqual(data["tags"], ["alpha", "beta"])
        self.assertEqual(data["version"], "1.0.0")
        self.assertEqual(body, "body\n")
        data, _ = parse_frontmatter(
            "---\ntags:\n# comment between\n- \"a # b\"\n- c # inline\nsteps:\n- 1\n- 2\n---\n"
        )
        self.assertEqual(data["tags"], ["a # b", "c"])
        self.assertEqual(data["steps"], [1, 2])
        data, _ = parse_frontmatter("---\ntags:\n  - a\n  - b\n---\n")
        self.assertEqual(data["tags"], ["a", "b"])
        with self.assertRaisesRegex(FrontmatterError, "nested list items"):
            parse_frontmatter("---\ntags:\n- a\n  - b\n---\n")


class CliRobustnessRegressionTests(unittest.TestCase):
    """P1/P2 CLI, encoding, KEEL_ROOT, bench, and scaffold regressions."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def _run_keel_bytes(
        self, pack: Path, args: list[str], encoding: str = "cp1254"
    ) -> subprocess.CompletedProcess[bytes]:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = encoding
        env["PYTHONUTF8"] = "0"
        env.pop("KEEL_ROOT", None)
        return subprocess.run(
            [sys.executable, "-m", "keel", "--root", str(pack), *args],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            timeout=60,
        )

    def test_cp1254_pipe_handles_emoji_bom_and_invalid_names_cleanly(self) -> None:
        pack = copy_pack(self.tmp)
        skill_path = pack / "skills" / "lazy-senior-dev" / "SKILL.md"
        text = skill_path.read_text(encoding="utf-8")
        lines = text.split("\n")
        for index, line in enumerate(lines):
            if line.startswith("description:"):
                lines[index] = (
                    'description: "Apply YAGNI discipline with rocket \U0001f680, '
                    'caf\u00e9, and enough words to stay a valid skill description."'
                )
                break
        skill_path.write_bytes(
            b"\xef\xbb\xbf" + "\n".join(lines).encode("utf-8")
        )

        listed = self._run_keel_bytes(pack, ["list"])
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertNotIn(b"Traceback", listed.stdout + listed.stderr)
        self.assertEqual(listed.stderr, b"")
        listed_text = listed.stdout.decode("cp1254", errors="replace")
        self.assertIn("lazy-senior-dev", listed_text)
        self.assertIn("?", listed_text)  # unencodable emoji was replaced

        shown = self._run_keel_bytes(pack, ["show", "lazy-senior-dev"])
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertNotIn(b"Traceback", shown.stdout + shown.stderr)
        self.assertNotIn(b"\xef\xbb\xbf", shown.stdout)
        self.assertIn(b"# Lazy Senior Dev", shown.stdout)

        dest = self.tmp / "pipe-dest"
        installed = self._run_keel_bytes(
            pack, ["install", "all", "--target", "claude", "--dest", str(dest)]
        )
        self.assertEqual(installed.returncode, 0, installed.stderr)
        self.assertNotIn(b"Traceback", installed.stdout + installed.stderr)
        installed_text = installed.stdout.decode("cp1254", errors="replace")
        self.assertEqual(len([l for l in installed_text.splitlines() if l.startswith("wrote ")]), 20)
        self.assertIn("Installed 20 skill(s)", installed_text)
        self.assertEqual(len(_files_under(dest / ".claude" / "skills")), 20)
        written = (dest / ".claude" / "skills" / "lazy-senior-dev" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("\U0001f680", written)

        # An invalid non-ASCII slug must fail cleanly with zero writes, even
        # when stderr is a cp1254 pipe and cannot encode the name.
        bad_pack = copy_pack(self.tmp / "bad-pack")
        _rewrite_frontmatter_name(
            bad_pack / "skills" / "test-before-claim" / "SKILL.md",
            json.dumps("caf\u00e9-\U0001f680"),
        )
        bad_dest = self.tmp / "bad-dest"
        rejected = self._run_keel_bytes(
            bad_pack, ["install", "all", "--target", "claude", "--dest", str(bad_dest)]
        )
        self.assertEqual(rejected.returncode, 1)
        self.assertNotIn(b"Traceback", rejected.stdout + rejected.stderr)
        self.assertEqual(rejected.stdout, b"")
        rejected_err = rejected.stderr.decode("cp1254", errors="replace")
        self.assertTrue(rejected_err.startswith("keel: error:"), rejected_err)
        self.assertFalse(bad_dest.exists())

    def test_broken_pipe_returns_zero_without_stderr(self) -> None:
        class BrokenOut:
            def write(self, _text: str) -> int:
                raise BrokenPipeError(32, "Broken pipe")

            def flush(self) -> None:
                pass

        err = io.StringIO()
        with mock.patch.object(sys, "stdout", BrokenOut()), redirect_stderr(err):
            code = main(["--root", str(REPO_ROOT), "list"])
        self.assertEqual(code, 0)
        self.assertEqual(err.getvalue(), "")

    def test_keel_root_invalid_fails_loudly_and_valid_is_honored(self) -> None:
        missing = self.tmp / "does-not-exist"
        with mock.patch.dict(os.environ, {"KEEL_ROOT": str(missing)}):
            with self.assertRaisesRegex(KeelError, "KEEL_ROOT"):
                find_pack_root()
            code, out, err = run_cli(["lint"])
            self.assertEqual(code, 1)
            self.assertEqual(out, "")
            self.assertIn("KEEL_ROOT", err)
            self.assertNotIn("Traceback", err)
        self.assertFalse(missing.exists())

        not_a_pack = self.tmp / "empty-dir"
        not_a_pack.mkdir()
        with mock.patch.dict(os.environ, {"KEEL_ROOT": str(not_a_pack)}):
            with self.assertRaisesRegex(KeelError, "is not a keel-skills pack"):
                find_pack_root()

        pack = copy_pack(self.tmp / "env-pack")
        scaffold_skill(pack, "extra-skill")
        index_text = (pack / INDEX_FILENAME).read_text(encoding="utf-8")
        self.assertIn("extra-skill", index_text)
        with mock.patch.dict(os.environ, {"KEEL_ROOT": str(pack)}):
            self.assertEqual(find_pack_root(), pack.resolve())
            code, out, err = run_cli(["list", "--json"])
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(len(payload), 21)
        self.assertIn("extra-skill", [item["name"] for item in payload])

    def test_bench_handles_overflow_budget_and_bad_root_without_traceback(self) -> None:
        script = REPO_ROOT / "scripts" / "bench_prompts.py"
        env = os.environ.copy()
        env.pop("KEEL_ROOT", None)
        overflow = subprocess.run(
            [sys.executable, str(script), "--budget", "1e308k"],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(overflow.returncode, 2)
        self.assertIn("too large", overflow.stderr)
        self.assertNotIn("Traceback", overflow.stderr)
        self.assertNotIn("OverflowError", overflow.stderr)

        huge = subprocess.run(
            [sys.executable, str(script), "--root", str(REPO_ROOT), "--budget", "1e300m"],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(huge.returncode, 0, huge.stderr)
        self.assertIn("FITS", huge.stdout)
        self.assertNotIn("Traceback", huge.stderr)

        bad_root = subprocess.run(
            [sys.executable, str(script), "--root", str(self.tmp / "no-such-pack")],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(bad_root.returncode, 1)
        self.assertEqual(bad_root.stdout, "")
        self.assertTrue(bad_root.stderr.startswith("bench_prompts.py: error:"), bad_root.stderr)
        self.assertNotIn("Traceback", bad_root.stderr)
        self.assertNotIn("KeelError", bad_root.stderr)

    def test_scaffold_reserved_device_names_and_length_message(self) -> None:
        pack = copy_pack(self.tmp)
        for name in ("con", "prn", "aux", "nul", "com1", "lpt9"):
            with self.subTest(name=name):
                code, out, err = run_cli(["--root", pack, "new", name])
                self.assertEqual(code, 1)
                self.assertEqual(out, "")
                self.assertIn("is reserved", err)
                self.assertNotIn("Traceback", err)
        code, out, err = run_cli(["--root", pack, "new", "a"])
        self.assertEqual(code, 1)
        self.assertIn("1 characters; required 2-64 characters", err)
        # None of the rejected attempts changed the pack.
        self.assertTrue(lint_pack(pack).ok)

    def test_scaffold_rolls_back_when_index_write_fails(self) -> None:
        pack = copy_pack(self.tmp)
        index_before = (pack / INDEX_FILENAME).read_text(encoding="utf-8")
        skill_dir = pack / "skills" / "extra-skill"
        with mock.patch("keel.scaffold.write_index", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                scaffold_skill(pack, "extra-skill")
        # A failed catalog rebuild must not leave an orphaned skill directory
        # or a half-updated index behind.
        self.assertFalse(skill_dir.exists())
        self.assertEqual((pack / INDEX_FILENAME).read_text(encoding="utf-8"), index_before)
        self.assertTrue(lint_pack(pack).ok)
        # Retrying after the transient failure succeeds and indexes the skill.
        skill_path, count = scaffold_skill(pack, "extra-skill")
        self.assertEqual(count, 21)
        self.assertEqual(skill_path, skill_dir / "SKILL.md")
        self.assertTrue(skill_path.is_file())
        index, error = read_index(pack)
        self.assertIsNone(error)
        self.assertIn("extra-skill", [entry["name"] for entry in index["skills"]])

    def test_scaffold_rolls_back_when_starter_write_fails(self) -> None:
        pack = copy_pack(self.tmp)
        skill_dir = pack / "skills" / "extra-skill"
        with mock.patch("pathlib.Path.write_text", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                scaffold_skill(pack, "extra-skill")
        # Failing before SKILL.md exists must still remove the new directory so
        # a retry is not blocked by an empty "already exists" skill folder.
        self.assertFalse(skill_dir.exists())
        self.assertTrue(lint_pack(pack).ok)
        skill_path, count = scaffold_skill(pack, "extra-skill")
        self.assertEqual(count, 21)
        self.assertEqual(skill_path, skill_dir / "SKILL.md")
        self.assertTrue(skill_path.is_file())


class EmptyPackStatsTests(unittest.TestCase):
    def test_compute_stats_reports_a_clear_error_for_an_empty_pack(self) -> None:
        from keel.catalog import KeelError

        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp)
            (pack / "skills").mkdir()
            with self.assertRaises(KeelError) as ctx:
                compute_stats(pack)
            self.assertIn("no skills found", str(ctx.exception))

    def test_zero_skill_pack_stats_report_zero_overhead(self) -> None:
        from keel.stats import PackStats, TargetCost, format_stats_text
        from keel.targets import get_target

        targets = {
            name: TargetCost(
                target=name,
                layout=get_target(name).layout,
                rendered_tokens=0,
                overhead_tokens=0,
                avg_overhead_per_skill=0.0,
            )
            for name in TARGET_NAMES
        }
        stats = PackStats(count=0, canonical_tokens=0, body_tokens=0, skills=(), targets=targets)

        payload = stats.to_dict()
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["skills"], [])
        for name in TARGET_NAMES:
            self.assertEqual(payload["targets"][name]["avg_overhead_per_skill"], 0)
        text = format_stats_text(stats)
        self.assertIn("Keel stats: 0 skills", text)
        self.assertIn("TOTAL", text)


class FrontmatterScalarAndFlowEdgeTests(unittest.TestCase):
    """Documented scalar and flow-sequence edge cases that had no coverage."""

    def parse(self, frontmatter: str) -> dict:
        data, _ = parse_frontmatter(f"---\n{frontmatter}---\n")
        return data

    def test_empty_inline_list_parses_to_empty_list(self) -> None:
        self.assertEqual(self.parse("tags: []\n"), {"tags": []})
        self.assertEqual(self.parse("tags: [[], [a, b]]\n"), {"tags": [[], ["a", "b"]]})

    def test_plain_null_forms_parse_to_none(self) -> None:
        data = self.parse("a: null\nb: ~\nc: NULL\nd: Null\n")
        self.assertEqual(data, {"a": None, "b": None, "c": None, "d": None})

    def test_plain_floats_and_integers_parse_as_numbers(self) -> None:
        data = self.parse("a: 1.5\nb: -0.25\nc: .5\nd: 2.\ne: +3\nf: 0\ng: 007\n")
        self.assertEqual(data["a"], 1.5)
        self.assertEqual(data["b"], -0.25)
        self.assertEqual(data["c"], 0.5)
        self.assertEqual(data["d"], 2.0)
        self.assertIsInstance(data["a"], float)
        self.assertEqual(data["e"], 3)
        self.assertIsInstance(data["e"], int)
        self.assertEqual(data["f"], 0)
        # YAML 1.2 has no leading-zero octal form, so "007" stays a string.
        self.assertEqual(data["g"], "007")

    def test_block_list_items_use_the_same_scalar_rules(self) -> None:
        data = self.parse("items:\n  - []\n  - null\n  - ~\n  - 1.5\n  - plain\n")
        self.assertEqual(data["items"], [[], None, None, 1.5, "plain"])

    def test_reserved_yaml_indicators_are_rejected_as_plain_scalars(self) -> None:
        for token in ("!tag", "&anchor value", "*alias", "@foo", "`foo", "%TAG"):
            with self.subTest(token=token), self.assertRaisesRegex(
                FrontmatterError, "unsupported YAML syntax"
            ):
                self.parse(f"key: {token}\n")

    def test_unterminated_single_quoted_scalar_is_rejected(self) -> None:
        with self.assertRaisesRegex(FrontmatterError, "unterminated single-quoted string"):
            self.parse("name: 'oops\n")

    def test_unterminated_inline_list_is_rejected(self) -> None:
        with self.assertRaisesRegex(FrontmatterError, "unterminated inline list"):
            self.parse("tags: [a, b\n")

    def test_malformed_inline_lists_raise_clear_errors(self) -> None:
        for value, message in (
            ("[a]]", "unbalanced brackets"),
            ("[[a, b]", "unbalanced brackets"),
            ('[a, "b]', "unterminated quote"),
        ):
            with self.subTest(value=value), self.assertRaisesRegex(FrontmatterError, message):
                self.parse(f"tags: {value}\n")

    def test_folded_block_keeps_leading_blank_lines(self) -> None:
        self.assertEqual(self.parse("text: >\n\n  hello\n  world\n")["text"], "\nhello world\n")
        self.assertEqual(
            self.parse("text: >\n\n\n  hello\n  world\n")["text"], "\n\nhello world\n"
        )

    def test_folded_block_strip_chomping_removes_trailing_newline(self) -> None:
        self.assertEqual(self.parse("text: >-\n  hello\n  world\n")["text"], "hello world")


class FrontmatterDocumentLayoutEdgeTests(unittest.TestCase):
    """BOM, comments, blank lines and block-list error paths in the parser."""

    def parse(self, frontmatter: str) -> dict:
        data, _ = parse_frontmatter(f"---\n{frontmatter}---\n")
        return data

    def test_leading_bom_is_stripped_before_the_opening_delimiter(self) -> None:
        data, body = parse_frontmatter("\ufeff---\nname: demo\n---\nBody\n")
        self.assertEqual(data, {"name": "demo"})
        self.assertEqual(body, "Body\n")

    def test_blank_and_comment_lines_inside_frontmatter_are_ignored(self) -> None:
        data = self.parse("\n# leading comment\nname: demo\n\n   # indented comment\ntags: [a]\n")
        self.assertEqual(data, {"name": "demo", "tags": ["a"]})

    def test_blank_and_comment_lines_between_block_list_items_are_skipped(self) -> None:
        data = self.parse("tags:\n  - a\n\n  # note\n  - b\n")
        self.assertEqual(data["tags"], ["a", "b"])

    def test_single_quoted_items_in_inline_list_unescape_doubled_quotes(self) -> None:
        data = self.parse("tags: ['it''s', 'plain', \"quoted\"]\n")
        self.assertEqual(data["tags"], ["it's", "plain", "quoted"])

    def test_tab_indented_comment_between_block_list_items_is_rejected(self) -> None:
        with self.assertRaisesRegex(FrontmatterError, "tabs cannot be used for indentation"):
            self.parse("tags:\n  - a\n\t# note\n  - b\n")

    def test_block_list_item_with_no_value_is_rejected(self) -> None:
        # A dash followed by only spaces is recognised as an empty list item...
        with self.assertRaisesRegex(FrontmatterError, "empty list item"):
            self.parse("tags:\n  - a\n  -   \n  - b\n")
        # ...while a bare dash without the "- " marker is not a list item and
        # surfaces as stray indentation instead of being silently dropped.
        with self.assertRaisesRegex(FrontmatterError, "unexpected indentation"):
            self.parse("tags:\n  - a\n  -\n  - b\n")


if __name__ == "__main__":
    unittest.main()
