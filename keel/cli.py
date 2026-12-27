"""Command-line interface for Keel Skills."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__
from .catalog import (
    INDEX_FILENAME,
    KeelError,
    build_index,
    find_pack_root,
    load_catalog,
    read_index,
    skill_by_name,
    write_index,
)
from .frontmatter import estimate_tokens
from .installer import install_skills
from .lint import lint_pack
from .scaffold import scaffold_skill
from .stats import compute_stats, format_stats_text
from .targets import TARGET_NAMES, get_target, render_export, render_skill
from .table import format_table


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    if limit <= 0:
        return ""
    if limit <= 3:
        # Not enough room for the "..." marker plus any content: return only
        # the marker itself, cut to the requested width, never more.
        return "." * limit
    return text[: limit - 3].rstrip() + "..."


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="keel",
        description=(
            "Keel Skills: install, lint, bundle, and measure guardrail skills "
            "for coding agents. Zero dependencies."
        ),
    )
    parser.add_argument(
        "--root",
        metavar="DIR",
        default=None,
        help=(
            "Path to the keel-skills pack. Defaults to KEEL_ROOT, the nearest "
            "parent with skills.json, the package checkout, or installed data."
        ),
    )
    parser.add_argument("--version", action="version", version=f"keel-skills {__version__}")

    sub = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)

    # list
    p_list = sub.add_parser("list", help="List skills, optionally filtered by tag")
    p_list.add_argument("--tag", metavar="TAG", help="Only show skills with this tag")
    p_list.add_argument("--json", action="store_true", help="Emit JSON")
    p_list.set_defaults(func=cmd_list)

    # show
    p_show = sub.add_parser("show", help="Print one skill's SKILL.md")
    p_show.add_argument("skill", metavar="SKILL", help="Skill name")
    p_show.add_argument(
        "--json", action="store_true", help="Emit metadata and content as JSON"
    )
    p_show.set_defaults(func=cmd_show)

    # install
    p_install = sub.add_parser(
        "install", help="Install one skill or all skills for an agent target"
    )
    p_install.add_argument(
        "skill",
        nargs="+",
        metavar="SKILL|all",
        help="Skill name(s), or 'all' for the full pack",
    )
    p_install.add_argument(
        "--target",
        required=True,
        choices=TARGET_NAMES,
        help="Agent target (path requires --path)",
    )
    p_install.add_argument(
        "--dest",
        default=".",
        metavar="DIR",
        help="Destination project root for named targets (default: current directory)",
    )
    p_install.add_argument(
        "--path",
        default=None,
        metavar="DIR",
        help="Custom destination directory; only valid with --target path",
    )
    p_install.add_argument(
        "--dry-run", action="store_true", help="Show files that would be written"
    )
    p_install.set_defaults(func=cmd_install)

    # lint
    p_lint = sub.add_parser(
        "lint", help="Validate skills, token estimates, and skills.json"
    )
    p_lint.add_argument("--json", action="store_true", help="Emit JSON")
    p_lint.add_argument(
        "--fix-index",
        action="store_true",
        help="Regenerate skills.json before linting",
    )
    p_lint.add_argument(
        "--no-index",
        action="store_true",
        help="Skip the skills.json freshness check",
    )
    p_lint.set_defaults(func=cmd_lint)

    # stats
    p_stats = sub.add_parser(
        "stats", help="Show token counts per skill and per-target overhead"
    )
    p_stats.add_argument("--json", action="store_true", help="Emit JSON")
    p_stats.set_defaults(func=cmd_stats)

    # new
    p_new = sub.add_parser("new", help="Scaffold a new lint-clean skill and update the index")
    p_new.add_argument("name", metavar="NAME", help="Skill slug, e.g. review-my-code")
    p_new.set_defaults(func=cmd_new)

    # export
    p_export = sub.add_parser(
        "export", help="Bundle all skills into one AGENTS.md / CLAUDE.md-style snippet"
    )
    p_export.add_argument(
        "--target",
        required=True,
        choices=TARGET_NAMES,
        help="Agent target whose bundle format and preamble to use",
    )
    p_export.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE|DIR",
        help=(
            "Write to FILE; if FILE is an existing directory, write the target's "
            "default filename inside it. Defaults to stdout."
        ),
    )
    p_export.set_defaults(func=cmd_export)

    # index
    p_index = sub.add_parser("index", help="Generate or check skills.json")
    p_index.add_argument(
        "--check", action="store_true", help="Only verify that skills.json is current"
    )
    p_index.set_defaults(func=cmd_index)

    return parser


def _resolve_root(args: argparse.Namespace) -> Path:
    return find_pack_root(args.root)


def cmd_list(args: argparse.Namespace) -> int:
    root = _resolve_root(args)
    skills = sorted(load_catalog(root), key=lambda skill: skill.name)
    tag = args.tag.strip().lower() if args.tag is not None else None
    if tag is not None:
        skills = [skill for skill in skills if tag in skill.tags]

    if args.json:
        payload: list[dict[str, Any]] = [
            {
                "name": skill.name,
                "version": skill.version,
                "description": skill.description,
                "when_to_use": skill.when_to_use,
                "tags": skill.tags,
                "tokens": skill.tokens,
                "path": skill.rel_path,
            }
            for skill in skills
        ]
        print(json.dumps(payload, indent=2))
        return 0

    if not skills:
        if tag is not None:
            print(f"No skills tagged {tag!r}. Try 'keel list' to see every skill.")
        else:
            print("No skills found.")
        return 0

    rows = [
        [
            skill.name,
            skill.version,
            skill.tokens,
            _truncate(skill.description, 84),
            ", ".join(skill.tags),
        ]
        for skill in skills
    ]
    print(format_table(["Skill", "Version", "Tokens", "Value", "Tags"], rows, right=(2,)))
    print()
    suffix = f" tagged {tag!r}" if tag else ""
    print(f"{len(skills)} skill(s){suffix}. Total: {sum(s.tokens for s in skills)} est. tokens.")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    root = _resolve_root(args)
    catalog = load_catalog(root)
    skill = skill_by_name(catalog, args.skill)
    content = render_skill(skill, "claude")
    if args.json:
        payload = {
            "name": skill.name,
            "version": skill.version,
            "description": skill.description,
            "when_to_use": skill.when_to_use,
            "tags": skill.tags,
            "tokens": skill.tokens,
            "path": skill.rel_path,
            "content": content,
        }
        print(json.dumps(payload, indent=2))
        return 0
    sys.stdout.write(content)
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    root = _resolve_root(args)
    result = install_skills(
        root,
        args.skill,
        args.target,
        dest_root=args.dest,
        path=args.path,
        dry_run=args.dry_run,
    )
    verb = "would write" if result.dry_run else "wrote"
    for item in result.files:
        print(f"{verb} {item.display} ({item.tokens} est. tokens)")
    summary_verb = "Would install" if result.dry_run else "Installed"
    print(
        f"{summary_verb} {len(result.files)} skill(s) for target {result.target.name} "
        f"-> {result.base_dir.as_posix()} ({result.total_tokens} est. tokens)"
    )
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    if args.fix_index and args.no_index:
        raise KeelError("--fix-index cannot be combined with --no-index")
    root = _resolve_root(args)
    if args.fix_index:
        _, index = write_index(root)
        if not args.json:
            print(
                f"Updated {INDEX_FILENAME}: {index['count']} skill(s), "
                f"{index['total_tokens']} est. tokens"
            )
    report = lint_pack(root, check_index=not args.no_index)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
        return 0 if report.ok else 1

    print(
        f"Linting {len(report.skills)} skill(s) under "
        f"{(root / 'skills').as_posix()}"
    )
    for item in report.skills:
        status = "FAIL" if item.errors else ("warn" if item.warnings else "ok")
        print(
            f"  {status:<4} {item.name:<26} v{item.version:<7} "
            f"{item.tokens:>5} tok  {item.errors} err  {item.warnings} warn"
        )
    for issue in report.issues:
        print(issue.format())

    if report.ok:
        index_note = (
            "; skills.json in sync"
            if report.index_checked and report.index_ok
            else "; skills.json check skipped"
        )
        print(
            f"Lint passed: {len(report.skills)} skill(s), 0 errors, "
            f"{len(report.warnings)} warning(s), {report.total_tokens} est. tokens"
            f"{index_note}"
        )
        return 0
    index_note = (
        "; skills.json in sync"
        if report.index_checked and report.index_ok
        else ("; skills.json stale" if report.index_checked else "; skills.json check skipped")
    )
    print(
        f"Lint failed: {len(report.errors)} error(s), {len(report.warnings)} warning(s); "
        f"{len(report.skills)} skill(s), {report.total_tokens} est. tokens{index_note}"
    )
    return 1


def cmd_stats(args: argparse.Namespace) -> int:
    root = _resolve_root(args)
    stats = compute_stats(root)
    if args.json:
        print(json.dumps(stats.to_dict(), indent=2))
    else:
        print(format_stats_text(stats))
    return 0


def cmd_new(args: argparse.Namespace) -> int:
    root = _resolve_root(args)
    path, count = scaffold_skill(root, args.name)
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    print(f"Created {rel}")
    print(f"Updated {INDEX_FILENAME} ({count} skill(s))")
    print("Next: make the skill specific, then run 'keel lint'.")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    root = _resolve_root(args)
    catalog = load_catalog(root)
    target = get_target(args.target)
    text = render_export(catalog, target.name)
    tokens = estimate_tokens(text)

    if args.output and args.output != "-":
        out = Path(args.output).expanduser()
        if out.is_dir():
            out = out / target.export_filename
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
        print(
            f"wrote {out.as_posix()} ({tokens} est. tokens, {len(catalog)} skill(s), "
            f"target {target.name})"
        )
        return 0

    sys.stdout.write(text)
    return 0


def cmd_index(args: argparse.Namespace) -> int:
    root = _resolve_root(args)
    if args.check:
        catalog = load_catalog(root)
        expected = build_index(catalog)
        existing, read_error = read_index(root)
        if read_error is not None:
            print(f"{INDEX_FILENAME} check failed: {read_error}", file=sys.stderr)
            return 1
        if existing != expected:
            print(
                f"{INDEX_FILENAME} is out of date; run 'keel index' "
                "(or 'keel lint --fix-index').",
                file=sys.stderr,
            )
            return 1
        print(
            f"{INDEX_FILENAME} is up to date ({len(catalog)} skill(s), "
            f"{expected['total_tokens']} est. tokens)"
        )
        return 0
    path, index = write_index(root)
    print(
        f"Wrote {path.name}: {index['count']} skill(s), "
        f"{index['total_tokens']} est. tokens"
    )
    return 0


def _configure_output_streams() -> None:
    """Make redirected stdout/stderr encoding-safe on every locale.

    Windows pipes default to the active ANSI code page (for example cp1254),
    which cannot encode emoji or a BOM. Replacing unencodable characters keeps
    listings, lint reports, and install receipts from crashing mid-output.
    """

    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv: Sequence[str] | None = None) -> int:
    _configure_output_streams()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except BrokenPipeError:
        return 0
    except KeelError as exc:
        print(f"keel: error: {exc}", file=sys.stderr)
        return 1
    except UnicodeEncodeError as exc:
        try:
            print(f"keel: error: could not encode output: {exc}", file=sys.stderr)
        except Exception:
            pass
        return 1
    except OSError as exc:
        print(f"keel: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = ["build_parser", "main"]
