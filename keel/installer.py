"""Install skills into agent-specific project locations."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .catalog import KeelError, Skill, load_catalog, skill_by_name
from .frontmatter import estimate_tokens
from .targets import Target, get_target, render_skill


@dataclass(frozen=True)
class InstalledFile:
    skill: str
    target: str
    path: Path
    display: str
    tokens: int
    chars: int


@dataclass
class InstallResult:
    target: Target
    base_dir: Path
    display_dir: str
    files: list[InstalledFile]
    dry_run: bool = False

    @property
    def total_tokens(self) -> int:
        return sum(item.tokens for item in self.files)

    @property
    def total_chars(self) -> int:
        return sum(item.chars for item in self.files)


def _select_skills(catalog: Sequence[Skill], names: Sequence[str]) -> list[Skill]:
    requested = [name.strip() for name in names if name.strip()]
    if not requested:
        raise KeelError("no skill name given; pass a skill name or 'all'")
    if "all" in requested:
        if len(requested) > 1:
            raise KeelError("use either 'all' or explicit skill names, not both")
        return sorted(catalog, key=lambda skill: skill.name)
    selected: list[Skill] = []
    seen: set[str] = set()
    for name in requested:
        skill = skill_by_name(catalog, name)
        if skill.name not in seen:
            seen.add(skill.name)
            selected.append(skill)
    return selected


def install_skills(
    root: Path | str,
    names: Sequence[str],
    target: str,
    dest_root: Path | str = ".",
    path: Path | str | None = None,
    dry_run: bool = False,
) -> InstallResult:
    """Install selected skills for one target and return what was written.

    * ``claude``   -> ``<dest>/.claude/skills/<name>/SKILL.md``
    * ``codex``    -> ``<dest>/.agents/skills/<name>/SKILL.md``
    * ``opencode`` -> ``<dest>/.opencode/skills/<name>/SKILL.md``
    * ``cursor``   -> ``<dest>/.cursor/rules/<name>.mdc`` (frontmatter adapted)
    * ``gemini``   -> ``<dest>/.gemini/skills/<name>/SKILL.md``
    * ``path``     -> ``<path>/<name>/SKILL.md`` (``--path`` is required)
    """

    target_spec = get_target(target)
    catalog = load_catalog(Path(root).expanduser())
    selected = _select_skills(catalog, names)

    if target_spec.kind == "path":
        if path is None or str(path).strip() == "":
            raise KeelError("--target path requires --path DIR")
        given_path = Path(path).expanduser()
        base_dir = given_path
        display_dir = given_path.as_posix()
        use_absolute_display = given_path.is_absolute()
    else:
        if path is not None and str(path).strip() != "":
            raise KeelError("--path is only valid with --target path")
        dest = Path(dest_root).expanduser()
        assert target_spec.directory is not None
        base_dir = dest / target_spec.directory
        display_dir = target_spec.directory
        use_absolute_display = False

    files: list[InstalledFile] = []
    cwd = Path.cwd().resolve()
    for skill in selected:
        content = render_skill(skill, target_spec.name)
        if target_spec.kind == "cursor":
            destination = base_dir / f"{skill.name}.mdc"
        else:
            destination = base_dir / skill.name / "SKILL.md"

        if target_spec.kind == "path":
            if use_absolute_display:
                try:
                    display = destination.resolve().relative_to(cwd).as_posix()
                except ValueError:
                    display = destination.resolve().as_posix()
            else:
                display = (Path(path).expanduser() / skill.name / "SKILL.md").as_posix()
        else:
            display = Path(os.path.relpath(destination, Path(dest_root))).as_posix()
            if display.startswith("./"):
                display = display[2:]

        if not dry_run:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content, encoding="utf-8", newline="\n")

        files.append(
            InstalledFile(
                skill=skill.name,
                target=target_spec.name,
                path=destination,
                display=display,
                tokens=estimate_tokens(content),
                chars=len(content),
            )
        )

    return InstallResult(
        target=target_spec,
        base_dir=base_dir,
        display_dir=display_dir,
        files=files,
        dry_run=dry_run,
    )


__all__ = ["InstallResult", "InstalledFile", "install_skills", "render_skill"]
