# Pitch Kit

**keel-skills** — *Skills that stop your agent from writing slop.*

A curated pack of 20+ guardrail skills for coding agents, plus a zero-dependency Python CLI to list, lint, measure, install, and export them. Plain Markdown. MIT licensed.

---

## 10 taglines

| # | Tagline | Best for |
| --- | --- | --- |
| 1 | **Skills that stop your agent from writing slop.** | Primary brand line: README, banner, social preview, end cards |
| 2 | **Your agent types fast. keel makes it think first.** | Social posts, video hook |
| 3 | **Stop reviewing 400-line diffs for four-line fixes.** | Pain-point posts aimed at reviewers and tech leads |
| 4 | **Install the judgment your agent skipped.** | Launch headline, Product Hunt-style taglines |
| 5 | **Root cause, not rugs. Tests, not vibes.** | Debugging and verification audience |
| 6 | **Less code. Fewer guesses. Receipts before claims.** | Minimal-diff and test-before-claim callouts |
| 7 | **The agent skills pack with a linter, not just a vibe.** | Differentiation posts; emphasizes `keel lint` and token stats |
| 8 | **Make the lazy fix the correct fix.** | `lazy-senior-dev` spotlight, short video captions |
| 9 | **Plain Markdown. Python stdlib. No hooks, no daemons.** | Technical audiences who distrust install-heavy tools |
| 10 | **20+ guardrails for Claude Code, Codex, Cursor, OpenCode, and Gemini CLI.** | Directory listings, comparison pages, banners |

### Headline pairings

- **Hero:** Skills that stop your agent from writing slop. *(Follow with the one-line description.)*
- **Launch post:** Stop reviewing 400-line diffs for four-line fixes. keel-skills installs 20+ guardrails into your coding agent in one command.
- **Developer-focused:** Plain Markdown. Python stdlib. No hooks, no daemons. Just rules your agent loads, and a linter that keeps them honest.

---

## 3 blurbs (280 characters or fewer)

### 1. Short description / GitHub About

> Your agent writes 400 lines for a four-line fix, patches symptoms, and calls it tested. keel-skills ships 20+ guardrail skills, plus a zero-dependency Python CLI to lint, install, and measure them, for Claude Code, Codex, OpenCode, Cursor, and Gemini CLI.

**255 characters.** Use for the GitHub repository description, directory listings, and anywhere a one-paragraph "what is this?" is needed.

### 2. Launch / social blurb

> Agent skills, minus the slop. keel-skills is 20+ tight guardrails for root-cause debugging, minimal diffs, YAGNI, and proof before claims. One command installs for Claude Code, Codex, Cursor, OpenCode, or Gemini CLI. Python stdlib CLI, plain Markdown, MIT.

**256 characters.** Use for X/Twitter, LinkedIn, Bluesky, Mastodon, Hacker News self-posts, and newsletter sponsorships.

### 3. Value-first blurb

> More skills is not the point. Better behavior is. keel-skills gives coding agents 20+ concise, linted rules for finding root causes, keeping diffs small, testing before claiming, and stopping over-engineering. Works with Claude Code, Codex, Cursor, OpenCode, and Gemini CLI.

**274 characters.** Use for launch posts where the problem matters more than the install command, or for team leads evaluating whether another skills pack is worth their attention.

---

## Claims you can repeat

- **20+ guardrail skills.** Currently 20 core skills in `skills/` plus 10 optional community skills in `community-skills/`.
- **Six install targets.** Claude Code, Codex, OpenCode, Cursor, and Gemini CLI, plus a custom path; bundle exports produce `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or `.cursor/rules/keel-skills.mdc`.
- **Zero runtime dependencies.** The CLI uses the Python standard library only.
- **Plain Markdown skills.** No hooks, no daemons, no bundled scripts in the skills, no MCP server required.
- **Enforced structure.** `keel lint` checks frontmatter, the five required sections, counts, and token budgets, and verifies `skills.json` is in sync.
- **Measured token cost.** `keel stats` reports per-skill and per-target estimated tokens using `ceil(chars / 4)`.
- **MIT licensed.** See the repository `LICENSE`.

## Claims to avoid

- **No benchmark numbers unless you ran them.** The showcase examples are illustrative, not measured results. Say "designed to" or "built to," not "proven to cut tokens by 40%."
- **Not a plugin, framework, or hook system.** keel-skills is a curated pack of Markdown skills plus a Python stdlib CLI. It does not patch your agent or run background processes.
- **Not universal automatic behavior.** Installed skills depend on your agent's skill discovery and loading. If your agent does not load `SKILL.md` files, export a bundle with `keel export`.
- **Not "all agents."** Name the six targets and say "any agent that reads `AGENTS.md` can use the export bundle." Do not claim native support for a tool that is not on the list.
