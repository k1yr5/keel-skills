# Keel Skills Launch Kit

Replace `[REPO_URL]` with the public repository URL before posting. Keep the disclosure that you built it. Do not add testimonials, benchmarks, or adoption numbers that do not exist; the honest version is stronger.

Suggested sequence: publish the repo, check that the README one-liner works from a clean clone, then post Show HN and X on a weekday morning (US time), and share the tailored Reddit drafts a few hours later or the next day. Do not paste the same text across subreddits; the two audiences below care about different things.

---

## Title hooks

| # | Hook | Best for |
| --- | --- | --- |
| 1 | **Your agent is not dumb. It is untethered.** | X, README, LinkedIn |
| 2 | **Show HN: Keel Skills – 20 linted guardrail skills for coding agents** | Show HN (74 chars) |
| 3 | **20 skills that stop coding agents from writing slop — and a linter that keeps the skills sharp** | Reddit r/ClaudeAI |
| 4 | **Your coding agent doesn't need a bigger context window. It needs a keel.** | Reddit r/LocalLLaMA |
| 5 | **The prompt is not the problem: tested guardrails for Claude Code, Codex, Cursor, OpenCode and Gemini CLI** | X thread / dev communities |

Backups for Show HN (80 characters or fewer):

- `Show HN: Keel Skills – Guardrails for coding agents that overbuild`
- `Show HN: 20 linted skills to stop coding agents from writing slop`
- `Show HN: Keel – A zero-dependency skill installer, linter and token bench`

---

## Show HN

**Title:** Show HN: Keel Skills – 20 linted guardrail skills for coding agents

**URL:** `[REPO_URL]`

**Body:**

I kept watching coding agents make the same avoidable mistakes. Ask for a one-line fix and get a new abstraction, a config flag nobody sets, a swallowed exception, and a confident "Done! Tests should pass." The models are capable. Left untethered, their defaults pull toward overbuilding and premature certainty.

Keel Skills is a pack of 20 short operating rules for coding agents: lazy-senior-dev (YAGNI and delete-before-add), root-cause-first, minimal-diff, read-before-write, test-before-claim, no-unrequested-abstraction, context-budget, migration-safe, and so on. Each one follows the same shape: The Rule, a numbered Procedure, concrete Anti-patterns, a verifiable Checklist, and one Example with real before/after code or actual numbers.

I did not want a prompt dump that rots, so the repo ships a zero-dependency Python CLI:

- `keel install all --target claude|codex|opencode|cursor|gemini|path --dest DIR` writes skills into each tool's project layout. Cursor gets adapted `.mdc` rules; the others get `SKILL.md` files. It prints every file written and its estimated token cost.
- `keel lint` checks frontmatter, exact required sections, 3+ sequentially numbered steps, 4+ checklist boxes, 40–240 character descriptions, duplicate names, a token budget (warn >1,200, fail >1,600), and whether `skills.json` is stale.
- `keel export --target codex --output AGENTS.md` bundles all 20 skills into a single instruction file for agents without skill discovery.
- `keel stats` and `scripts/bench_prompts.py --budget 24k` measure cost. With `ceil(chars/4)`, skill metadata is 1,029 tokens, one median skill is 1,057, and the full always-on bundle is about 20.7k. The default recommendation is per-skill installs so an agent loads only what matches.

There are 318 stdlib unittest tests covering parser edge cases, lint failures, every install target, exports, and scaffolding; CI runs on Linux and Windows. Python 3.10+, no pip dependencies, MIT.

Honest limits: the token count is a heuristic, not a tokenizer; the pack has 20 skills, not 200; and the full bundle is intentionally shown as over budget at 8k. The linter checks structure and discipline, not whether your agent actually behaves better — an eval harness is next on the roadmap.

I would value feedback on two things: which failure modes are missing from the 20, and whether the required-section format is too rigid or just rigid enough.

---

## X thread

Each post is under 280 characters. Attach a screenshot of `keel list` or the bench table to post 1.

