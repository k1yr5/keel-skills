"""Skill catalog loading, section parsing, index generation, and discovery."""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .frontmatter import (
    FrontmatterError,
    canonical_skill_text,
    estimate_tokens,
    parse_frontmatter,
)

REQUIRED_FRONTMATTER: tuple[str, ...] = (
    "name",
    "description",
    "when_to_use",
    "tags",
    "version",
)
REQUIRED_SECTIONS: tuple[str, ...] = (
    "The Rule",
    "Procedure",
    "Anti-patterns",
    "Checklist",
    "Example",
)

# Names are both identity and a filesystem path segment. Keep them to a strict
# lowercase slug: no dots, separators, whitespace, or leading/trailing hyphens.
# ``\Z`` (not ``$``) so a trailing newline can never slip through validation.
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\Z")
TAG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\Z")
VERSION_RE = re.compile(
    r"^(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
    r"(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?\Z"
)
NAME_RULE_TEXT = "lowercase letters, digits, and single hyphens (no leading, trailing, or double hyphens)"

NAME_MIN_LENGTH = 2
NAME_MAX_LENGTH = 64
DESCRIPTION_MIN_LENGTH = 40
DESCRIPTION_MAX_LENGTH = 240
WHEN_TO_USE_MIN_LENGTH = 20
WHEN_TO_USE_MAX_LENGTH = 320
MAX_TAGS = 6
TOKEN_WARN_THRESHOLD = 1200
TOKEN_MAX_THRESHOLD = 1600
MIN_PROCEDURE_STEPS = 3
MIN_ANTI_PATTERNS = 3
MIN_CHECKLIST_ITEMS = 4
MIN_EXAMPLE_CHARS = 80
MIN_RULE_CHARS = 40

INDEX_FILENAME = "skills.json"
SKILLS_DIRNAME = "skills"
SKILL_FILENAME = "SKILL.md"
INDEX_SCHEMA_VERSION = 1


class KeelError(Exception):
    """User-facing error raised by Keel operations."""


@dataclass(frozen=True)
class Heading:
    title: str
    line_no: int  # 1-based line number in the skill body


@dataclass
class Skill:
    """A parsed skill document."""

    directory: str
    rel_path: str
    path: Path
    raw: str
    frontmatter: dict[str, Any]
    body: str
    tokens: int
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def name(self) -> str:
        value = self.frontmatter.get("name")
        return value if isinstance(value, str) else ""

    @property
    def description(self) -> str:
        value = self.frontmatter.get("description")
        return value if isinstance(value, str) else ""

    @property
    def when_to_use(self) -> str:
        value = self.frontmatter.get("when_to_use")
        return value if isinstance(value, str) else ""

    @property
    def tags(self) -> list[str]:
        value = self.frontmatter.get("tags")
        if isinstance(value, list):
            return [str(item) for item in value]
        return []

    @property
    def version(self) -> str:
        value = self.frontmatter.get("version")
        return value if isinstance(value, str) else ""

    @property
    def body_tokens(self) -> int:
        return estimate_tokens(self.body)


def _fence_marker(line: str) -> tuple[str, int] | None:
    """Return (fence char, length) if the line opens/closes a Markdown fence."""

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


def scan_headings(body: str, level: int = 2) -> tuple[list[Heading], list[str]]:
    """Find ATX headings at ``level`` outside fenced code blocks.

    Returns ``(headings, lines)``. Fenced code blocks using backticks or tildes
    are skipped so examples that contain Markdown headings are never mistaken
    for skill sections.
    """

    normalized = body.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    headings: list[Heading] = []
    fence: tuple[str, int] | None = None
    for idx, line in enumerate(lines):
        marker = _fence_marker(line)
        if marker is not None:
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and marker[1] >= fence[1]:
                # A closing fence may only be followed by whitespace.
                rest = line.lstrip()[marker[1] :].strip()
                if rest == "":
                    fence = None
            continue
        if fence is not None:
            continue
        match = re.match(r"^( {0,3})(#{1,6})[ \t]+(.*)\Z", line)
        if match and len(match.group(2)) == level:
            title = match.group(3).rstrip(" \t")
            # CommonMark: optional closing hashes must be preceded by a space,
            # so "## C#" keeps its final hash while "## Title ##" becomes "Title".
            if re.fullmatch(r"#+", title):
                # CommonMark: "## ###" is an empty heading because the whole
                # content is a closing sequence, so it is not a section.
                title = ""
            else:
                closing = re.search(r"[ \t]+#+\Z", title)
                if closing:
                    title = title[: closing.start()].rstrip(" \t")
            if title:
                headings.append(Heading(title=title, line_no=idx + 1))
    return headings, lines


def extract_sections(body: str) -> tuple[dict[str, str], list[str], list[str]]:
    """Return ``(sections, order, duplicate_titles)`` for a skill body.

    ``sections`` maps exact heading title to stripped content. Only the first
    occurrence of a duplicate title is kept in ``sections``; duplicates are
    reported in ``duplicate_titles``.
    """

    headings, lines = scan_headings(body, level=2)
    sections: dict[str, str] = {}
    order: list[str] = []
    duplicates: list[str] = []
    for idx, heading in enumerate(headings):
        end_line = (
            headings[idx + 1].line_no - 1 if idx + 1 < len(headings) else len(lines)
        )
        content = "\n".join(lines[heading.line_no : end_line]).strip("\n")
        if heading.title in sections:
            duplicates.append(heading.title)
            continue
        sections[heading.title] = content.strip()
        order.append(heading.title)
    return sections, order, duplicates


