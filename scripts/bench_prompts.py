#!/usr/bin/env python3
"""Measure Keel skill token cost against a configurable context budget.

Pure standard library. Run from anywhere inside the repo:

    python scripts/bench_prompts.py
    python scripts/bench_prompts.py --budget 8k
    python scripts/bench_prompts.py --budget 64k --fail-over

The script reports both progressive-disclosure costs (skill metadata, one
loaded skill) and always-on costs (the full pack, bundled exports for every
agent target). The budget is the slice of context you are willing to spend on
skill instructions, not the model's total window.
"""

from __future__ import annotations

import argparse
import math
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import KeelError, find_pack_root, load_catalog  # noqa: E402
from keel.frontmatter import estimate_tokens  # noqa: E402
from keel.table import format_table  # noqa: E402
from keel.targets import TARGET_NAMES, get_target, render_export  # noqa: E402


def parse_budget(value: str) -> int:
    """Parse a positive token budget such as ``8000``, ``8k``, or ``1.5k``."""

    cleaned = str(value).strip().lower().replace("_", "")
    multiplier = 1
    if cleaned.endswith("k"):
        multiplier = 1_000
        cleaned = cleaned[:-1]
    elif cleaned.endswith("m"):
        multiplier = 1_000_000
        cleaned = cleaned[:-1]
    try:
        number = float(cleaned)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"invalid budget {value!r}; use a number like 8000 or 8k"
        ) from exc
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("budget must be a positive number of tokens")
    scaled = number * multiplier
    if not math.isfinite(scaled):
        raise argparse.ArgumentTypeError(
            f"budget {value!r} is too large; use a finite number of tokens"
        )
    tokens = int(round(scaled))
    if tokens <= 0:
        raise argparse.ArgumentTypeError("budget must be at least 1 token")
    return tokens


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Measure Keel skill token cost against a context budget. "
            "Estimator: ceil(characters / 4)."
        )
    )
    parser.add_argument(
        "--budget",
        type=parse_budget,
        default=parse_budget("24k"),
        metavar="TOKENS",
        help="Token budget for loaded skill instructions; accepts 8000, 8k, 1.5k (default: 24k)",
    )
    parser.add_argument(
        "--root",
        default=None,
        metavar="DIR",
        help="Path to the keel-skills pack (default: auto-discover)",
    )
    parser.add_argument(
        "--fail-over",
        action="store_true",
        help="Exit with status 1 if any scenario exceeds the budget",
    )
    return parser


def _status(tokens: int, budget: int) -> tuple[str, str, str, bool]:
    pct = (tokens / budget) * 100.0
    fits = tokens <= budget
    return (
        f"{tokens:,}",
        f"{pct:.1f}%",
        "FITS" if fits else "OVER",
        f"{budget - tokens:+,}",
    )


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(errors="replace")
            except (AttributeError, ValueError, OSError):
                pass
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        root = find_pack_root(args.root)
        catalog = sorted(load_catalog(root), key=lambda skill: skill.name)
    except KeelError as exc:
        print(f"bench_prompts.py: error: {exc}", file=sys.stderr)
        return 1
    budget = args.budget

    per_skill = sorted(
        ((skill.name, estimate_tokens(skill.raw)) for skill in catalog),
        key=lambda pair: (-pair[1], pair[0]),
    )
    metadata_tokens = sum(
        estimate_tokens(f"{skill.name}: {skill.description}\n") for skill in catalog
    )

    print("Keel prompt budget bench")
    print(f"Pack: {root.as_posix()} | skills: {len(catalog)} | estimator: ceil(chars / 4), approximate")
    print(f"Budget: {budget:,} tokens for loaded skill instructions (change with --budget)")
    print()

    rows: list[list[str]] = []
    any_over = False
    for name, tokens in per_skill:
        tokens_s, pct_s, status, headroom = _status(tokens, budget)
        if status == "OVER":
            any_over = True
        rows.append([name, tokens_s, pct_s, status, headroom])
    total_tokens = sum(tokens for _, tokens in per_skill)
    total_s, pct_s, status, headroom = _status(total_tokens, budget)
    if status == "OVER":
        any_over = True
    rows.append(["TOTAL", total_s, pct_s, status, headroom])

    print("Per-skill cost (canonical SKILL.md)")
    print(
        format_table(
            ["Skill", "Tokens", "Budget %", "Status", "Headroom"],
            rows,
            right=(1, 2, 3, 4),
        )
    )
    print()

    scenarios: list[tuple[str, int]] = []
    scenarios.append(("Skill metadata (name + description)", metadata_tokens))
    canonical_tokens = [tokens for _, tokens in per_skill]
    median_tokens = int(round(statistics.median(canonical_tokens))) if canonical_tokens else 0
    scenarios.append(("Single skill (median)", median_tokens))
    if per_skill:
        largest_name, largest_tokens = max(per_skill, key=lambda pair: (pair[1], pair[0]))
        scenarios.append((f"Single skill (largest: {largest_name})", largest_tokens))
    scenarios.append(("All skills (canonical SKILL.md)", total_tokens))
    for target_name in TARGET_NAMES:
        target = get_target(target_name)
        bundle_tokens = estimate_tokens(render_export(catalog, target_name))
        scenarios.append(
            (f"Bundled export: {target_name} ({target.export_path_hint})", bundle_tokens)
        )

    scenario_rows: list[list[str]] = []
    for label, tokens in scenarios:
        tokens_s, pct_s, status, headroom = _status(tokens, budget)
        if status == "OVER":
            any_over = True
        scenario_rows.append([label, tokens_s, pct_s, status, headroom])

    print("Scenarios")
    print(
        format_table(
            ["Scenario", "Tokens", "Budget %", "Status", "Headroom"],
            scenario_rows,
            right=(1, 2, 3, 4),
        )
    )
    print()
    print("How to read: metadata is the progressive-disclosure cost paid up front; a skill body")
    print("loads only when its trigger matches. Bundle exports are the always-on alternative.")
    print("The budget is the context you allocate to skill instructions, not the model window.")

    if args.fail_over and any_over:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
