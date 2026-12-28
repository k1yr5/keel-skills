"""Agent targets, skill adaptation, and single-file bundle export."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Iterable, Sequence

from . import __version__
from .catalog import KeelError, Skill


@dataclass(frozen=True)
class Target:
    name: str
    label: str
    kind: str  # "skill", "cursor", or "path"
    directory: str | None  # relative to the destination root; None for --path
    layout: str
    export_filename: str
    export_path_hint: str
    preamble: str


TARGETS: dict[str, Target] = {
    "claude": Target(
        name="claude",
        label="Claude Code",
        kind="skill",
        directory=".claude/skills",
        layout=".claude/skills/<name>/SKILL.md",
        export_filename="CLAUDE.md",
        export_path_hint="CLAUDE.md",
        preamble=(
            "Place this file at your project root as `CLAUDE.md` (or merge it into an "
            "existing `CLAUDE.md`)."
        ),
    ),
    "codex": Target(
        name="codex",
        label="Codex",
        kind="skill",
        directory=".agents/skills",
        layout=".agents/skills/<name>/SKILL.md",
        export_filename="AGENTS.md",
        export_path_hint="AGENTS.md",
        preamble=(
            "Place this file at your project root as `AGENTS.md` (or merge it into an "
            "existing `AGENTS.md`)."
        ),
    ),
    "opencode": Target(
        name="opencode",
        label="OpenCode",
        kind="skill",
        directory=".opencode/skills",
        layout=".opencode/skills/<name>/SKILL.md",
        export_filename="AGENTS.md",
        export_path_hint="AGENTS.md",
        preamble=(
            "Place this file at your project root as `AGENTS.md` (or merge it into an "
            "existing `AGENTS.md`)."
        ),
    ),
    "cursor": Target(
        name="cursor",
        label="Cursor",
        kind="cursor",
        directory=".cursor/rules",
        layout=".cursor/rules/<name>.mdc",
        export_filename="keel-skills.mdc",
        export_path_hint=".cursor/rules/keel-skills.mdc",
        preamble=(
            "Save this rule as `.cursor/rules/keel-skills.mdc` (or merge it into an "
            "existing project rule). It ships with `alwaysApply: false`; set that to "
            "`true` only if every request should carry the whole bundle."
        ),
    ),
    "gemini": Target(
        name="gemini",
        label="Gemini CLI",
        kind="skill",
        directory=".gemini/skills",
        layout=".gemini/skills/<name>/SKILL.md",
        export_filename="GEMINI.md",
        export_path_hint="GEMINI.md",
        preamble=(
            "Place this file at your project root as `GEMINI.md` (or merge it into an "
            "existing `GEMINI.md`)."
        ),
    ),
    "path": Target(
        name="path",
        label="Custom path",
        kind="path",
        directory=None,
        layout="<path>/<name>/SKILL.md",
        export_filename="AGENTS.md",
        export_path_hint="AGENTS.md",
        preamble=(
            "Generic bundle: save it as `AGENTS.md` or paste it into your agent's "
            "project instructions."
        ),
    ),
}

TARGET_NAMES: tuple[str, ...] = tuple(TARGETS.keys())


def normalize_text(text: str) -> str:
    """Normalize newlines and guarantee exactly one trailing newline."""

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalized.rstrip("\n") + "\n"


def get_target(name: str) -> Target:
    try:
        return TARGETS[name]
    except KeyError as exc:
        raise KeelError(
            f"unknown target {name!r}; choose one of: {', '.join(TARGET_NAMES)}"
        ) from exc


def _cursor_frontmatter(description: str, always_apply: bool = False) -> str:
    quoted = json.dumps(description.replace("\n", " ").strip(), ensure_ascii=True)
    flag = "true" if always_apply else "false"
    return f"---\ndescription: {quoted}\nglobs:\nalwaysApply: {flag}\n---\n\n"


def render_skill(skill: Skill, target_name: str) -> str:
    """Render one skill for a target.

    Claude Code, Codex, OpenCode, and Gemini CLI all consume the open Agent
    Skills layout (``<skills dir>/<name>/SKILL.md``), so the canonical file is
    installed verbatim. Cursor uses ``.mdc`` project rules, so the metadata is
    adapted to Cursor's frontmatter while the skill body stays intact.
    """

    target = get_target(target_name)
    if target.kind == "cursor":
        body = normalize_text(skill.body.strip("\n"))
        return _cursor_frontmatter(skill.description) + body
    return normalize_text(skill.raw)


_ATX_RE = re.compile(r"^( {0,3})(#{1,6})([ \t].*)?$")


def _transform_body(body: str) -> str:
    """Drop the body's H1 title and demote remaining headings by one level.

    Headings follow CommonMark: up to three leading spaces, then up to six
    hashes followed by end of line or a space or tab. The dropped H1 is the
    first one outside code fences; the bundle already shows the skill name as
    the H2 section title.
    """

    lines = body.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    fence: tuple[str, int] | None = None
    removed_title = False
    for line in lines:
        indent = len(line) - len(line.lstrip(" "))
        marker = _code_fence(line) if indent <= 3 else None
        if marker is not None:
            stripped = line.lstrip()
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and marker[1] >= fence[1]:
                if stripped[marker[1] :].strip() == "":
                    fence = None
            out.append(line)
            continue
        if fence is None:
            match = _ATX_RE.match(line)
            if match:
                indent, hashes, rest = match.groups()
                rest = rest or ""
                if len(hashes) == 1 and not removed_title:
                    removed_title = True
                    continue
                if len(hashes) < 6:
                    line = indent + "#" + hashes + rest
        out.append(line)
    return "\n".join(out).strip("\n")


def _code_fence(line: str) -> tuple[str, int] | None:
    """Return (fence character, length) when ``line`` opens or closes a fence."""

    # CommonMark allows up to three leading spaces on a fence; four or more
    # spaces start an indented code block instead.
    indent = len(line) - len(line.lstrip(" "))
    if indent > 3:
        return None
    stripped = line[indent:]
    if stripped.startswith("```") or stripped.startswith("~~~"):
        char = stripped[0]
        length = len(stripped) - len(stripped.lstrip(char))
        # CommonMark forbids backticks in a backtick fence's info string, so a
        # line such as ```inline``` is an inline code span, not a fence opener.
        if char == "`" and "`" in stripped[length:]:
            return None
        return char, length
    return None


def _collapse_blank_lines(text: str) -> str:
    """Collapse runs of blank lines to one, except inside fenced code blocks.

    Prose between skills gets compacted the way the bundle always has been;
    code samples keep their blank lines, since a two-blank-line gap between
    Python functions or a transcript's empty lines are part of the example.
    """

    out: list[str] = []
    fence: tuple[str, int] | None = None
    pending_blank = False
    for line in text.split("\n"):
        marker = _code_fence(line)
        if fence is not None:
            out.append(line)
            if (
                marker is not None
                and marker[0] == fence[0]
                and marker[1] >= fence[1]
                and line.lstrip()[marker[1] :].strip() == ""
            ):
                fence = None
            continue
        if line.strip() == "" and marker is None:
            pending_blank = True
            continue
        if pending_blank:
            out.append("")
            pending_blank = False
        out.append(line)
        if marker is not None:
            fence = marker
    if pending_blank:
        out.append("")
    return "\n".join(out)


def render_export(skills: Sequence[Skill] | Iterable[Skill], target_name: str) -> str:
    """Render every skill into one bundled instruction file for ``target``."""

    target = get_target(target_name)
    ordered = sorted(list(skills), key=lambda skill: skill.name)
    count = len(ordered)
    skill_noun = "skill" if count == 1 else "skills"

    if target.kind == "cursor":
        description = (
            f"Bundled Keel engineering guardrails ({count} {skill_noun}) that stop coding "
            "agents from writing slop. Apply the relevant skill before editing."
        )
        parts: list[str] = [_cursor_frontmatter(description, always_apply=False)]
    else:
        parts = []

    parts.append(
        f"<!-- keel-skills:begin target={target.name} version={__version__} skills={count} -->"
    )
    parts.append(f"# Keel Skills: bundled rules for {target.label}")
    parts.append("")
    parts.append(target.preamble)
    parts.append("")
    parts.append("How to apply this bundle:")
    parts.append("")
    parts.append(
        "- Load a skill's full procedure when its trigger matches the task; skip rules "
        "that do not apply."
    )
    parts.append(
        "- If a rule conflicts with an explicit user instruction, follow the user and "
        "say which rule you set aside."
    )
    parts.append(
        "- Rules raise the floor, not the ceiling: keep judgment, and state what you verified."
    )

    for skill in ordered:
        parts.append("")
        parts.append(f"## {skill.name}")
        parts.append("")
        meta = f"> {skill.description} Use when: {skill.when_to_use}"
        facts: list[str] = [f"v{skill.version}"]
        if skill.tags:
            facts.append("tags: " + ", ".join(skill.tags))
        parts.append(meta + f" ({'; '.join(facts)})")
        parts.append("")
        parts.append(_transform_body(skill.body))

    parts.append("")
    parts.append("<!-- keel-skills:end -->")
    # Normalize blank-line runs in prose to keep the bundle compact; fenced
    # code blocks stay untouched so their examples survive byte-for-byte.
    text = _collapse_blank_lines("\n".join(parts))
    return normalize_text(text)


__all__ = [
    "TARGET_NAMES",
    "TARGETS",
    "Target",
    "get_target",
    "normalize_text",
    "render_export",
    "render_skill",
]
