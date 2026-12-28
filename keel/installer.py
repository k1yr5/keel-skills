"""Install skills into agent-specific project locations.

Installs are validated and staged before any destination is touched, then
committed with same-directory temp files and backups so a failure rolls back
to the previous state instead of leaving a half-installed pack.
"""

from __future__ import annotations

import os
import secrets
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from .catalog import (
    NAME_RE,
    NAME_RULE_TEXT,
    KeelError,
    Skill,
    load_catalog,
    skill_by_name,
)
from .frontmatter import estimate_tokens
from .targets import Target, get_target, render_skill

_TEMP_PREFIX = ".keel-tmp-"
_BACKUP_PREFIX = ".keel-bak-"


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


@dataclass
class _PlannedWrite:
    installed: InstalledFile
    destination: Path
    content: str
    temp_path: Path | None = None
    backup_path: Path | None = None
    moved_old: bool = False
    committed: bool = False
    original_mode: int | None = None


@dataclass
class _TransactionState:
    created_dirs: list[Path] = field(default_factory=list)
    records: list[_PlannedWrite] = field(default_factory=list)


def _validate_skill_identity(skill: Skill) -> None:
    """Defense in depth: a skill name is an identity and a path segment."""

    if not isinstance(skill.name, str) or not NAME_RE.match(skill.name):
        raise KeelError(
            f"refusing to install skill with invalid name {skill.name!r}; "
            f"names must be {NAME_RULE_TEXT}"
        )
    if skill.name != skill.directory:
        raise KeelError(
            f"refusing to install skill {skill.name!r}: frontmatter name does not "
            f"match directory {skill.directory!r}"
        )


def _select_skills(catalog: Sequence[Skill], names: Sequence[str]) -> list[Skill]:
    # CLI arguments are validated as given: no trimming, separators, "..", or
    # absolute paths are allowed to reach path construction.
    raw = [str(name) for name in names]
    requested = [name for name in raw if name != ""]
    if not requested:
        raise KeelError("no skill name given; pass a skill name or 'all'")
    if "all" in requested:
        # Count empty-string arguments too: "all" alongside anything else is
        # ambiguous even when the extra argument was blank.
        if len(raw) > 1:
            raise KeelError("use either 'all' or explicit skill names, not both")
        selected = sorted(catalog, key=lambda skill: skill.name)
        for skill in selected:
            _validate_skill_identity(skill)
        return selected

    selected: list[Skill] = []
    seen: set[str] = set()
    for name in requested:
        if not NAME_RE.match(name):
            raise KeelError(
                f"invalid skill name {name!r}; skill names must be {NAME_RULE_TEXT}"
            )
        skill = skill_by_name(catalog, name)
        _validate_skill_identity(skill)
        if skill.name not in seen:
            seen.add(skill.name)
            selected.append(skill)
    return selected


def _is_within(path: Path, root: Path) -> bool:
    try:
        relative = path.relative_to(root)
    except ValueError:
        return False
    return relative != Path(".")


def _create_temp_file(parent: Path, prefix: str, content: str) -> Path:
    """Create a new uniquely named file in ``parent`` and write ``content``.

    ``os.open`` with mode ``0o666`` applies the process umask (unlike
    ``mkstemp``, which leaves files at ``0o600``), matching normal writes.
    """

    last_error: OSError | None = None
    for _ in range(100):
        candidate = parent / f"{prefix}{secrets.token_hex(8)}"
        try:
            fd = os.open(str(candidate), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
        except FileExistsError as exc:
            last_error = exc
            continue
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)
        except BaseException:
            try:
                candidate.unlink()
            except OSError:
                pass
            raise
        return candidate
    raise OSError(f"could not allocate a temporary file in {parent}") from last_error


def _reserve_backup_path(parent: Path) -> Path:
    """Return an unused hidden path in ``parent`` for backing up a destination."""

    for _ in range(100):
        candidate = parent / f"{_BACKUP_PREFIX}{secrets.token_hex(8)}"
        if not candidate.exists():
            return candidate
    raise OSError(f"could not allocate a backup path in {parent}")


