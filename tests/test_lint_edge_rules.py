"""Untested lint edges: step numbering gaps, tag list bounds, multi-line
metadata, section order, minimum lengths, and unreadable catalog entries."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.lint import lint_pack  # noqa: E402

VALID_SKILL = '''---
name: sample-skill
description: "Sample skill used to exercise lint rules without any unrelated findings."
when_to_use: "Use when a test needs a minimal lint-clean skill in a temporary pack."
tags: [sample, testing]
version: "1.0.0"
---

# Sample Skill

## The Rule

Always keep the sample rule long enough to satisfy the forty character minimum.

## Procedure

1. First step of the sample procedure.
2. Second step of the sample procedure.
3. Third step of the sample procedure.

## Anti-patterns

- Skipping the first concrete sample step.
- Writing vague advice that nobody can verify.
- Ignoring the checklist below.

## Checklist

- [ ] The first checklist item can be verified.
- [ ] The second checklist item can be verified.
- [ ] The third checklist item can be verified.
- [ ] The fourth checklist item can be verified.

## Example

Task: demonstrate the sample skill.
Without sample-skill: nothing is checked.
With sample-skill: every step is verified.
Verified by: running the unit test suite.
'''

DESCRIPTION_LINE = (
    'description: "Sample skill used to exercise lint rules without any unrelated findings."'
)
WHEN_LINE = (
    'when_to_use: "Use when a test needs a minimal lint-clean skill in a temporary pack."'
)
RULE_TEXT = (
    "Always keep the sample rule long enough to satisfy the forty character minimum."
)
EXAMPLE_TEXT = (
    "Task: demonstrate the sample skill.\n"
    "Without sample-skill: nothing is checked.\n"
    "With sample-skill: every step is verified.\n"
    "Verified by: running the unit test suite."
)


def make_pack(tmp: Path, text: str = VALID_SKILL) -> Path:
    """Write a one-skill pack containing ``text`` under ``tmp``."""

    pack = tmp / "pack"
    skill_dir = pack / "skills" / "sample-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(text, encoding="utf-8", newline="\n")
    return pack


def issue_codes(report) -> set[str]:
    return {issue.code for issue in report.issues}


class LintProcedureEdgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def test_fixture_pack_is_clean_before_edits(self) -> None:
        report = lint_pack(make_pack(self.tmp), check_index=False)
        self.assertEqual([i.format() for i in report.issues], [])
        self.assertTrue(report.ok)

    def test_step_numbering_gap_is_reported_apart_from_step_count(self) -> None:
        text = VALID_SKILL.replace(
            "3. Third step of the sample procedure.",
            "4. Third step of the sample procedure.",
        )
        report = lint_pack(make_pack(self.tmp, text), check_index=False)
        self.assertFalse(report.ok)
        self.assertEqual([i.code for i in report.issues], ["procedure-numbering"])
        issue = report.issues[0]
        self.assertEqual(issue.severity, "error")
        self.assertEqual(issue.subject, "sample-skill")
        self.assertIn("found [1, 2, 4]", issue.message)

    def test_numbered_lines_inside_code_fence_do_not_count_as_steps(self) -> None:
        fenced = (
            "```text\n"
            "1. echoed inside fence\n"
            "2. echoed inside fence\n"
            "3. echoed inside fence\n"
            "```"
        )
        text = VALID_SKILL.replace(
            "3. Third step of the sample procedure.", fenced
        )
        report = lint_pack(make_pack(self.tmp, text), check_index=False)
        self.assertFalse(report.ok)
        self.assertEqual([i.code for i in report.issues], ["procedure-numbered"])
        self.assertIn("has 2 numbered step(s)", report.issues[0].message)


class LintFrontmatterEdgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def test_duplicate_tag_and_tag_count_over_limit_are_both_reported(self) -> None:
        text = VALID_SKILL.replace(
            "tags: [sample, testing]",
            "tags: [sample, testing, lint, pack, draft, extra, sample]",
        )
        report = lint_pack(make_pack(self.tmp, text), check_index=False)
        self.assertFalse(report.ok)
        self.assertEqual(
            sorted(issue_codes(report)), ["tag-duplicate", "tags-count"]
        )
        self.assertIn("7 tags given; maximum is 6", next(
            i.message for i in report.issues if i.code == "tags-count"
        ))
        self.assertIn("duplicate tag 'sample'", next(
            i.message for i in report.issues if i.code == "tag-duplicate"
        ))

    def test_empty_tags_list_is_reported(self) -> None:
        text = VALID_SKILL.replace("tags: [sample, testing]", "tags: []")
        report = lint_pack(make_pack(self.tmp, text), check_index=False)
        self.assertEqual([i.code for i in report.issues], ["tags-empty"])

    def test_multiline_description_and_when_to_use_are_rejected(self) -> None:
        text = VALID_SKILL.replace(
            DESCRIPTION_LINE,
            "description: |\n"
            "  Sample skill used to exercise lint rules\n"
            "  without any unrelated findings at all.",
        ).replace(
            WHEN_LINE,
            "when_to_use: |\n"
            "  Use when a test needs a minimal lint-clean skill\n"
            "  in a temporary pack.",
        )
        report = lint_pack(make_pack(self.tmp, text), check_index=False)
        self.assertFalse(report.ok)
        self.assertEqual(
            issue_codes(report), {"description-format", "when-to-use-format"}
        )
        self.assertEqual(len(report.errors), 2)


class LintSectionEdgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def test_out_of_order_required_sections_warn_but_still_pass(self) -> None:
        start_proc = VALID_SKILL.index("## Procedure")
        start_anti = VALID_SKILL.index("## Anti-patterns")
        start_check = VALID_SKILL.index("## Checklist")
        swapped = (
            VALID_SKILL[:start_proc]
            + VALID_SKILL[start_anti:start_check]
            + VALID_SKILL[start_proc:start_anti]
            + VALID_SKILL[start_check:]
        )
        report = lint_pack(make_pack(self.tmp, swapped), check_index=False)
        self.assertTrue(report.ok, [i.format() for i in report.errors])
        self.assertEqual(report.errors, [])
        self.assertEqual([i.code for i in report.warnings], ["section-order"])
        self.assertEqual(report.warnings[0].severity, "warning")
        self.assertIn(
            "The Rule, Procedure, Anti-patterns, Checklist, Example",
            report.warnings[0].message,
        )
        summary = report.skills[0]
        self.assertEqual(summary.errors, 0)
        self.assertEqual(summary.warnings, 1)

    def test_each_minimum_length_shortfall_is_reported_on_its_own(self) -> None:
        cases = {
            "rule-too-short": (
                VALID_SKILL.replace(RULE_TEXT, "Too short rule."),
                "'The Rule' is 15 chars; write at least 40",
            ),
            "anti-patterns-count": (
                VALID_SKILL.replace("- Ignoring the checklist below.\n", ""),
                "has 2 bullet(s); require at least 3",
            ),
            "checklist-items": (
                VALID_SKILL.replace(
                    "- [ ] The fourth checklist item can be verified.\n", ""
                ),
                "has 3 unchecked item(s)",
            ),
            "example-too-short": (
                VALID_SKILL.replace(EXAMPLE_TEXT, "Task: demo the sample skill."),
                "'Example' is 28 chars; require at least 80",
            ),
        }
        for expected_code, (text, message) in cases.items():
            with self.subTest(code=expected_code):
                case_tmp = self.tmp / expected_code
                case_tmp.mkdir()
                report = lint_pack(make_pack(case_tmp, text), check_index=False)
                self.assertFalse(report.ok)
                self.assertEqual([i.code for i in report.issues], [expected_code])
                self.assertIn(message, report.issues[0].message)

    def test_empty_bullets_do_not_satisfy_anti_patterns_minimum(self) -> None:
        bare = VALID_SKILL.replace(
            "- Skipping the first concrete sample step.\n"
            "- Writing vague advice that nobody can verify.\n"
            "- Ignoring the checklist below.\n",
            "- \n-   \n- \t\n",
        )
        report = lint_pack(make_pack(self.tmp, bare), check_index=False)
        self.assertFalse(report.ok)
        self.assertEqual([i.code for i in report.issues], ["anti-patterns-count"])
        self.assertIn("has 0 bullet(s); require at least 3", report.issues[0].message)

        one_real = bare.replace("- \t\n", "- One concrete anti-pattern with content.\n")
        report = lint_pack(make_pack(self.tmp / "one", one_real), check_index=False)
        self.assertEqual([i.code for i in report.issues], ["anti-patterns-count"])
        self.assertIn("has 1 bullet(s); require at least 3", report.issues[0].message)


class LintEntryEdgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def test_stray_file_and_skill_dir_without_skill_md_are_reported(self) -> None:
        pack = make_pack(self.tmp)
        (pack / "skills" / "notes.txt").write_text("hi\n", encoding="utf-8")
        (pack / "skills" / "empty-skill").mkdir()
        report = lint_pack(pack, check_index=False)
        self.assertFalse(report.ok)
        by_code = {issue.code: issue for issue in report.issues}
        self.assertEqual(set(by_code), {"missing-skill-file", "unexpected-entry"})
        self.assertEqual(by_code["missing-skill-file"].subject, "empty-skill")
        self.assertEqual(by_code["missing-skill-file"].message, "missing SKILL.md")
        self.assertEqual(by_code["unexpected-entry"].subject, "notes.txt")
        self.assertIn("unexpected file in skills/", by_code["unexpected-entry"].message)
        empty_summary = next(s for s in report.skills if s.directory == "empty-skill")
        self.assertEqual((empty_summary.tokens, empty_summary.errors), (0, 1))
        self.assertEqual(empty_summary.version, "-")

    def test_invalid_utf8_skill_file_is_a_read_error_not_a_crash(self) -> None:
        pack = make_pack(self.tmp)
        (pack / "skills" / "sample-skill" / "SKILL.md").write_bytes(
            b"---\nname: sample-skill\n\xff\xfe\n---\n"
        )
        report = lint_pack(pack, check_index=False)
        self.assertFalse(report.ok)
        self.assertEqual([i.code for i in report.issues], ["read-error"])
        self.assertIn("could not read SKILL.md as UTF-8", report.issues[0].message)
        summary = report.skills[0]
        self.assertEqual((summary.tokens, summary.errors, summary.version), (0, 1, "-"))


if __name__ == "__main__":
    unittest.main()
