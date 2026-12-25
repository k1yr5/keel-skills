# Examples

These files are generated bundles of all 20 Keel skills: one instruction file per agent target, ready to copy, diff, or adapt. They are checked by the test suite and CI so they cannot silently drift from `skills/`.

| File | Target | Use it as | Est. tokens |
| --- | --- | --- | ---: |
| [`AGENTS.md`](AGENTS.md) | Codex | `AGENTS.md` at project root | 20,712 |
| [`CLAUDE.md`](CLAUDE.md) | Claude Code | `CLAUDE.md` at project root | 20,713 |
| [`GEMINI.md`](GEMINI.md) | Gemini CLI | `GEMINI.md` at project root | 20,713 |
| [`opencode/AGENTS.md`](opencode/AGENTS.md) | OpenCode | `AGENTS.md` at project root | 20,713 |
| [`cursor/keel-skills.mdc`](cursor/keel-skills.mdc) | Cursor | `.cursor/rules/keel-skills.mdc` | 20,784 |

Cursor export carries `alwaysApply: false` so the bundle is available on demand rather than pinned to every request. Set it to `true` only if you accept the always-on cost; the default is deliberately conservative.

## Regenerate

```bash
python -m keel export --target codex    --output examples/AGENTS.md
python -m keel export --target claude   --output examples/CLAUDE.md
python -m keel export --target gemini   --output examples/GEMINI.md
python -m keel export --target cursor   --output examples/cursor/keel-skills.mdc
python -m keel export --target opencode --output examples/opencode/AGENTS.md
```

## Bundle vs. per-skill install

A bundle is always-on context. Per-skill installs (`python -m keel install all --target claude --dest your-project`) are progressive-disclosure: the agent sees each skill's name and description up front and loads a body only when its trigger matches.

From `python scripts/bench_prompts.py --budget 24k` at the time of writing:

| Scenario | Tokens | Share of 24k budget |
| --- | ---: | ---: |
| Skill metadata (name + description for all 20) | 1,029 | 4.3% |
| One median skill body | 1,057 | 4.4% |
| One bundled export (all 20 skills) | ~20,700 | ~86% |

Use per-skill installs by default. Use a bundle when your agent has no skill discovery or you want a single reviewable file for a small custom setup. Try `python scripts/bench_prompts.py --budget 8k` to see which scenarios overflow a tight budget.

## Adapting a bundle

Every bundle starts with a short "How to apply this bundle" preamble and then one H2 section per skill. Each skill keeps its description, trigger, full procedure, anti-patterns, checklist, and example. Sub-headings are demoted one level (`## The Rule` becomes `### The Rule`) so the document hierarchy stays clean.

You can merge a bundle into an existing instruction file by keeping the `<!-- keel-skills:begin ... -->` and `<!-- keel-skills:end -->` markers and copying everything between them. If you edit a generated file by hand, the next regeneration or CI drift check will overwrite or flag it; change the skill under `skills/` instead.