def _cleanup_created_dirs(created_dirs: list[Path]) -> None:
    # ``created_dirs`` is recorded deepest-first, which is the order needed to
    # remove empty directories after staged files are gone.
    for directory in created_dirs:
        try:
            directory.rmdir()
        except OSError:
            pass


def _cleanup_staged(state: _TransactionState) -> None:
    for record in state.records:
        if record.temp_path is not None:
            try:
                record.temp_path.unlink()
            except OSError:
                pass
            record.temp_path = None
    _cleanup_created_dirs(state.created_dirs)


def _rollback(state: _TransactionState) -> list[str]:
    """Undo committed destinations in reverse order; return rollback errors."""

    errors: list[str] = []
    for record in reversed(state.records):
        dest = record.destination
        if record.committed:
            try:
                dest.unlink()
            except FileNotFoundError:
                pass
            except OSError as exc:
                errors.append(f"could not remove new {dest}: {exc}")
        if record.moved_old and record.backup_path is not None:
            backup = record.backup_path
            if backup.exists():
                try:
                    os.replace(backup, dest)
                    record.backup_path = None
                except OSError as exc:
                    errors.append(f"could not restore {dest} from {backup}: {exc}")
        if record.temp_path is not None:
            try:
                record.temp_path.unlink()
            except OSError:
                pass
            record.temp_path = None
    _cleanup_created_dirs(state.created_dirs)
    return errors


def _preflight_destinations(records: Sequence[_PlannedWrite]) -> None:
    """Check every target before creating or replacing anything."""

    seen: set[Path] = set()
    for record in records:
        dest = record.destination
        display = record.installed.display
        if dest in seen:
            raise KeelError(f"duplicate install destination: {display}")
        seen.add(dest)

        if dest.exists():
            if dest.is_dir():
                raise KeelError(f"destination is a directory, not a file: {display}")
            try:
                with open(dest, "r+b"):
                    pass
            except OSError as exc:
                raise KeelError(f"destination is not writable: {display} ({exc})") from exc
            try:
                record.original_mode = stat.S_IMODE(dest.stat().st_mode)
            except OSError:
                record.original_mode = None

        ancestor = dest.parent
        while not ancestor.exists():
            if ancestor.parent == ancestor:
                break
            ancestor = ancestor.parent
        if ancestor.exists() and not ancestor.is_dir():
            raise KeelError(
                f"destination parent is not a directory: {ancestor.as_posix()} "
                f"(needed for {display})"
            )


def _stage(records: list[_PlannedWrite], state: _TransactionState) -> None:
    """Write all content to temp files; leaves destinations untouched."""

    try:
        for record in records:
            parent = record.destination.parent
            if not parent.exists():
                missing: list[Path] = []
                ancestor = parent
                while not ancestor.exists():
                    missing.append(ancestor)
                    if ancestor.parent == ancestor:
                        break
                    ancestor = ancestor.parent
                parent.mkdir(parents=True, exist_ok=True)
                state.created_dirs.extend(missing)
            record.temp_path = _create_temp_file(parent, _TEMP_PREFIX, record.content)
            if record.original_mode is not None and record.temp_path is not None:
                try:
                    os.chmod(record.temp_path, record.original_mode)
                except OSError:
                    pass
            state.records.append(record)
    except BaseException:
        _cleanup_staged(state)
        raise


