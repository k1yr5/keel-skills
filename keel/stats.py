"""Token-cost statistics for skills and agent targets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .catalog import load_catalog
from .frontmatter import canonical_skill_text, estimate_tokens
from .table import format_table
from .targets import TARGET_NAMES, get_target, normalize_text, render_skill


@dataclass(frozen=True)
class SkillCost:
    name: str
    version: str
    tags: tuple[str, ...]
    canonical_tokens: int
    body_tokens: int
    description_chars: int


@dataclass(frozen=True)
class TargetCost:
    target: str
    layout: str
    rendered_tokens: int
    overhead_tokens: int
    avg_overhead_per_skill: float


@dataclass(frozen=True)
class PackStats:
    count: int
    canonical_tokens: int
    body_tokens: int
    skills: tuple[SkillCost, ...]
    targets: dict[str, TargetCost]

    def to_dict(self) -> dict[str, Any]:
        return {
            "count": self.count,
            "canonical_tokens": self.canonical_tokens,
            "body_tokens": self.body_tokens,
            "skills": [
                {
                    "name": item.name,
                    "version": item.version,
                    "tags": list(item.tags),
                    "canonical_tokens": item.canonical_tokens,
                    "body_tokens": item.body_tokens,
                    "description_chars": item.description_chars,
                }
                for item in self.skills
            ],
            "targets": {
                name: {
                    "layout": cost.layout,
                    "rendered_tokens": cost.rendered_tokens,
                    "overhead_tokens": cost.overhead_tokens,
                    "avg_overhead_per_skill": round(cost.avg_overhead_per_skill, 2),
                }
                for name, cost in self.targets.items()
            },
        }


def compute_stats(root: Path | str) -> PackStats:
    """Compute canonical, body, and per-target rendered token costs."""

    catalog = load_catalog(Path(root).expanduser())
    ordered = sorted(catalog, key=lambda skill: skill.name)
    skill_costs: list[SkillCost] = []
    body_totals = 0
    target_totals = {name: 0 for name in TARGET_NAMES}

    for skill in ordered:
        canonical_text = canonical_skill_text(skill.raw)
        canonical_tokens = estimate_tokens(canonical_text)
        body_text = normalize_text(skill.body.strip("\n"))
        body_tokens = estimate_tokens(body_text) if skill.body.strip() else 0
        body_totals += body_tokens
        for target_name in TARGET_NAMES:
            target_totals[target_name] += estimate_tokens(
                render_skill(skill, target_name)
            )
        skill_costs.append(
            SkillCost(
                name=skill.name,
                version=skill.version,
                tags=tuple(skill.tags),
                canonical_tokens=canonical_tokens,
                body_tokens=body_tokens,
                description_chars=len(skill.description),
            )
        )

    count = len(ordered)
    target_costs: dict[str, TargetCost] = {}
    for target_name in TARGET_NAMES:
        target = get_target(target_name)
        rendered = target_totals[target_name]
        overhead = rendered - body_totals
        target_costs[target_name] = TargetCost(
            target=target_name,
            layout=target.layout,
            rendered_tokens=rendered,
            overhead_tokens=overhead,
            avg_overhead_per_skill=(overhead / count) if count else 0.0,
        )

    return PackStats(
        count=count,
        canonical_tokens=sum(item.canonical_tokens for item in skill_costs),
        body_tokens=body_totals,
        skills=tuple(skill_costs),
        targets=target_costs,
    )


def format_stats_text(stats: PackStats) -> str:
    """Render the human-readable stats report."""

    skill_noun = "skill" if stats.count == 1 else "skills"
    lines: list[str] = []
    lines.append(
        f"Keel stats: {stats.count} {skill_noun} | estimator: ceil(chars / 4), approximate"
    )
    lines.append("")
    lines.append("Skill token cost")
    rows: list[list[Any]] = [
        [
            item.name,
            item.canonical_tokens,
            item.body_tokens,
            item.description_chars,
            item.version,
        ]
        for item in stats.skills
    ]
    rows.append(
        [
            "TOTAL",
            stats.canonical_tokens,
            stats.body_tokens,
            sum(item.description_chars for item in stats.skills),
            "",
        ]
    )
    lines.append(
        format_table(
            ["Skill", "Canonical", "Body", "Desc chars", "Version"],
            rows,
            right=(1, 2, 3),
        )
    )
    lines.append("")
    lines.append(
        "Per-target overhead (rendered skill tokens minus body tokens; "
        "covers frontmatter and adaptation)"
    )
    target_rows: list[list[Any]] = []
    for target_name in TARGET_NAMES:
        cost = stats.targets[target_name]
        target_rows.append(
            [
                cost.target,
                cost.layout,
                cost.rendered_tokens,
                cost.overhead_tokens,
                f"{cost.avg_overhead_per_skill:.1f}",
            ]
        )
    lines.append(
        format_table(
            ["Target", "Layout", "Rendered", "Overhead", "Avg/skill"],
            target_rows,
            right=(2, 3, 4),
        )
    )
    return "\n".join(lines)


__all__ = [
    "PackStats",
    "SkillCost",
    "TargetCost",
    "compute_stats",
    "format_stats_text",
]