def parse_skill_text(
    raw: str, directory: str, path: Path, rel_path: str
) -> Skill:
    """Parse text into a :class:`Skill`; raises :class:`FrontmatterError`."""

    raw = canonical_skill_text(raw)
    data, body = parse_frontmatter(raw)
    return Skill(
        directory=directory,
        rel_path=rel_path,
        path=path,
        raw=raw,
        frontmatter=data,
        body=body,
        tokens=estimate_tokens(raw),
    )


def iter_skill_entries(root: Path) -> list[Path]:
    """Return sorted entries directly under ``root/skills``."""

    skills_dir = root / SKILLS_DIRNAME
    if not skills_dir.is_dir():
        return []
    return sorted(skills_dir.iterdir(), key=lambda p: p.name)


def load_skill_file(path: Path, root: Path | None = None) -> Skill:
    """Load one SKILL.md file strictly."""

    raw = path.read_text(encoding="utf-8")
    directory = path.parent.name
    if root is not None:
        try:
            rel = path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            rel = path.as_posix()
    else:
        rel = path.as_posix()
    return parse_skill_text(raw, directory, path, rel)


def load_catalog(root: Path) -> list[Skill]:
    """Load every skill in ``root/skills`` sorted by directory name.

    Raises :class:`KeelError` for a missing skills directory, a malformed skill,
    or duplicate declared names. Commands that only need valid packs use this;
    ``lint`` uses its own collector so it can report every problem at once.
    """

    skills_dir = root / SKILLS_DIRNAME
    if not skills_dir.is_dir():
        raise KeelError(f"no skills/ directory found under {root}")
    skills: list[Skill] = []
    seen_names: dict[str, str] = {}
    for entry in iter_skill_entries(root):
        if not entry.is_dir():
            raise KeelError(
                f"unexpected file in skills/: {entry.name} (expected skill directories)"
            )
        skill_file = entry / SKILL_FILENAME
        if not skill_file.is_file():
            raise KeelError(f"skill directory {entry.name!r} has no {SKILL_FILENAME}")
        try:
            skill = load_skill_file(skill_file, root)
        except (FrontmatterError, OSError, UnicodeDecodeError, RecursionError) as exc:
            raise KeelError(f"{entry.name}/{SKILL_FILENAME}: {exc}") from exc
        if not skill.name:
            raise KeelError(f"{entry.name}/{SKILL_FILENAME}: missing string 'name'")
        if not NAME_RE.match(skill.name):
            raise KeelError(
                f"{entry.name}/{SKILL_FILENAME}: invalid skill name {skill.name!r}; "
                f"names must be {NAME_RULE_TEXT}"
            )
        if skill.name in seen_names:
            raise KeelError(
                f"duplicate skill name {skill.name!r} in {seen_names[skill.name]!r} "
                f"and {entry.name!r}"
            )
        seen_names[skill.name] = entry.name
        skills.append(skill)
    # Duplicate names are reported before a directory mismatch: a duplicate
    # necessarily involves a mismatch unless both directories share a name.
    for skill in skills:
        if skill.name != skill.directory:
            raise KeelError(
                f"{skill.directory}/{SKILL_FILENAME}: frontmatter name {skill.name!r} "
                f"does not match directory {skill.directory!r}"
            )
    if not skills:
        raise KeelError(f"no skills found under {skills_dir}")
    return skills


def skill_by_name(skills: Iterable[Skill], name: str) -> Skill:
    """Look up a skill by exact name, with a helpful error and close matches."""

    import difflib

    items = list(skills)
    for skill in items:
        if skill.name == name:
            return skill
    names = [skill.name for skill in items]
    matches = difflib.get_close_matches(name, names, n=3, cutoff=0.5)
    hint = f" Did you mean: {', '.join(matches)}?" if matches else ""
    raise KeelError(f"unknown skill {name!r}.{hint} Run 'keel list' to see all skills.")


def build_index(skills: Iterable[Skill]) -> dict[str, Any]:
    """Build the deterministic ``skills.json`` index structure."""

    ordered = sorted(skills, key=lambda skill: skill.name)
    entries: list[dict[str, Any]] = []
    for skill in ordered:
        entries.append(
            {
                "name": skill.name,
                "description": skill.description,
                "when_to_use": skill.when_to_use,
                "tags": skill.tags,
                "version": skill.version,
                "path": f"{SKILLS_DIRNAME}/{skill.directory}/{SKILL_FILENAME}",
                "tokens": skill.tokens,
                "description_chars": len(skill.description),
            }
        )
    return {
        "schema_version": INDEX_SCHEMA_VERSION,
        "generator": "keel",
        "count": len(entries),
        "total_tokens": sum(int(item["tokens"]) for item in entries),
        "skills": entries,
    }


