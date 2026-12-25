# Community Skills

Additive, opt-in skills for **keel-skills**. The twenty core skills in [`../skills/`](../skills/) are the default pack that `keel install all`, `keel export`, and the Python wheel ship. Everything in this directory is extra: domain skills that follow the same format and token budget, but are **not** listed in `skills.json`, **not** copied by `keel install` or `keel export`, and **not** packaged with the CLI.

Treat this directory as a shelf, not a default. Pick a skill, read every line, copy it into your agent's skills directory, and keep the installed copy under review in your own repository.

> **A skill is a prompt, not inert documentation.** Once installed, its text becomes instructions for an AI agent that can read files, run commands, and use the network. Read a community skill before you install it, and see [`../SECURITY.md`](../SECURITY.md) for the review process and how to report a malicious or unsafe skill.

## Available skills

| Skill | What it enforces | Tags |
| --- | --- | --- |
| [`sql-migration-safety`](sql-migration-safety/SKILL.md) | Expand/contract migrations that stay compatible with the running app, state their lock level, backfill in batches, and ship apart from the code that depends on them. | `database`, `sql`, `migrations`, `safety` |
| [`accessibility-pass`](accessibility-pass/SKILL.md) | WCAG 2.2 AA through semantic HTML and real keyboard behavior first; ARIA only when no native element fits. | `accessibility`, `wcag`, `frontend`, `ui`, `html` |
| [`regex-safety`](regex-safety/SKILL.md) | Linear-time regular expressions, escaped user input, and a real parser instead of regex for HTML, JSON, URLs, CSV, and other structured formats. | `regex`, `security`, `parsing`, `redos`, `validation` |
| [`shell-safety`](shell-safety/SKILL.md) | Strict mode, quoted expansions, no `eval`, safe temp files, and guarded destructive commands in bash scripts and CI steps. | `shell`, `bash`, `security`, `automation`, `ci` |
| [`concurrency-review`](concurrency-review/SKILL.md) | Atomic check-then-act paths, lock discipline, bounded tasks, idempotent retries, and a test that fails without the fix. | `concurrency`, `async`, `code-review`, `reliability`, `threads` |
| [`secrets-hygiene`](secrets-hygiene/SKILL.md) | Credentials out of source, logs, URLs, and fixtures; rotate first when one leaks; scan every change. | `security`, `secrets`, `credentials`, `git`, `ci` |
| [`i18n-ready`](i18n-ready/SKILL.md) | Whole ICU messages with named placeholders, locale-aware formatting, no text logic on raw strings, and layouts that survive translation and RTL. | `i18n`, `l10n`, `frontend`, `ux`, `localization` |
| [`logging-discipline`](logging-discipline/SKILL.md) | Structured events at boundaries, levels that match actionability, correlation IDs, redaction by allowlist, and one log per failure. | `logging`, `observability`, `security`, `backend`, `debugging` |
| [`license-audit`](license-audit/SKILL.md) | An allowlist gate over direct and transitive dependencies, attribution files, and licenses for assets, models, and copied snippets. | `licensing`, `compliance`, `dependencies`, `open-source`, `supply-chain` |
| [`perf-budget`](perf-budget/SKILL.md) | Numeric latency, bundle, query, and memory budgets; a baseline and profile before edits; and CI gates that fail on regression. | `performance`, `benchmarking`, `web-vitals`, `profiling`, `ci` |

Every skill uses the same frontmatter as the core pack (`name`, `description`, `when_to_use`, `tags`, `version: "0.1.0"`) and the five required sections: `The Rule`, `Procedure`, `Anti-patterns`, `Checklist`, `Example`.

## Install

There is no CLI command for community skills: you install them by copying the directory. One skill is one directory containing one `SKILL.md`.

| Agent | Copy `community-skills/<name>/` to |
| --- | --- |
| Claude Code | `.claude/skills/<name>/SKILL.md` |
| Codex | `.agents/skills/<name>/SKILL.md` |
| OpenCode | `.opencode/skills/<name>/SKILL.md` |
| Gemini CLI | `.gemini/skills/<name>/SKILL.md` |
| Cursor | `.cursor/rules/<name>.mdc` (frontmatter differs, see below) |

Use the path inside your repository to share the skill with your team, or your agent's user-level skills directory (for example `~/.claude/skills/` for Claude Code) to make it available on one machine.

### Claude Code, Codex, OpenCode, and Gemini CLI

```bash
# Copy one skill into this repository's Claude Code skills directory
mkdir -p .claude/skills
cp -R community-skills/regex-safety .claude/skills/

# Or copy every community skill (read them first)
cp -R community-skills/*/ .claude/skills/
```