**1/**
Your coding agent is not dumb. It is untethered.

Today: Keel Skills — 20 tested guardrail skills for Claude Code, Codex, OpenCode, Cursor and Gemini CLI, plus a zero-dependency CLI that installs, lints and benchmarks them.

MIT. `[REPO_URL]`

**2/**
Ask for a one-line fix. Get a new abstraction, a config flag nobody sets, a swallowed exception and "Done! Tests should pass."

The model knows how to code. Nothing is tethering its defaults.

**3/**
20 skills. One failure mode each:

lazy-senior-dev
root-cause-first
minimal-diff
read-before-write
test-before-claim
context-budget
plan-then-build
security-review
migration-safe
ship-checklist
...and 10 more.

Every one has a rule, numbered steps, anti-patterns, a checklist and a real example.

**4/**
One command puts them where your agent looks:

Claude -> `.claude/skills/`
Codex -> `.agents/skills/`
OpenCode -> `.opencode/skills/`
Cursor -> `.cursor/rules/*.mdc`
Gemini -> `.gemini/skills/`

`python -m keel install all --target cursor --dest ../app`

Python 3.10+. Zero pip deps.

**5/**
Skills packs rot. So `keel lint` is strict:

- 5 exact sections, 3+ numbered steps, 4+ checklist boxes
- descriptions 40-240 chars
- duplicate names & stale `skills.json` fail
- token cap: warn >1,200, fail >1,600

318 stdlib tests. CI on Linux + Windows.

**6/**
What does it cost? Measured against a 24k prompt budget:

- skill metadata (all 20): 1,029 tokens (4.3%)
- one median skill: 1,057 tokens (4.4%)
- full always-on bundle: ~20.7k tokens (~86%)

`python scripts/bench_prompts.py --budget 8k` shows what overflows. Prefer per-skill installs; load only what matches.

**7/**
Want one file instead of 20?

`python -m keel export --target codex --output AGENTS.md`

Bundles all 20 with demoted headings and an apply preamble. Checked-in examples for Codex, Claude, Gemini, OpenCode and Cursor are diffed in CI.

**8/**
Skills repos are the breakout category of 2026 (mattpocock/skills, superpowers, ECC, ponytail).

The next step is behavior that is curated, linted, versioned and measured. That is the bet behind Keel.

**9/**
Try it:

`git clone [REPO_URL] && cd keel-skills`
`python -m keel install all --target claude --dest ../your-app`

If it saves you one "should pass now" moment, a star helps more developers find it.

Which failure mode should I add next?

---

## Reddit — r/ClaudeAI

**Title:** I built 20 linted guardrail skills that stop Claude Code from overbuilding, patching symptoms, and claiming "tests pass" without running them

**Body:**

I use Claude Code daily and kept hitting the same failure patterns: it adds a factory around one function, patches a flaky test with a sleep, says "Done! Tests should pass now" without running them, and writes a 400-line diff for a one-line fix. All of those are defaults, not knowledge gaps. So I wrote the rules down as skills and built tooling to keep the pack from turning into prompt sludge.

**What it is:** Keel Skills, 20 short skills at `skills/<name>/SKILL.md`, each with exactly five sections: The Rule, a numbered Procedure, Anti-patterns, a Checklist, and an Example. Examples include the lazy senior dev (YAGNI, delete before add), root-cause-first, minimal-diff, read-before-write, test-before-claim, security-review, migration-safe, and ship-checklist. MIT, no signup, nothing gated.

**Install for Claude Code:**

```bash
git clone [REPO_URL] keel-skills && cd keel-skills
python -m keel install all --target claude --dest ../your-project
```

That writes `.claude/skills/<name>/SKILL.md` for all 20 and prints every file plus its estimated token cost. You can install one skill instead of all with `python -m keel install test-before-claim --target claude --dest ../your-project`. Python 3.10+, standard library only, no pip dependencies.

**What makes it different from a prompt dump:**

- `keel lint` enforces the format: frontmatter, exact five sections, 3+ numbered steps numbered without gaps, 4+ unchecked checklist boxes, descriptions 40–240 chars, duplicate-name checks, token caps, and a `skills.json` index that fails lint when stale.
- `keel stats` shows per-skill tokens and per-target overhead. With the `chars / 4` estimate, the 20 skill descriptions cost about 1,029 tokens up front and a median loaded skill is about 1,057 tokens. The whole bundle would be about 20.7k, so I recommend installing skills rather than pasting everything into `CLAUDE.md`.
- `keel export --target claude` builds a single `CLAUDE.md` bundle if you want one file.
- 318 stdlib tests and CI on Linux and Windows.

**Honest caveats:** the token number is an approximation, not Anthropic's tokenizer. The linter proves structure, not that Claude obeys each skill; a before/after eval harness is roadmap item number one. I have not run a controlled benchmark of behavior yet, so I am not claiming a percentage improvement.

**Feedback I am looking for:** which Claude Code failure mode is missing from the 20? Is the required five-section format helpful or too rigid for skills you write? And would you rather have 20 focused skills or 5 bigger ones?

Repo: `[REPO_URL]` (MIT). Happy to answer anything about the lint rules or install layout.

---

## Reddit — r/LocalLLaMA

**Title:** Keel Skills: 20 portable agent guardrails with a zero-dependency linter, installer, and prompt-budget bench

**Body:**

Sharing a project that may be useful for people running coding agents with tight context budgets, including local and open-weight models: Keel Skills (`[REPO_URL]`). It is a pack of 20 agent skills plus a pure-stdlib Python CLI. Nothing in it depends on a hosted API or a specific model provider.

**The problem:** coding agents default toward over-engineering and unverified confidence: new abstractions for one caller, symptom patches, swallowed errors, "done" without running tests, giant always-on instruction files. A skills pack can help, but most packs have no size discipline and no way to measure what they cost in context.

**What is in the repo:**

- 20 `SKILL.md` files with YAML-ish frontmatter (`name`, `description`, `when_to_use`, `tags`, `version`) and five sections: The Rule, Procedure, Anti-patterns, Checklist, Example. The parser is a small documented subset with no PyYAML dependency.
- `python -m keel install ...` writes project-local Agent Skills files for `.claude/skills/`, `.agents/skills/` (Codex), `.opencode/skills/`, `.gemini/skills/`, Cursor `.cursor/rules/*.mdc` (frontmatter adapted), or any custom `--path`. It prints every file written and estimated tokens.
- `python -m keel export --target path --output AGENTS.md` (or `codex`, `claude`, `opencode`, `gemini`, `cursor`) produces a single bundle for agents that just read one project instruction file. It works as a generic `AGENTS.md` for local/harness agents too.
- `python scripts/bench_prompts.py --budget 8k` measures skill cost against a configurable budget, with `--fail-over` for CI. The estimator is `ceil(chars/4)`, not a real tokenizer; it is meant for quick, reproducible budgeting.

**Numbers at the default 24k budget (chars/4 estimate):**

- metadata for all 20 skills (name + description if the agent uses progressive disclosure): 1,029 tokens
- median single skill: 1,057 tokens; largest: 1,181
- all 20 bundled into one file: ~20.7k tokens, so `--budget 8k --fail-over` exits 1 on the bundle

That last point is why per-skill installs are the default recommendation: an agent that supports skill discovery loads only the relevant body. On a 4k–8k effective context budget, you may want to install only a handful of skills (for example `minimal-diff`, `test-before-claim`, `root-cause-first`) rather than all 20.

**Why the linter matters for local/custom agents:** the pack is checked for the boring things that break skill loaders: frontmatter shape, missing or duplicate sections, numbered procedure gaps, short descriptions, token caps, duplicate names, and a generated `skills.json` index that cannot go stale silently. 68 unittest tests, zero dependencies, Python 3.10+, CI on Linux and Windows.

**Questions for this crowd:** (1) Which model families' tokenizers should the bench calibrate against first — Llama, Qwen, Mistral, DeepSeek, Gemma? (2) Do your local harnesses read `.agents/skills/` or only `AGENTS.md`-style files? (3) Would a `keel export --target generic --minimal` that emits a compact ~3k-token version be more useful than the 20.7k full bundle?

Repo is MIT: `[REPO_URL]`. Built it; happy to take hard feedback on what would make it actually useful for local setups.