def index_text(index: dict[str, Any]) -> str:
    """Serialize an index with stable formatting and a trailing newline."""

    return json.dumps(index, indent=2, ensure_ascii=False) + "\n"


def write_index(root: Path) -> tuple[Path, dict[str, Any]]:
    """Regenerate ``root/skills.json`` from the skills on disk."""

    catalog = load_catalog(root)
    index = build_index(catalog)
    path = root / INDEX_FILENAME
    path.write_text(index_text(index), encoding="utf-8", newline="\n")
    return path, index


def read_index(root: Path) -> tuple[dict[str, Any] | None, str | None]:
    """Read ``skills.json``; returns ``(data, error)``."""

    path = root / INDEX_FILENAME
    if not path.is_file():
        return None, f"{INDEX_FILENAME} is missing"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        return None, f"{INDEX_FILENAME} is not valid JSON: {exc}"
    if not isinstance(data, dict):
        return None, f"{INDEX_FILENAME} must contain a JSON object"
    return data, None


def _looks_like_pack(path: Path) -> bool:
    if not (path / SKILLS_DIRNAME).is_dir():
        return False
    index_path = path / INDEX_FILENAME
    if not index_path.is_file():
        return False
    try:
        data = json.loads(index_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        return False
    return isinstance(data, dict) and data.get("generator") == "keel"


def _candidate_roots() -> list[Path]:
    candidates: list[Path] = []

    here = Path.cwd().resolve()
    candidates.extend([here, *here.parents])

    # Source checkout or editable install: keel/ sits next to skills/.
    package_root = Path(__file__).resolve().parent.parent
    candidates.extend([package_root, *package_root.parents])

    # Non-editable install with data-files (pyproject.toml).
    prefix_share = Path(sys.prefix) / "share" / "keel-skills"
    candidates.append(prefix_share)
    candidates.append(Path(sys.executable).resolve().parent.parent / "share" / "keel-skills")
    try:
        import site

        user_base = getattr(site, "USER_BASE", None)
        if user_base:
            candidates.append(Path(user_base) / "share" / "keel-skills")
        user_site = site.getusersitepackages() if hasattr(site, "getusersitepackages") else ""
        if isinstance(user_site, str) and user_site:
            candidates.append(Path(user_site).parent / "share" / "keel-skills")
            candidates.append(Path(user_site).parent.parent / "share" / "keel-skills")
    except Exception:
        pass

    seen: set[Path] = set()
    unique: list[Path] = []
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved not in seen:
            seen.add(resolved)
            unique.append(resolved)
    return unique


def find_pack_root(start: Path | str | None = None) -> Path:
    """Locate the Keel skill pack from an explicit path, KEEL_ROOT, cwd, or install data.

    An explicit ``start`` wins. Otherwise, a set ``KEEL_ROOT`` is authoritative:
    if it does not point at a keel pack, Keel fails loudly instead of silently
    linting or installing from a different checkout.
    """

    if start is not None:
        root = Path(start).expanduser().resolve()
        if not (root / SKILLS_DIRNAME).is_dir():
            raise KeelError(f"no skills/ directory found under {root}")
        return root
    env_root = os.environ.get("KEEL_ROOT")
    if env_root:
        env_path = Path(env_root).expanduser()
        if not env_path.exists():
            raise KeelError(
                f"KEEL_ROOT is set to {env_path.as_posix()!r}, but that directory does not exist"
            )
        if not env_path.is_dir():
            raise KeelError(
                f"KEEL_ROOT is set to {env_path.as_posix()!r}, which is not a directory"
            )
        if not _looks_like_pack(env_path):
            raise KeelError(
                f"KEEL_ROOT {env_path.as_posix()!r} is not a keel-skills pack "
                "(expected skills/ and skills.json with generator 'keel')"
            )
        return env_path.resolve()
    for candidate in _candidate_roots():
        if _looks_like_pack(candidate):
            return candidate
    raise KeelError(
        "could not locate the keel-skills pack. Run from a clone of the repo, "
        "set KEEL_ROOT, or pass --root PATH."
    )


__all__ = [
    "DESCRIPTION_MAX_LENGTH",
    "DESCRIPTION_MIN_LENGTH",
    "INDEX_FILENAME",
    "INDEX_SCHEMA_VERSION",
    "KeelError",
    "NAME_MAX_LENGTH",
    "NAME_MIN_LENGTH",
    "NAME_RE",
    "NAME_RULE_TEXT",
    "REQUIRED_FRONTMATTER",
    "REQUIRED_SECTIONS",
    "SKILL_FILENAME",
    "SKILLS_DIRNAME",
    "Skill",
    "TAG_RE",
    "TOKEN_MAX_THRESHOLD",
    "TOKEN_WARN_THRESHOLD",
    "VERSION_RE",
    "build_index",
    "extract_sections",
    "find_pack_root",
    "index_text",
    "iter_skill_entries",
    "load_catalog",
    "load_skill_file",
    "parse_skill_text",
    "read_index",
    "scan_headings",
    "skill_by_name",
    "write_index",
]
