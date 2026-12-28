# Your agent is not dumb. It is untethered.

![Keel Skills banner: Skills that stop your agent from writing slop.](assets/banner.svg)

[![skills: 20](https://img.shields.io/badge/skills-20-2f6f4e)](skills/)
[![tests: 335 passing](https://img.shields.io/badge/tests-335%20passing-2f6f4e)](tests/)
[![dependencies: 0](https://img.shields.io/badge/dependencies-0-2f6f4e)](pyproject.toml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab)](pyproject.toml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![bundle: 20.8k tokens](https://img.shields.io/badge/bundle-20.8k%20tokens-6f42c1)](#prompt-budget-bench)

**Keel Skills** is a curated, linted, tested pack of 20 guardrail skills for Claude Code, Codex, OpenCode, Cursor, and Gemini CLI, plus a zero-dependency Python CLI that installs, lints, scores, exports, and benchmarks them.

Your model already knows how to code. Left untethered, it also over-builds, patches symptoms, swallows errors, guesses at APIs it has not read, claims tests pass without running them, and rewrites half the file to fix one line. Keel gives it operating rules with procedures, anti-patterns, checklists, and concrete examples: a keel that keeps the work upright when the model's defaults pull sideways.

```text
$ python -m keel install all --target claude --dest ../your-app
wrote .claude/skills/api-contract-guard/SKILL.md (1045 est. tokens)
wrote .claude/skills/code-review-checklist/SKILL.md (1073 est. tokens)
...
wrote .claude/skills/test-before-claim/SKILL.md (917 est. tokens)
Installed 20 skill(s) for target claude -> ../your-app/.claude/skills (20832 est. tokens)
```

- **20 sharp core skills**, each with `The Rule`, numbered `Procedure`, `Anti-patterns`, `Checklist`, and `Example`.
- **10 opt-in community skills** in [`community-skills/`](community-skills/README.md): domain rules for SQL migrations, accessibility, regex safety, shell safety, concurrency, secrets, i18n, logging, licensing, and performance budgets. They are never installed, exported, or indexed by default.
- **Six install targets**: Claude Code, Codex, OpenCode, Cursor, Gemini CLI, and any custom path.
- **No slop in the pack itself**: a real linter checks frontmatter, sections, step counts, description length, token budget, duplicate names, and `skills.json` freshness.
- **Measured prompt cost**: `keel stats` shows per-skill tokens and per-target overhead; `scripts/bench_prompts.py` tests the whole pack against any context budget.
- **Zero dependencies**: Python 3.10+ standard library only. Works on Linux, macOS, and Windows.

---

## Why this exists

In 2026, developers stopped asking only "which model?" and started asking "what operating rules does it run under?" Skill packs such as [`mattpocock/skills`](https://github.com/mattpocock/skills), [`obra/superpowers`](https://github.com/obra/superpowers), [`affaan-m/ECC`](https://github.com/affaan-m/ECC), and [`DietrichGebert/ponytail`](https://github.com/DietrichGebert/ponytail) showed that people will install behavior and workflow, not just models. [docs/COMPARISON.md](docs/COMPARISON.md) looks at each of them, including when one of them is the better choice for you.

Keel's bet is narrower: behavior that is **curated, versioned, linted, and measurable**. Every skill in this pack is short enough to load on demand, specific enough to change what an agent does on the next edit, and checked by the same CLI that installs it.

---

## The 20 skills

| Skill | What it stops | Load when |
| --- | --- | --- |
| [`lazy-senior-dev`](skills/lazy-senior-dev/SKILL.md) | Overbuilding, speculative config, "just in case" helpers | Any feature or fix that invites new files, options, layers, or dependencies |
| [`root-cause-first`](skills/root-cause-first/SKILL.md) | Symptom patching: retries, sleeps, blanket `try/except` | Debugging a failure, flaky test, regression, or wrong output |
| [`minimal-diff`](skills/minimal-diff/SKILL.md) | Drive-by rewrites, format churn, mixed-intent PRs | Before editing existing code, reviewing a branch, or opening a PR |
| [`read-before-write`](skills/read-before-write/SKILL.md) | Guessing from filenames, memory, or stale docs | At the start of any task in existing or unfamiliar code |
| [`test-before-claim`](skills/test-before-claim/SKILL.md) | "Should pass now" and imagined test results | Before saying fixed, passing, or done |
| [`no-unrequested-abstraction`](skills/no-unrequested-abstraction/SKILL.md) | Factories, interfaces, and frameworks for one implementation | When a design adds indirection or "reusable" machinery |
| [`error-handling-real`](skills/error-handling-real/SKILL.md) | Swallowed exceptions and silent empty defaults | Writing or reviewing I/O, parsing, network, CLI, or validation code |
| [`api-contract-guard`](skills/api-contract-guard/SKILL.md) | Silent renames and breaking changes to callers | Before changing any public function, endpoint, flag, schema, or config key |
| [`context-budget`](skills/context-budget/SKILL.md) | Context bloat, repeated reads, stale post-compaction plans | Long tasks, large repos, huge tool output, or near compaction |
| [`plan-then-build`](skills/plan-then-build/SKILL.md) | Editing before knowing the files, steps, or definition of done | Multi-file features, refactors, migrations, or tasks over ~30 minutes |
| [`security-review`](skills/security-review/SKILL.md) | Injection, broken authz, leaked secrets, unsafe defaults | Touching auth, input parsing, file/network I/O, HTML, or dependencies |
| [`perf-profile-first`](skills/perf-profile-first/SKILL.md) | Speculative optimization and cargo-cult caches | When code is slow, memory-heavy, or a rewrite is proposed |
| [`commit-hygiene`](skills/commit-hygiene/SKILL.md) | Mega-commits, vague messages, stray files | Before staging or committing, or when splitting a messy tree |
| [`refactor-without-breaking`](skills/refactor-without-breaking/SKILL.md) | Behavior changes smuggled inside a "refactor" | Before renaming, extracting, moving modules, or restructuring code |
| [`dependency-skeptic`](skills/dependency-skeptic/SKILL.md) | Reflexive installs and dependency bloat | Before adding, upgrading, or removing packages |
| [`doc-writer`](skills/doc-writer/SKILL.md) | Stale commands, fake examples, feature-list READMEs | Writing READMEs, guides, API docs, docstrings, or changelogs |
| [`debugger-loop`](skills/debugger-loop/SKILL.md) | Shotgun edits and untested guesses on hard bugs | When a failure is intermittent, cross-layer, or stubborn |
| [`code-review-checklist`](skills/code-review-checklist/SKILL.md) | Rubber-stamp LGTMs and style-only nitpicking | Before requesting review, reviewing a PR, or resolving comments |
| [`migration-safe`](skills/migration-safe/SKILL.md) | Big-bang renames, unbounded backfills, no rollback | Before schema changes, backfills, dual-writes, or cutovers |
| [`ship-checklist`](skills/ship-checklist/SKILL.md) | Merging unverified claims with no rollout or rollback plan | Right before opening a PR, merging, tagging, or deploying |

Each skill lives at `skills/<name>/SKILL.md` and follows the same structure:

```markdown
---
name: root-cause-first
description: "Trace every bug to a verified root cause before editing. ..."
when_to_use: "When something is broken, throwing, returning wrong data, ..."
tags: [debugging, root-cause, bugs, reliability]
version: 1.0.0
---
# Root Cause First
## The Rule
## Procedure          # numbered steps, checked by lint
## Anti-patterns      # concrete failure modes
## Checklist          # - [ ] items an agent can verify
## Example            # before/after or command with real numbers
```

---

## Install

Zero dependencies. Python 3.10 or newer. From a clone of this repository, this one line installs the whole pack into any project:

```bash
python -m keel install all --target claude --dest ../your-project
```

Swap `--target` for `codex`, `opencode`, `cursor`, `gemini`, or `path --path DIR`. Omit `--dest` to install into the current directory. Install one skill instead of all with `python -m keel install debugger-loop --target codex --dest ../your-project`. Add `--dry-run` to preview. Every file written is printed with its estimated token cost.

Prefer a console script? From the repository root:

```bash
pip install .
keel list
keel install all --target cursor --dest ../your-project
```

`python -m keel ...` works without installing anything. `pip install .` puts the console script `keel` on your PATH and bundles the skill pack as package data so it works from any directory.

> Keel writes project-local files. Commit them if your whole team should share the skills; add the target folder to `.gitignore` if they are personal.

---

## Quickstart

```bash
# 1. Browse the pack
python -m keel list
python -m keel list --tag debugging
python -m keel show root-cause-first
python -m keel show root-cause-first --json

# 2. Install for your agent (project-local, full pack)
python -m keel install all --target claude   --dest ../app
python -m keel install all --target codex    --dest ../app
python -m keel install all --target opencode --dest ../app
python -m keel install all --target cursor   --dest ../app
python -m keel install all --target gemini   --dest ../app
python -m keel install lazy-senior-dev --target path --path ./my-skills

# 3. Measure cost before you commit to it
python -m keel stats
python -m keel stats --json
python scripts/bench_prompts.py --budget 8k

# 4. Keep the pack honest
python -m keel lint
python -m keel index --check
python -m keel lint --fix-index

# 5. Bundle everything into one instruction file
python -m keel export --target codex --output AGENTS.md
python -m keel export --target claude            # stdout

# 6. Add your own skill (scaffold passes lint out of the box)
python -m keel new review-my-code
```

All commands accept `--root DIR` before the subcommand to point at another copy of the pack. The `KEEL_ROOT` environment variable works too, and when set it is authoritative: an invalid `KEEL_ROOT` fails with an error instead of silently using a different pack.

### `keel new`: add a skill without fighting the format

```text
$ python -m keel new review-my-code
Created skills/review-my-code/SKILL.md
Updated skills.json (21 skill(s))
Next: make the skill specific, then run 'keel lint'.
```

The scaffold is deliberately lint-clean: all five sections, five numbered procedure steps, three anti-patterns, five checklist boxes, an example stub, and a description within bounds. Edit it until it would change an agent's next action, run `python -m keel lint`, and add the new skill's `data-files` entry in `pyproject.toml` so installed wheels ship it. `keel new` refuses to overwrite an existing skill and rolls back if the index cannot be rebuilt.

**Wheel installs vs. a source checkout:** `scripts/bench_prompts.py`, `tests/`, `examples/`, the `.github/` workflow files, and `pyproject.toml` ship only in the source checkout, not in the installed wheel. `keel new` still works from a wheel install, but it edits the pack inside that environment (`<venv>/share/keel-skills`); adding a skill to future wheels still requires a checkout, the `pyproject.toml` data-files entry, and a rebuild.

---

## Compatibility matrix

| Agent | `--target` | Installs to | Installed format | Bundle export file | Notes |
| --- | --- | --- | --- | --- | --- |
| [Claude Code](https://docs.anthropic.com/en/docs/claude-code) | `claude` | `.claude/skills/<name>/SKILL.md` | Agent Skills (`SKILL.md`) | `CLAUDE.md` | Canonical file installed verbatim; Claude loads name + description first and the body on trigger |
| [Codex](https://developers.openai.com/codex/) | `codex` | `.agents/skills/<name>/SKILL.md` | Agent Skills (`SKILL.md`) | `AGENTS.md` | Repository-scoped discovery from `.agents/skills` |
| [OpenCode](https://opencode.ai/docs/) | `opencode` | `.opencode/skills/<name>/SKILL.md` | Agent Skills (`SKILL.md`) | `AGENTS.md` | Project-level skills directory |
| [Cursor](https://docs.cursor.com/context/rules) | `cursor` | `.cursor/rules/<name>.mdc` | Cursor rule (`.mdc`) | `.cursor/rules/keel-skills.mdc` | Frontmatter adapted to `description`, empty `globs`, `alwaysApply: false`; body preserved |
| [Gemini CLI](https://github.com/google-gemini/gemini-cli) | `gemini` | `.gemini/skills/<name>/SKILL.md` | Agent Skills (`SKILL.md`) | `GEMINI.md` | Project-level skills directory |
| Any agent / custom layout | `path` | `<path>/<name>/SKILL.md` | Agent Skills (`SKILL.md`) | `AGENTS.md` | Requires `--path DIR`; ignores `--dest` |

**How export differs from install:** `install` writes one file per skill into the agent's skills or rules directory so the agent can load only the skills it needs. `export` renders one bundled instruction file with a short "how to apply" preamble, a metadata line per skill, the full skill bodies, and section headings demoted one level. For Cursor, export adds its own `.mdc` frontmatter with `alwaysApply: false`; flip it to `true` only if you accept the always-on token cost shown by the bench.

Checked-in bundles live in [`examples/`](examples/): [`AGENTS.md`](examples/AGENTS.md) (Codex), [`CLAUDE.md`](examples/CLAUDE.md), [`GEMINI.md`](examples/GEMINI.md), [`opencode/AGENTS.md`](examples/opencode/AGENTS.md), and [`cursor/keel-skills.mdc`](examples/cursor/keel-skills.mdc). CI regenerates and diffs them against the CLI on every push.

---

## Prompt budget bench

`scripts/bench_prompts.py` is a pure-stdlib script that measures what the pack costs against a context budget you choose. The estimator is `ceil(characters / 4)`: deterministic, dependency-free, and approximate. It is useful for comparing skills and targets, not for predicting a specific model's tokenizer to the token.

```bash
python scripts/bench_prompts.py                     # default budget: 24k tokens
python scripts/bench_prompts.py --budget 8k         # tight budget: shows what fits and what overflows
python scripts/bench_prompts.py --budget 8k --fail-over   # exit 1 if any scenario is OVER (for CI)
```

Excerpt from the current pack at the default 24,000-token budget:

```text
Budget: 24,000 tokens for loaded skill instructions (change with --budget)

Scenarios
Scenario                                                Tokens  Budget %  Status  Headroom
------------------------------------------------------  ------  --------  ------  --------
Skill metadata (name + description)                      1,029      4.3%    FITS   +22,971
Single skill (median)                                    1,057      4.4%    FITS   +22,943
Single skill (largest: migration-safe)                   1,181      4.9%    FITS   +22,819
All skills (canonical SKILL.md)                         20,832     86.8%    FITS    +3,168
Bundled export: claude (CLAUDE.md)                      20,713     86.3%    FITS    +3,287
Bundled export: codex (AGENTS.md)                       20,712     86.3%    FITS    +3,288
Bundled export: cursor (.cursor/rules/keel-skills.mdc)  20,784     86.6%    FITS    +3,216
```

What the numbers mean:

- **1,029 tokens** is the always-on metadata cost when an agent exposes skill names and descriptions and loads bodies on demand.
- **~1,057 tokens** is the median cost of loading one full skill. That is the normal mode: install the pack, load one or two relevant skills.
- **~20.7k tokens** is the cost of exporting every skill into one always-on instruction file. Under a tight 8k budget, the bench marks that bundle `OVER` on purpose. Prefer per-skill installs unless your context budget can afford the bundle.

`keel stats` breaks the same estimate down per skill and shows the per-target overhead:

```text
Target    Layout                            Rendered  Overhead  Avg/skill
--------  --------------------------------  --------  --------  ---------
claude    .claude/skills/<name>/SKILL.md       20832      2417      120.8
codex     .agents/skills/<name>/SKILL.md       20832      2417      120.8
opencode  .opencode/skills/<name>/SKILL.md     20832      2417      120.8
cursor    .cursor/rules/<name>.mdc             19596      1181       59.0
gemini    .gemini/skills/<name>/SKILL.md       20832      2417      120.8
path      <path>/<name>/SKILL.md               20832      2417      120.8
```

*Overhead = rendered skill tokens minus body tokens; it covers frontmatter and target adaptation. Cursor is lower because its frontmatter keeps only the description plus rule fields instead of the full canonical metadata.*

---

## How the linter keeps the pack sharp

`python -m keel lint` is not a YAML vibe check. Each skill must pass these rules; warnings do not fail the run, errors do.

| Gate | Rule |
| --- | --- |
| Frontmatter | Must parse from our documented YAML subset; only `name`, `description`, `when_to_use`, `tags`, `version` are allowed; all five are required |
| Name | Lowercase slug (`a-z`, `0-9`, single hyphens), 2–64 chars, must equal its directory name, must be unique across the pack |
| Description | One line, 40–240 characters; says what the skill enforces and when to load it |
| `when_to_use` | One line, 20–320 characters |
| Tags | 1–6 unique lowercase-hyphen slugs |
| Version | Semantic version (`1.0.0`, `0.1.0`, pre-release suffixes allowed) |
| Sections | Exact five H2 sections: `The Rule`, `Procedure`, `Anti-patterns`, `Checklist`, `Example`; headings inside code fences are ignored; missing or duplicate sections fail; wrong order or extra sections warn |
| Content shape | Rule ≥ 40 chars; Procedure ≥ 3 numbered steps numbered 1..N without gaps; Anti-patterns ≥ 3 bullets; Checklist ≥ 4 unchecked `- [ ]` boxes; Example ≥ 80 chars |
| Token estimate | Warn above 1,200 tokens, fail above 1,600 (current max: 1,181) |
| Files and index | Every directory under `skills/` must contain `SKILL.md`; stray files fail; `skills.json` must exactly match the generated index (error `index-stale` or `index-missing`) |

`keel lint --json` emits machine-readable results (`ok`, `error_count`, per-skill token counts, every issue with severity, code, subject, and message). `keel lint --fix-index` regenerates `skills.json` first. `keel lint --no-index` skips the index gate while iterating on a skill.

### Token estimator

Token counts use `ceil(len(text) / 4)`. That is the standard English-prose approximation, and it is intentionally conservative about its own accuracy: code samples and non-Latin text will differ under real tokenizers. The estimator lives in one function (`keel.frontmatter.estimate_tokens`) so calibration and replacement are easy to evaluate. The estimator is not a substitute for your provider's tokenizer; it is a fast, reproducible way to keep skills small and compare them fairly.

---

## Architecture

```text
keel-skills/
├── skills/
│   └── <name>/SKILL.md        # 20 source-of-truth skills, canonical agent-skills format
├── skills.json                # generated index; lint fails when stale
├── keel/
│   ├── __init__.py            # package version
│   ├── __main__.py            # python -m keel
│   ├── frontmatter.py         # YAML-subset parser + token estimator
│   ├── catalog.py             # skill loading, section extraction, index, root discovery
│   ├── lint.py                # every lint rule and JSON-ready report
│   ├── targets.py             # target layout registry, Cursor adaptation, bundle export
│   ├── installer.py           # install skills into target directories
│   ├── stats.py               # per-skill tokens + per-target overhead
│   ├── scaffold.py            # lint-clean starter for `keel new`
│   ├── table.py               # plain-text table formatting
│   └── cli.py                 # argparse entry point for `keel` / `python -m keel`
├── scripts/
│   └── bench_prompts.py       # token cost vs configurable context budget
├── tests/
│   └── test_keel.py           # core stdlib unittest suite (104 tests; 335 across tests/)
├── assets/                    # banner.svg and logo.svg
├── examples/                  # checked-in exports for Codex, Claude, Gemini, OpenCode, Cursor
├── community-skills/          # 10 opt-in domain skills; copied manually, never installed by default
├── docs/                      # FAQ, comparison, writing guide, showcase, demo script, pitch
├── launch/LAUNCH.md           # Show HN, X thread, Reddit drafts, title hooks
├── .github/workflows/ci.yml   # tests on Linux + Windows, example drift, install smoke, wheel job
├── .github/ISSUE_TEMPLATE/    # bug report, feature request, and skill proposal forms
├── pyproject.toml             # console script + pack data files
├── SECURITY.md                # prompt-injection threat model and vulnerability reporting
├── CHANGELOG.md               # release notes for pack, CLI, and index
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE                    # MIT
└── README.md
```

### Docs and the community shelf

- [FAQ](docs/FAQ.md): install locations, context cost, updating skills, and design tradeoffs.
- [Comparison](docs/COMPARISON.md): an honest look at keel-skills next to `mattpocock/skills`, Superpowers, ECC, Ponytail, and others, including when to choose them instead.
- [Writing Skills](docs/WRITING_SKILLS.md): how to write a rule an agent will actually follow.
- [Showcase](docs/SHOWCASE.md), [Demo Script](docs/DEMO_SCRIPT.md), and [Pitch](docs/PITCH.md): illustrative before/after and demo material.
- [Community Skills](community-skills/README.md): 10 opt-in skills outside the core pack. `keel install`, `keel export`, and `skills.json` intentionally ignore this directory; read a skill, copy it manually, and pin it in your repo.
- [Security Policy](SECURITY.md): skills are prompts, not sandboxed code. Read the threat model, hidden-content review process, and private reporting steps before installing any third-party skill.
- [Changelog](CHANGELOG.md), [Code of Conduct](CODE_OF_CONDUCT.md), and [Contributing](CONTRIBUTING.md).

Design decisions worth knowing:

- **One source of truth.** Skills live only in `skills/`. `skills.json`, installs, exports, stats, and the bench are all derived from those files.
- **No YAML dependency.** `frontmatter.py` parses exactly the subset a skill needs and rejects anchors, flow mappings, and ambiguous syntax with clear errors. Fields are single-line strings or simple lists, so there is no ambiguity about what an agent sees.
- **Agent Skills first, adaptation where needed.** Claude Code, Codex, OpenCode, Gemini CLI, and custom paths consume the canonical `SKILL.md` layout. Cursor gets a `.mdc` rule with adapted frontmatter and the same body.
- **Pack discovery.** Without `--root`, the CLI uses a set `KEEL_ROOT` if valid (an invalid value is an error, never a silent fallback). Otherwise it checks the current directory and its parents, the package checkout, and installed `share/keel-skills` data bundled in the wheel.

---

## Related: fleetdeck, sentinel-rt

Keel Skills is part of a larger crew of building blocks. Two sibling projects:

- **[fleetdeck](https://github.com/k1yr5/fleetdeck)** — runs one task through Claude Code, Codex, OpenCode, Gemini CLI, or a custom command in parallel git worktrees, snapshots each diff, tests and ranks the candidates, then merges the winner. Pair it with Keel skills when every agent in the fleet should work under the same rules.
- **[sentinel-rt](https://github.com/k1yr5/sentinel-rt)** — stdlib Python pentest orchestrator that enforces scope before every network action, re-requests each finding for fresh proof, and writes Markdown and JSON reports sealed by a SHA-256 manifest.

---

## Limitations

Read these before installing; they are the honest edges of what Keel does today.

- **Skills are prompts, not enforcement.** They steer what the model does; they do not sandbox it, block commands, or guarantee behavior. A model can still ignore a skill. See [SECURITY.md](SECURITY.md) for the threat model.
- **No behavioral benchmark yet.** `scripts/bench_prompts.py` and `keel stats` measure token cost, not whether output improves. Published before/after evidence is still on the roadmap, so treat the guardrail claims as informed engineering judgment, not a measured effect size.
- **Token counts are estimates.** `ceil(characters / 4)` is reproducible and dependency-free, but it is not a real tokenizer. Code-heavy skills, CJK text, and provider-specific tokenizers will differ.
- **Project-local installs only.** There is no user-level `--scope user` install or version lockfile yet; re-run `keel install` after pulling a newer pack.
- **No hooks or orchestration.** Keel does not run daemons, register lifecycle hooks, or launch subagents. Use [fleetdeck](https://github.com/k1yr5/fleetdeck) or another orchestrator if you want that.
- **Core pack is 20 skills; the community shelf is separate.** The 10 skills in `community-skills/` are opt-in examples that are not linted, installed, exported, or indexed by default. Read one before copying it.
- **CI covers Linux and Windows only.** Tests run on Python 3.10, 3.12, and 3.13 with the standard library alone; macOS should work for the same reason but is not in the CI matrix. Real-world agent behavior also varies by harness and model version.

## Roadmap

- [x] 20 curated, linted, tested skills with consistent structure
- [x] Zero-dependency CLI: `list`, `show`, `install`, `lint`, `stats`, `new`, `export`, `index`
- [x] Install targets for Claude Code, Codex, OpenCode, Cursor, Gemini CLI, and custom paths
- [x] `skills.json` index generation and lint freshness check
- [x] Stdlib test suite covering parser, lint failures, every install target, export, and scaffolding
- [x] Prompt-budget bench and per-target overhead stats
- [x] CI on Linux and Windows plus wheel/console-script packaging check
- [x] Opt-in community shelf with 10 domain skills, kept outside install, export, and index paths
- [x] Threat model and review process for community skills (see [SECURITY.md](SECURITY.md))
- [ ] `keel eval`: scripted before/after tasks that measure whether a skill actually changes agent behavior
- [ ] Tokenizer calibration for major model families alongside the `chars / 4` estimate
- [ ] User-level installs (`--scope user`) and lockfile-style version pinning for teams
- [ ] Before/after benchmark corpus for Cursor, Codex, Claude Code, OpenCode, and Gemini CLI
- [ ] Promote community skills into the core pack after behavioral evidence and a `1.0.0` review

---

## Contributing

Yes, please. Sharpen an existing skill, add one that fills a real gap, or break the linter. Read [CONTRIBUTING.md](CONTRIBUTING.md), run `python -m keel lint` and `python -m unittest discover -s tests -v`, and open a focused PR.

If you are adding a skill: `python -m keel new my-skill`, edit it until every line would change an agent's next action, run `python -m keel index`, and update the `data-files` table in `pyproject.toml`.

---

## Feedback and contributions

If a rule in this pack changed how your agent behaved, or a failure mode is missing, open an issue or send a PR. Sharpen an existing skill, add one that fills a real gap, or break the linter.

**License:** [MIT](LICENSE). Use it, fork it, ship it, teach with it.