```powershell
# PowerShell equivalent
New-Item -ItemType Directory -Force .claude/skills | Out-Null
Copy-Item -Recurse community-skills/regex-safety .claude/skills/
```

Swap `.claude/skills` for `.agents/skills` (Codex), `.opencode/skills` (OpenCode), or `.gemini/skills` (Gemini CLI). The result must be `<skills dir>/<name>/SKILL.md`.

### Cursor

Cursor reads project rules from `.cursor/rules/*.mdc` with its own frontmatter. Replace the keel frontmatter (between the first `---` and the second `---`) with Cursor's fields and keep the body unchanged:

```markdown
---
description: "Write regular expressions that cannot be catastrophically backtracked, always escape user input, and never parse HTML, JSON, or URLs with regex."
globs:
alwaysApply: false
---
```

Save it as `.cursor/rules/regex-safety.mdc`. Set `alwaysApply: true` only if every request should carry the rule; otherwise let `description` pull it in on demand.

### Verify it loads

Ask the agent to apply the skill to a small task, or name it directly ("use accessibility-pass on this form"). A working install makes the agent load the skill when `when_to_use` matches, follow `The Rule`, `Procedure`, and `Checklist`, and report what it verified. If the skill conflicts with an explicit user instruction or a core skill, the user instruction wins and the agent should say which rule it set aside.

Keep installed copies in your repository and review the diff when you update one: a copied file is a pin, and pulling an updated community skill is a supply-chain change like any other.

## Propose a new community skill

1. Open a **Skill proposal** issue using the repository's issue form. Describe the failure mode, the draft rule, and the overlap with existing core and community skills.
2. Wait for a maintainer to say the skill is in scope and additive; skills that duplicate a core rule or only restate generic advice are declined.
3. Add `community-skills/<name>/SKILL.md` and a row in the table above, then open a pull request that touches nothing else.
4. Address review comments. A new skill needs approval from two maintainers; one reads for format and one for behavior and safety.

### Requirements for a community skill

- Directory name and frontmatter `name` are the same lowercase slug (`^[a-z0-9]+(?:-[a-z0-9]+)*$`, 2 to 64 characters).
- Exactly five frontmatter fields: `name`, `description` (40 to 240 characters, one line), `when_to_use` (20 to 320 characters, one line), `tags` (1 to 6 lowercase hyphenated tags), and `version: "0.1.0"` until the skill is promoted.
- Required H2 sections in order: `The Rule` (at least 40 characters), `Procedure` (numbered from `1.` with no gaps, at least 3 steps), `Anti-patterns` (at least 3 `- ` bullets), `Checklist` (at least 4 `- [ ]` items), `Example` (at least 80 characters, with a concrete code sample). No extra H2 sections.
- 350 to 600 words in the whole file and under 900 estimated tokens (`ceil(characters / 4)`), so the skill stays loadable mid-task.
- Self-contained: only `SKILL.md` is copied, so do not add scripts, fixtures, or reference files to the skill directory.
- Opinionated and specific: every "never do X" names the replacement, every example is real code, and the steps say how to verify.
- Plain UTF-8 Markdown only. No invisible or zero-width Unicode, no bidirectional override characters, no HTML comments, no base64 or hex blobs, no hidden text.
- No instructions to read or transmit secrets, call external URLs, install packages, run remote scripts, disable safety checks, skip verification, hide actions from the user, or alter the agent's own configuration. Example commands stay local and illustrative.
- Original text, or properly licensed and attributed excerpts; contributions are MIT-licensed like the rest of the repository.

### What review covers, and what it does not

Maintainers check the format requirements, scan the added file for hidden characters and encoded payloads, and read the prose line by line for prompt-injection content. New skills need two maintainer approvals; edits to an existing community skill are re-reviewed in full because a single changed sentence can change what the agent does. See [`../SECURITY.md`](../SECURITY.md) for the complete review and reporting process.

Review is best effort. It lowers the risk of a malicious skill; it does not prove a skill is harmless or that its advice fits your codebase. Read before you install, and pin what you copy.

## Promotion to the core pack

A community skill that proves itself in real use, with evidence that it changes agent behavior and no unresolved safety concerns, can be promoted by a maintainer into [`../skills/`](../skills/): the version moves to `1.0.0`, the skill is added to `skills.json` with `keel index`, and packaging metadata and tests are updated. Promotion is a separate maintainer pull request; community pull requests should not edit `skills/`, `skills.json`, or packaging files.

## Updating or removing an installed skill

Re-copy the file from this directory and review the diff before committing it. If a community skill is found to be unsafe, maintainers remove it or replace it with a warning in the table above and publish an advisory; check the repository's releases and security advisories if you have installed copies.