def _commit(records: Sequence[_PlannedWrite], state: _TransactionState) -> None:
    """Replace destinations using staged files and backups, all-or-nothing."""

    try:
        for record in records:
            dest = record.destination
            assert record.temp_path is not None
            if dest.exists():
                backup = _reserve_backup_path(dest.parent)
                os.replace(dest, backup)
                record.backup_path = backup
                record.moved_old = True
            os.replace(record.temp_path, dest)
            record.temp_path = None
            record.committed = True
    except BaseException as exc:
        rollback_errors = _rollback(state)
        if rollback_errors:
            raise KeelError(
                f"install failed ({exc}); rollback was incomplete: "
                + "; ".join(rollback_errors)
            ) from exc
        raise

    # Success. Old copies are no longer needed; remove them best-effort so a
    # cleanup hiccup cannot turn a completed install into a failure status.
    for record in records:
        if record.backup_path is not None:
            try:
                record.backup_path.unlink()
            except OSError:
                pass
            record.backup_path = None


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

    Every selected skill is validated and every destination is checked for
    containment before anything is written. Writes are staged, committed, and
    rolled back on failure, so a failed install leaves the destination as it
    was instead of partially populated.
    """

    target_spec = get_target(target)
    catalog = load_catalog(Path(root).expanduser())
    selected = _select_skills(catalog, names)
    for skill in selected:
        _validate_skill_identity(skill)

    if target_spec.kind == "path":
        if path is None or str(path).strip() == "":
            raise KeelError("--target path requires --path DIR")
        given_path = Path(path).expanduser()
        base_dir = given_path
        display_dir = given_path.as_posix()
        use_absolute_display = given_path.is_absolute()
        dest_label = display_dir
    else:
        if path is not None and str(path).strip() != "":
            raise KeelError("--path is only valid with --target path")
        dest = Path(dest_root).expanduser()
        assert target_spec.directory is not None
        base_dir = dest / target_spec.directory
        display_dir = target_spec.directory
        use_absolute_display = False
        dest_label = dest.as_posix()

    base_resolved = base_dir.resolve()
    dest_root_resolved = (
        Path(path).expanduser().resolve()
        if target_spec.kind == "path"
        else Path(dest_root).expanduser().resolve()
    )

    cwd = Path.cwd().resolve()
    planned: list[_PlannedWrite] = []
    for skill in selected:
        _validate_skill_identity(skill)
        content = render_skill(skill, target_spec.name)
        if target_spec.kind == "cursor":
            rel_parts = (f"{skill.name}.mdc",)
            rel_display = rel_parts
        else:
            rel_parts = (skill.name, "SKILL.md")
            rel_display = rel_parts

        syntactic_dest = base_dir.joinpath(*rel_parts)
        try:
            resolved_dest = syntactic_dest.resolve()
        except OSError as exc:
            raise KeelError(f"could not resolve destination {syntactic_dest}: {exc}") from exc

        # Canonical containment: the resolved destination must stay inside the
        # target's base directory and inside the destination root (or --path).
        if not _is_within(resolved_dest, base_resolved) or not _is_within(
            resolved_dest, dest_root_resolved
        ):
            raise KeelError(
                f"refusing to write outside destination {dest_label!r}: "
                f"{resolved_dest.as_posix()}"
            )
        if resolved_dest == base_resolved or resolved_dest == dest_root_resolved:
            raise KeelError(f"refusing to write over destination directory: {dest_label!r}")

        if target_spec.kind == "path":
            if use_absolute_display:
                if _is_within(resolved_dest, cwd):
                    display = resolved_dest.relative_to(cwd).as_posix()
                else:
                    display = resolved_dest.as_posix()
            else:
                display = (Path(path).expanduser() / skill.name / "SKILL.md").as_posix()
        else:
            display = Path(os.path.relpath(syntactic_dest, dest)).as_posix()
            if display.startswith("./"):
                display = display[2:]

        installed = InstalledFile(
            skill=skill.name,
            target=target_spec.name,
            path=resolved_dest,
            display=display,
            tokens=estimate_tokens(content),
            chars=len(content),
        )
        planned.append(
            _PlannedWrite(installed=installed, destination=resolved_dest, content=content)
        )

    _preflight_destinations(planned)
    if not dry_run:
        state = _TransactionState()
        _stage(planned, state)
        _commit(planned, state)

    return InstallResult(
        target=target_spec,
        base_dir=base_dir,
        display_dir=display_dir,
        files=[item.installed for item in planned],
        dry_run=dry_run,
    )


__all__ = ["InstallResult", "InstalledFile", "install_skills", "render_skill"]
