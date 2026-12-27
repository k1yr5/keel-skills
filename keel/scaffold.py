"""Scaffold a new, lint-clean Keel skill."""

from __future__ import annotations

from pathlib import Path

from .catalog import (
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
    NAME_RE,
    SKILL_FILENAME,
    SKILLS_DIRNAME,
    KeelError,
    write_index,
)

_RESERVED_NAMES = {
    "all",
    "new",
    "list",
    "show",
    "install",
    "lint",
    "stats",
    "export",
    "index",
    # Windows device names cannot be used as directory names. Reject them on
    # every platform so a pack remains portable.
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}


def scaffold_text(name: str) -> str:
    """Return the starter SKILL.md content for ``name``."""

    title = " ".join(part.capitalize() for part in name.split("-"))
    return f'''---
name: {name}
description: "Starter skill for {name}: replace this line with what the skill enforces and when an agent should load it."
when_to_use: "Replace with concrete triggers: task types, files, risk signals, or phrases that mean this skill applies."
tags: [draft]
version: 0.1.0
---

# {title}

{title} is a draft Keel skill. Keep it short, specific, and testable. Delete this
paragraph once the rule below can stand on its own.

## The Rule

State one non-negotiable rule in two or three sentences. Name the behavior this
skill prevents and the observable outcome it requires.

## Procedure

1. Restate the task and the observable outcome this skill protects.
2. Inspect the relevant code, inputs, and constraints before changing anything.
3. Apply the rule with the smallest concrete action that fits the situation.
4. Verify the result with a command, test, or artifact and record what happened.
5. Report what changed, what was verified, and what remains uncertain.

## Anti-patterns

- Replacing this list with vague advice that cannot be checked.
- Skipping verification because the rule "obviously" holds.
- Applying the skill mechanically when the task does not match its trigger.

## Checklist

- [ ] The rule is stated in one testable sentence.
- [ ] Each procedure step names a concrete action.
- [ ] Anti-patterns describe observable behavior to avoid.
- [ ] Every checklist item can be verified from the final diff or output.
- [ ] The example shows a real before/after or command and result.

## Example

Replace this block with one concrete scenario from your domain:

```text
Task: ...
Without {name}: ...
With {name}: ...
Verified by: ...
```
'''


def scaffold_skill(root: Path | str, name: str) -> tuple[Path, int]:
    """Create ``skills/<name>/SKILL.md``, rebuild ``skills.json``, and return
    ``(skill_path, skill_count)``.

    The scaffold is deliberately lint-clean so ``keel new`` followed by
    ``keel lint`` succeeds. It refuses to overwrite an existing skill.
    """

    root_path = Path(root).expanduser().resolve()
    if not (root_path / SKILLS_DIRNAME).is_dir():
        raise KeelError(f"no skills/ directory found under {root_path}")
    candidate = name.strip()
    if candidate in _RESERVED_NAMES:
        raise KeelError(f"skill name {candidate!r} is reserved")
    if not NAME_RE.match(candidate):
        raise KeelError(
            "skill name must be lowercase letters, digits, and single hyphens "
            "(for example: review-my-code)"
        )
    if not (NAME_MIN_LENGTH <= len(candidate) <= NAME_MAX_LENGTH):
        raise KeelError(
            f"skill name is {len(candidate)} characters; required "
            f"{NAME_MIN_LENGTH}-{NAME_MAX_LENGTH} characters"
        )

    skill_dir = root_path / SKILLS_DIRNAME / candidate
    if skill_dir.exists():
        raise KeelError(f"skill {candidate!r} already exists at {skill_dir}")

    skill_dir.mkdir(parents=True)
    skill_path = skill_dir / SKILL_FILENAME
    try:
        skill_path.write_text(scaffold_text(candidate), encoding="utf-8", newline="\n")
        _, index = write_index(root_path)
    except Exception:
        # Leave the pack exactly as it was if the starter file or catalog
        # could not be written. The starter file may not exist yet.
        try:
            skill_path.unlink(missing_ok=True)
        except OSError:
            pass
        try:
            skill_dir.rmdir()
        except OSError:
            pass
        raise
    return skill_path, int(index["count"])


__all__ = ["scaffold_skill", "scaffold_text"]
