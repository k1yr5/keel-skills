"""Lint rules for Keel skills and the generated skills.json index."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .catalog import (
    DESCRIPTION_MAX_LENGTH,
    DESCRIPTION_MIN_LENGTH,
    INDEX_FILENAME,
    MAX_TAGS,
    MIN_ANTI_PATTERNS,
    MIN_CHECKLIST_ITEMS,
    MIN_EXAMPLE_CHARS,
    MIN_PROCEDURE_STEPS,
    MIN_RULE_CHARS,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
    NAME_RE,
    NAME_RULE_TEXT,
    REQUIRED_FRONTMATTER,
    REQUIRED_SECTIONS,
    SKILL_FILENAME,
    SKILLS_DIRNAME,
    TAG_RE,
    TOKEN_MAX_THRESHOLD,
    TOKEN_WARN_THRESHOLD,
    VERSION_RE,
    WHEN_TO_USE_MAX_LENGTH,
    WHEN_TO_USE_MIN_LENGTH,
    Skill,
    build_index,
    extract_sections,
    read_index,
)
from .frontmatter import (
    FrontmatterError,
    canonical_skill_text,
    estimate_tokens,
    parse_frontmatter,
)

_NUMBERED_RE = re.compile(r"^([0-9]+)\.\s+\S")
_CHECKBOX_RE = re.compile(r"^- \[ \] \S")


@dataclass(frozen=True)
class LintIssue:
    severity: str  # "error" or "warning"
    code: str
    subject: str
    message: str

    def format(self) -> str:
        return f"{self.severity.upper()} [{self.code}] {self.subject}: {self.message}"


@dataclass(frozen=True)
class LintSkillSummary:
    directory: str
    name: str
    version: str
    tokens: int
    errors: int
    warnings: int


@dataclass
class LintReport:
    root: Path
    issues: list[LintIssue] = field(default_factory=list)
    skills: list[LintSkillSummary] = field(default_factory=list)
    total_tokens: int = 0
    index_checked: bool = False
    index_ok: bool = False

    @property
    def errors(self) -> list[LintIssue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[LintIssue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "root": str(self.root),
            "count": len(self.skills),
            "total_tokens": self.total_tokens,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "index_checked": self.index_checked,
            "index_ok": self.index_ok,
            "skills": [
                {
                    "name": item.name,
                    "directory": item.directory,
                    "version": item.version,
                    "tokens": item.tokens,
                    "errors": item.errors,
                    "warnings": item.warnings,
                }
                for item in self.skills
            ],
            "issues": [
                {
                    "severity": issue.severity,
                    "code": issue.code,
                    "subject": issue.subject,
                    "message": issue.message,
                }
                for issue in self.issues
            ],
        }


def _lines_outside_fences(content: str) -> list[str]:
    """Return content lines that are not inside fenced code blocks."""

    out: list[str] = []
    fence: tuple[str, int] | None = None
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    for line in normalized.split("\n"):
        # Four or more leading spaces (or a tab) start an indented code block,
        # not a fence, matching CommonMark and the exporter's fence parser.
        indent = len(line) - len(line.lstrip(" "))
        stripped = line[indent:]
        marker: tuple[str, int] | None = None
        if indent <= 3 and (stripped.startswith("```") or stripped.startswith("~~~")):
            char = stripped[0]
            length = len(stripped) - len(stripped.lstrip(char))
            # CommonMark forbids backticks in a backtick fence's info string, so a
            # line such as ```inline``` is an inline code span, not a fence opener.
            # Mirrors keel.targets._code_fence so lint and export agree.
            if not (char == "`" and "`" in stripped[length:]):
                marker = (char, length)
        if marker is not None:
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and marker[1] >= fence[1]:
                if stripped[marker[1] :].strip() == "":
                    fence = None
            continue
        if fence is None:
            out.append(line)
    return out


def _numbered_items(content: str) -> list[int]:
    numbers: list[int] = []
    for line in _lines_outside_fences(content):
        match = _NUMBERED_RE.match(line)
        if match:
            numbers.append(int(match.group(1)))
    return numbers


def _bullet_count(content: str) -> int:
    return sum(
        1
        for line in _lines_outside_fences(content)
        if line.startswith("- ") and line[2:].strip()
    )


def _checkbox_count(content: str) -> int:
    return sum(
        1 for line in _lines_outside_fences(content) if _CHECKBOX_RE.match(line)
    )


def lint_pack(root: Path | str, check_index: bool = True) -> LintReport:
    """Lint every skill under ``root/skills`` and optionally verify skills.json."""

    root_path = Path(root).expanduser().resolve()
    report = LintReport(root=root_path)

    def add(severity: str, code: str, subject: str, message: str) -> None:
        report.issues.append(LintIssue(severity, code, subject, message))

    def error(code: str, subject: str, message: str) -> None:
        add("error", code, subject, message)

    def warn(code: str, subject: str, message: str) -> None:
        add("warning", code, subject, message)

    skills_dir = root_path / SKILLS_DIRNAME
    if not skills_dir.is_dir():
        error("missing-skills-dir", "skills", f"no skills/ directory found under {root_path}")
        report.skills = []
        return report

    entries = sorted(skills_dir.iterdir(), key=lambda p: p.name)
    if not entries:
        error("no-skills", "skills", "skills/ is empty; at least one skill is required")

    parsed: list[Skill] = []
    declared: dict[str, str] = {}
    summaries: list[LintSkillSummary] = []

    for entry in entries:
        subject = entry.name
        if not entry.is_dir():
            error(
                "unexpected-entry",
                subject,
                "unexpected file in skills/; every skill must be a directory with SKILL.md",
            )
            continue
        skill_file = entry / SKILL_FILENAME
        if not skill_file.is_file():
            error("missing-skill-file", subject, f"missing {SKILL_FILENAME}")
            summaries.append(LintSkillSummary(subject, subject, "-", 0, 1, 0))
            continue
        try:
            raw = skill_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            error("read-error", subject, f"could not read {SKILL_FILENAME} as UTF-8: {exc}")
            summaries.append(LintSkillSummary(subject, subject, "-", 0, 1, 0))
            continue

        canonical_raw = canonical_skill_text(raw)
        tokens = estimate_tokens(canonical_raw)
        try:
            data, body = parse_frontmatter(canonical_raw)
        except FrontmatterError as exc:
            error("frontmatter", subject, str(exc))
            summaries.append(LintSkillSummary(subject, subject, "-", tokens, 1, 0))
            continue

        def skill_error(code: str, message: str) -> None:
            error(code, subject, message)

        def skill_warn(code: str, message: str) -> None:
            warn(code, subject, message)

        for missing in REQUIRED_FRONTMATTER:
            if missing not in data:
                skill_error("missing-field", f"frontmatter is missing required field {missing!r}")
        for key in data:
            if key not in REQUIRED_FRONTMATTER:
                skill_error(
                    "unknown-field",
                    f"unknown frontmatter field {key!r}; allowed fields: "
                    + ", ".join(REQUIRED_FRONTMATTER),
                )

        # name
        name_value = data.get("name")
        name = ""
        if "name" in data:
            if not isinstance(name_value, str) or not name_value:
                skill_error("name-type", "'name' must be a non-empty string")
            else:
                name = name_value
                if not NAME_RE.match(name):
                    skill_error(
                        "name-format",
                        f"name {name!r} must be {NAME_RULE_TEXT}",
                    )
                if not (NAME_MIN_LENGTH <= len(name) <= NAME_MAX_LENGTH):
                    skill_error(
                        "name-length",
                        f"name is {len(name)} chars; required {NAME_MIN_LENGTH}-{NAME_MAX_LENGTH}",
                    )
                if name != subject:
                    skill_error(
                        "name-mismatch",
                        f"frontmatter name {name!r} does not match directory {subject!r}",
                    )
                if name in declared:
                    skill_error(
                        "duplicate-name",
                        f"duplicate skill name {name!r}; already declared by {declared[name]!r}",
                    )
                else:
                    declared[name] = subject

        # description
        description = data.get("description")
        if "description" in data:
            if not isinstance(description, str):
                skill_error("description-type", "'description' must be a string")
            else:
                if "\n" in description or "\r" in description:
                    skill_error("description-format", "'description' must be a single line")
                # Measure the raw value exactly as the index and agents see it;
                # do not trim padding that would still be serialized elsewhere.
                desc_len = len(description)
                if not (DESCRIPTION_MIN_LENGTH <= desc_len <= DESCRIPTION_MAX_LENGTH):
                    skill_error(
                        "description-length",
                        f"description is {desc_len} chars; required "
                        f"{DESCRIPTION_MIN_LENGTH}-{DESCRIPTION_MAX_LENGTH}",
                    )

        # when_to_use
        when = data.get("when_to_use")
        if "when_to_use" in data:
            if not isinstance(when, str):
                skill_error("when-to-use-type", "'when_to_use' must be a string")
            else:
                if "\n" in when or "\r" in when:
                    skill_error("when-to-use-format", "'when_to_use' must be a single line")
                when_len = len(when)
                if when_len < WHEN_TO_USE_MIN_LENGTH:
                    skill_error(
                        "when-to-use-length",
                        f"when_to_use is {when_len} chars; required at least {WHEN_TO_USE_MIN_LENGTH}",
                    )
                elif when_len > WHEN_TO_USE_MAX_LENGTH:
                    skill_error(
                        "when-to-use-length",
                        f"when_to_use is {when_len} chars; required at most {WHEN_TO_USE_MAX_LENGTH}",
                    )

        # tags
        tags = data.get("tags")
        if "tags" in data:
            if not isinstance(tags, list):
                skill_error("tags-type", "'tags' must be a list, e.g. [debugging, tests]")
            else:
                if not tags:
                    skill_error("tags-empty", "'tags' must contain at least one tag")
                if len(tags) > MAX_TAGS:
                    skill_error("tags-count", f"{len(tags)} tags given; maximum is {MAX_TAGS}")
                seen_tags: set[str] = set()
                for tag in tags:
                    if not isinstance(tag, str):
                        skill_error("tag-type", f"tag {tag!r} must be a string")
                        continue
                    if not TAG_RE.match(tag):
                        skill_error(
                            "tag-format",
                            f"tag {tag!r} must be lowercase letters, digits, and single hyphens",
                        )
                    if tag in seen_tags:
                        skill_error("tag-duplicate", f"duplicate tag {tag!r}")
                    seen_tags.add(tag)

        # version
        version_value = data.get("version")
        version = ""
        if "version" in data:
            if not isinstance(version_value, str):
                skill_error(
                    "version-type",
                    "'version' must be a quoted semantic version such as \"1.0.0\"",
                )
            else:
                version = version_value
                if not VERSION_RE.match(version):
                    skill_error(
                        "version-format",
                        f"version {version!r} is not semantic versioning (for example 1.0.0)",
                    )

        # Build a Skill for the catalog even if some later checks fail.
        skill = Skill(
            directory=subject,
            rel_path=f"{SKILLS_DIRNAME}/{subject}/{SKILL_FILENAME}",
            path=skill_file,
            raw=canonical_raw,
            frontmatter=data,
            body=body,
            tokens=tokens,
        )
        parsed.append(skill)

        # Body and required sections.
        if not body.strip():
            skill_error("empty-body", "skill body is empty")
        else:
            sections, order, duplicates = extract_sections(body)
            for dup in sorted(set(duplicates)):
                skill_error("duplicate-section", f"section '## {dup}' appears more than once")
            for required in REQUIRED_SECTIONS:
                if required not in sections:
                    skill_error("missing-section", f"missing required section '## {required}'")
            required_seen = [title for title in order if title in REQUIRED_SECTIONS]
            expected_order = [title for title in REQUIRED_SECTIONS if title in sections]
            if required_seen != expected_order:
                skill_warn(
                    "section-order",
                    "required sections are out of order; recommended order: "
                    + ", ".join(REQUIRED_SECTIONS),
                )
            for title in order:
                if title not in REQUIRED_SECTIONS:
                    skill_warn(
                        "extra-section",
                        f"extra section '## {title}' is not part of the standard five sections",
                    )

            if "The Rule" in sections and len(sections["The Rule"]) < MIN_RULE_CHARS:
                skill_error(
                    "rule-too-short",
                    f"'The Rule' is {len(sections['The Rule'])} chars; "
                    f"write at least {MIN_RULE_CHARS}",
                )
            if "Procedure" in sections:
                numbers = _numbered_items(sections["Procedure"])
                if len(numbers) < MIN_PROCEDURE_STEPS:
                    skill_error(
                        "procedure-numbered",
                        f"'Procedure' has {len(numbers)} numbered step(s); "
                        f"require at least {MIN_PROCEDURE_STEPS}",
                    )
                elif numbers != list(range(1, len(numbers) + 1)):
                    skill_error(
                        "procedure-numbering",
                        "numbered steps in 'Procedure' must run 1, 2, 3, ... without gaps; "
                        f"found {numbers}",
                    )
            if "Anti-patterns" in sections:
                bullets = _bullet_count(sections["Anti-patterns"])
                if bullets < MIN_ANTI_PATTERNS:
                    skill_error(
                        "anti-patterns-count",
                        f"'Anti-patterns' has {bullets} bullet(s); require at least "
                        f"{MIN_ANTI_PATTERNS}",
                    )
            if "Checklist" in sections:
                boxes = _checkbox_count(sections["Checklist"])
                if boxes < MIN_CHECKLIST_ITEMS:
                    skill_error(
                        "checklist-items",
                        f"'Checklist' has {boxes} unchecked item(s) ('- [ ]'); "
                        f"require at least {MIN_CHECKLIST_ITEMS}",
                    )
            if "Example" in sections:
                example_len = len(sections["Example"].strip())
                if example_len < MIN_EXAMPLE_CHARS:
                    skill_error(
                        "example-too-short",
                        f"'Example' is {example_len} chars; require at least {MIN_EXAMPLE_CHARS}",
                    )

        # Token budget.
        if tokens > TOKEN_MAX_THRESHOLD:
            skill_error(
                "token-budget",
                f"estimated {tokens} tokens; hard maximum is {TOKEN_MAX_THRESHOLD}",
            )
        elif tokens > TOKEN_WARN_THRESHOLD:
            skill_warn(
                "token-budget",
                f"estimated {tokens} tokens; recommended maximum is {TOKEN_WARN_THRESHOLD}",
            )

        skill_errors = sum(1 for issue in report.issues if issue.subject == subject and issue.severity == "error")
        skill_warnings = sum(1 for issue in report.issues if issue.subject == subject and issue.severity == "warning")
        summaries.append(
            LintSkillSummary(
                directory=subject,
                name=name or subject,
                version=version or "-",
                tokens=tokens,
                errors=skill_errors,
                warnings=skill_warnings,
            )
        )

    report.skills = summaries
    report.total_tokens = sum(item.tokens for item in summaries)

    if check_index:
        report.index_checked = True
        expected = build_index(parsed)
        existing, read_error = read_index(root_path)
        if read_error is not None:
            error("index-missing", INDEX_FILENAME, f"{read_error}; run 'keel index'")
        elif existing != expected:
            error(
                "index-stale",
                INDEX_FILENAME,
                "index is out of date with skills/; run 'keel index' "
                "(or 'keel lint --fix-index')",
            )
        else:
            report.index_ok = True

    return report


__all__ = ["LintIssue", "LintReport", "LintSkillSummary", "lint_pack"]
