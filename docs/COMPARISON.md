# How keel-skills Compares

There are excellent agent-skill projects out there, and several of them are much bigger than this one. This page is a fair look at where keel-skills fits, what it deliberately does not do, and when you should choose something else.

**Snapshot:** December 25, 2026. Other projects move quickly and their counts and features change; read their READMEs before deciding. We compared public documentation and repository contents. Star counts were not used as a quality signal, and nothing here is paid placement.

The projects compared:

| Short name | Repository |
| --- | --- |
| **keel-skills** | this repository |
| **mattpocock/skills** | [`mattpocock/skills`](https://github.com/mattpocock/skills) |
| **Superpowers** | [`obra/superpowers`](https://github.com/obra/superpowers) |
| **ECC** | [`affaan-m/ECC`](https://github.com/affaan-m/ECC) (formerly `everything-claude-code`) |
| **Ponytail** | [`DietrichGebert/ponytail`](https://github.com/DietrichGebert/ponytail) |
| **Karpathy guidelines** | [`multica-ai/andrej-karpathy-skills`](https://github.com/multica-ai/andrej-karpathy-skills) (the old `forrestchang` URL redirects here) |
| **awesome-skills** | [`travisvn/awesome-claude-skills`](https://github.com/travisvn/awesome-claude-skills) |

"awesome-skills" is a generic name; we mean Travis VN's curated "Awesome Claude Skills" list. If you meant a different directory, the row about directories still applies.

---

## At a glance

| Project | What it is | Scope | Harness reach | Install and tooling | License |
| --- | --- | --- | --- | --- | --- |
| **keel-skills** | Curated pack of engineering guardrail skills plus a stdlib CLI | 20 core skills + 10 optional community skills in the repo; every core skill is one `SKILL.md` with a fixed five-section shape | Claude Code, Codex, OpenCode, Gemini CLI (native skill layout), Cursor (`.mdc` rules), custom path; bundle exports for `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/keel-skills.mdc` | Python stdlib CLI: `list`, `show`, `install`, `lint`, `stats`, `new`, `export`, `index`, plus `scripts/bench_prompts.py` for token-budget scenarios; zero runtime dependencies; no network calls | MIT |
| **mattpocock/skills** | Matt Pocock's engineering workflow library, "Skills for Real Engineers" | 58 skills in the current skills.sh listing, spanning spec, triage, tickets, TDD, research, code review, PR, and more | Claude Code, Codex, and other skill-capable agents; uses explicit user-invoked vs model-invoked conventions per harness | Distributed through the skills CLI (`npx skills add mattpocock/skills`), agent plugin flows, and releases; no dedicated lint/stats CLI | MIT |
| **Superpowers** | A complete software-development methodology built from composable skills, plugins, and a bootstrap | End-to-end workflow: brainstorming, plans, worktrees, subagent-driven development, TDD, code review, finishing branches, plus a skills library and writing-skills guide | Broad multi-harness plugin support: Claude Code, Codex app/CLI, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity, Kimi, Pi, and others, usually installed separately per harness | Per-harness plugins/marketplaces/extensions, hooks, and a contributor eval harness (Quorum); some skills are mandatory workflow steps by design | MIT |
| **ECC** | A full agent-harness optimization layer: skills, agents, hooks, rules, memory, and security tooling | Very large: hundreds of skills, dozens of subagents, legacy command shims, always-loaded rules, memory/instinct tooling, and the AgentShield scanner | Claude Code first, with adapters/installers for Codex, Cursor, OpenCode, Gemini, and others | Plugin/marketplace, npm installer, and harness-specific adapters; hooks and auto-loaded rules add moving parts | MIT |
| **Ponytail** | One opinionated "laziest senior dev" prompt shipped as a persona across many hosts | One core skill and prompt, plus review/audit/debt/gain/task-to-pr commands, hooks, a benchmark suite, and an `AGENTS.md` compact version | Claude Code and Codex plugins, Cursor hooks, other skill-capable hosts through the skills CLI, and any agent that reads `AGENTS.md`; plugin hooks need Node | Plugin marketplaces, `npx skills add`, hooks, commands, and a benchmark harness; publishes measured results and has a live cost/token band in Claude Code | MIT |
| **Karpathy guidelines** | One distilled `CLAUDE.md` (also packaged as a skill and Cursor rule) based on Andrej Karpathy's observations about LLM coding pitfalls | One file, four principles: Think Before Coding, Simplicity First, Surgical Changes, Goal-Driven Execution | Claude Code plugin or project `CLAUDE.md`; Cursor rule included | Copy `CLAUDE.md`, `curl` it, or install the Claude Code plugin; no CLI, linting, or per-skill tooling | MIT |
| **awesome-skills** | A curated "awesome list" of skills, resources, and tools, mostly Claude-oriented | Directory of links to official and community skills, tools, guides, and security notes; it is not itself an installable skill pack | Claude-focused listings; agents are whatever the linked projects support | Read on GitHub; no installer, linter, or token tooling | No license shown on the repo page at this snapshot; check with the maintainer before reusing its text |

---

## Capability matrix

Legend: **●** first-class or built in · **◐** partial, external, or via add-on · **○** not a focus / no documented equivalent. "Not documented" means we did not find it in the project's public docs or repository structure at the snapshot; it does not mean the maintainers could never add it.

| | keel-skills | mattpocock/skills | Superpowers | ECC | Ponytail | Karpathy | awesome-skills |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Standalone, single-purpose skills | ● | ● | ◐ | ◐ | ○ | ○ | ○ |
| Cross-harness install targets | ● (6) | ◐ | ● | ◐ | ● | ◐ | ○ |
| Bundle export to one always-on rules file | ● | ○ | ○ | ○ | ◐ | ● | ○ |
| Enforced skill schema linter | ● | ○ | ○ | ○ | ○ | ○ | ○ |
| Per-skill token-cost statistics | ● | ○ | ○ | ○ | ◐ | ○ | ○ |
| Hooks / always-on automation | ○ | ○ | ● | ● | ● | ○ | ○ |
| Subagents or parallel orchestration | ○ | ● | ● | ● | ◐ | ○ | ○ |
| Complete SDLC workflow methodology | ○ | ● | ● | ● | ○ | ○ | ○ |
| Published before/after behavior benchmarks | ○ | ○ | ○ | ○ | ● | ○ | ○ |

### Notes on the matrix

- **Standalone skills.** keel's 20 core skills are independent: each can be installed and understood alone. Superpowers and ECC contain skills too, but they are part of larger systems with plugins, agents, or hooks. Ponytail and Karpathy are intentionally single-prompt or single-file approaches.
- **Cross-harness installs.** keel has one CLI that writes the right layout for six targets. Superpowers and Ponytail reach at least as many hosts, often more, through per-harness plugins; the tradeoff is more install surfaces and, for Ponytail's hooks, a Node requirement. ECC is Claude-first with adapters. Karpathy ships a Claude plugin plus a Cursor rule and a `CLAUDE.md`.
- **Bundle export.** keel can render all skills into one target-specific file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or `.cursor/rules/keel-skills.mdc`). Karpathy's project is already a single file. Ponytail provides a compact `AGENTS.md` version of its core prompt, while its commands and hooks live elsewhere. The others are consumed through their plugins or skill loaders.
- **Linter.** keel's `keel lint` checks frontmatter fields, character limits, the five required sections, numbered steps, bullet/checklist counts, duplicate sections, token thresholds, and `skills.json` freshness. We found no documented equivalent in the other projects. That is not a criticism: Superpowers invests in behavior evals, Ponytail in benchmarks, and ECC in a security scanner; those check different things.
- **Token stats.** `keel stats` reports per-skill canonical and body token estimates plus per-target overhead. Ponytail's Claude Code status band and benchmark report real session cost and token usage, which is a different and arguably more direct measurement for its one persona. keel's numbers are an estimate (`ceil(chars / 4)`), not billed tokens.
- **Hooks and orchestration.** keel has none by design. It does not start daemons, register lifecycle hooks, inject prompts, or launch subagents. Superpowers and ECC lean heavily into these capabilities, and Ponytail uses hooks for its band and commands. If you want enforcement that does not depend on the model choosing to load a skill, choose one of those.
- **Methodology and benchmarks.** Superpowers is a full workflow with mandatory steps; mattpocock/skills covers planning, specs, tickets, implementation, and retro; ECC bundles a broad harness operating system. keel is a flat pack of guardrails, not a process framework. Ponytail publishes before/after behavior benchmark results for its persona; keel has not published any and makes no measured behavior claims. The examples in [`SHOWCASE.md`](SHOWCASE.md) are illustrative. keel does ship `scripts/bench_prompts.py`, which measures token cost against a context budget — cost accounting, not a behavior benchmark. Superpowers includes an eval harness for contributors rather than published comparative results.

---

## Where keel-skills is the right choice

- **You want guardrails, not a framework.** You want an agent to stop over-engineering, find root causes, keep diffs scoped, and stop claiming unverified success. You do not want to adopt a new development methodology to get that.
- **You need a reviewable, linted pack.** Every skill has the same five sections and hard limits, and `keel lint` fails CI on schema drift, missing sections, or stale `skills.json`. Skills are plain Markdown a human can read in one sitting.
- **You switch agents or support a mixed team.** One `keel install <skill> --target <target>` covers Claude Code, Codex, OpenCode, Cursor, and Gemini CLI; `keel export` produces a bundle for anything that reads `AGENTS.md`.
- **You care about dependency and data hygiene.** The CLI is Python standard library only. It makes no network calls. After cloning the repo, every command works offline.
- **You want to control context cost.** Install individual skills per project instead of dumping everything into an always-on file, and use `keel stats` to see the cost before you export.

## Where another project is the better choice

| Choose this | When |
| --- | --- |
| **mattpocock/skills** | You want a seasoned engineer's full toolkit for planning, specs, triage, tickets, TDD, research, and PRs, with a much wider library of 58 skills. |
| **Superpowers** | You want a complete, opinionated development methodology with brainstorming, written plans, git worktrees, subagent-driven execution, mandatory TDD, and cross-harness plugins. |
| **ECC** | You want an all-in-one harness setup: hundreds of skills, dozens of agents, hooks, rules, persistent memory, language packs, and a security scanner. |
| **Ponytail** | You want one focused "lazy senior dev" persona active every session, with slash commands, hooks, a live cost band, and published benchmarks behind it. |
| **Karpathy guidelines** | You want one short, always-on `CLAUDE.md` with four principles and almost zero machinery. |
| **awesome-skills (or another directory)** | You want to browse and compare many community skills and tools before deciding what to install. |

## What keel-skills is not

- **Not a plugin or hook system.** Nothing runs behind your agent's back. If the agent does not load `SKILL.md` files and you have not exported a rules file, nothing changes.
- **Not an agent orchestrator.** There are no subagents, worktrees, issue-tracker integrations, or slash commands.
- **Not a giant library.** 20 core skills and 10 optional community skills is deliberate. The goal is a small set of rules an agent can actually follow, not a catalog to scroll.
- **Not benchmark-proven.** We have not measured behavior improvements, token savings, or pass-rate deltas against a baseline. `scripts/bench_prompts.py` measures prompt budget, not agent performance. Treat the showcase as a description of intended behavior, not evidence. If you need published before/after behavior benchmarks, start with Ponytail's results and run your own evaluation.
- **Not a replacement for project instructions.** Skills are general engineering judgment. Your architecture, domain rules, and explicit user instructions still come first.

## Can you combine them?

Yes. They operate at different layers, provided you do not make two tools own the same behavior:

- **Superpowers + keel-skills:** Superpowers supplies the workflow (brainstorm, plan, worktree, subagent execution); keel supplies the per-change review bar (minimal diff, root cause, tested claims). They are complementary. Install only the keel skills you will actually use so the bundle stays small.
- **mattpocock/skills + keel-skills:** mattpocock/skills is stronger for planning and ticket workflows; keel adds short guardrails. Avoid loading both a `tdd`/`test-driven-development` style skill and redundant keel wording if you notice competing rules; one owner per behavior is better.
- **ECC + keel-skills:** ECC already ships a very large rules and skills set. Adding keel can duplicate concepts. Use keel if you prefer a small, linted, project-scoped guardrail set; use ECC if you want the full harness layer. Audit overlaps before enabling both.
- **Ponytail + keel-skills:** Do not run Ponytail's core persona and keel's `lazy-senior-dev` at the same time; they cover the same "smallest correct change" instinct with different specificity. Pick one. keel's other skills can still complement Ponytail, but expect overlapping intent.
- **Karpathy guidelines + keel-skills:** The Karpathy file is an always-on philosophy; keel skills are on-demand procedures. `minimal-diff` and `test-before-claim` add concrete steps to principles the file already states. That overlap is mostly harmonious, but keep the combined always-on text short.

---

## How this comparison was made

- We read each project's public README and repository details on December 25, 2026, plus keel's own CLI source and skill files.
- Counts for fast-moving projects (skills, agents, stars) change frequently. Where a count comes from a third-party listing, such as skills.sh, we say so.
- "Not documented" in the capability matrix means we did not find the capability in public docs or repository structure at the snapshot. If a project ships a feature we missed, corrections are welcome.
- No star counts, download counts, or trending rankings were used to rank quality. Popularity is not the same as fit.
- The goal is not to claim keel wins. It is to help you pick the right tool — sometimes that tool is not keel.
