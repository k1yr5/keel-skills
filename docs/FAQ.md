# Frequently Asked Questions

Twelve questions people actually ask before installing keel-skills.

Commands below use `keel`, which you get by running `pip install .` from a clone (Python 3.10 or newer, no runtime dependencies). From a clone without installing the package, run `python -m keel` from the repository root instead; it is the same CLI. The CLI also accepts `--root DIR` before the subcommand if the pack lives somewhere else, and reads `KEEL_ROOT` from the environment.

---

## 1. Which coding agents does keel-skills support?

keel-skills writes files in the formats these targets read:

| Target | Agent | What keel writes |
| --- | --- | --- |
| `claude` | Claude Code | `.claude/skills/<name>/SKILL.md` |
| `codex` | Codex | `.agents/skills/<name>/SKILL.md` |
| `opencode` | OpenCode | `.opencode/skills/<name>/SKILL.md` |
| `gemini` | Gemini CLI | `.gemini/skills/<name>/SKILL.md` |
| `cursor` | Cursor | `.cursor/rules/<name>.mdc` |
| `path` | Any agent or custom folder | `<path>/<name>/SKILL.md` |

For agents that read project instructions instead of loading skills, `keel export` bundles the pack into a single target-shaped file: `AGENTS.md` for Codex, OpenCode, and generic agents; `CLAUDE.md` for Claude Code; `GEMINI.md` for Gemini CLI; `.cursor/rules/keel-skills.mdc` for Cursor.

"What keel writes" is not the same as "your host guarantees automatic loading." Claude Code, Codex, OpenCode, Gemini CLI, and Cursor each control how skills or rules are discovered and loaded, and behavior varies by version and settings. If a skill does not load on its own, mention it explicitly in your prompt or use an export bundle. Keel does not install plugins, register marketplaces, or patch any agent.

---

## 2. Where does `keel install` put my skills?

Paths are relative to `--dest`, which defaults to the current directory. So `keel install lazy-senior-dev --target claude` writes `.claude/skills/lazy-senior-dev/SKILL.md` under the current directory.

```bash
# One skill into the current project
keel install lazy-senior-dev --target claude

# Several skills into a specific project
keel install lazy-senior-dev root-cause-first minimal-diff test-before-claim \
  --target codex --dest ~/src/my-app

# The full core pack
keel install all --target cursor --dry-run

# A custom directory
keel install lazy-senior-dev --target path --path ./agent-skills

# User-level install (into your home directory; use $HOME in PowerShell)
keel install root-cause-first --target claude --dest "$HOME"
```

Notes:

- `--dry-run` prints what would be written without touching disk. Use it first.
- `all` installs every core skill in `skills/`. It does not include `community-skills/`.
- `--path` is only valid with `--target path`; the result is `<path>/<name>/SKILL.md`.
- Re-installing the same skill to the same target overwrites the destination file. keel keeps no backup and no install manifest. See [question 7](#7-how-do-i-update-skills-when-the-pack-changes).
- `keel show <name>` prints a skill's canonical `SKILL.md` if you want to read it before installing.

---

## 3. How much context do the skills cost?

It depends on how you deliver them.

**Installed skills (preferred where supported).** Native skill targets use a `SKILL.md` file per skill, which lets a host scan lightweight metadata and load a skill body only when it applies (progressive disclosure). At the time of writing, with 20 core skills:

- The pack totals about **20.8k estimated tokens** across all canonical files, of which about **18.4k** is body text.
- Individual skills range from about **840 to 1,180 estimated tokens** each.
- Frontmatter overhead averages about **121 estimated tokens per skill** for Claude Code, Codex, OpenCode, and Gemini CLI, and about **59 per skill** for Cursor rules, where keel renders a smaller frontmatter block.
- A host using progressive disclosure reads lightweight metadata (at minimum name and description) first, and loads the body only when the skill matches. A maximal 240-character description plus 320-character `when_to_use` costs roughly 160–200 estimated tokens before the body. `scripts/bench_prompts.py` reports 1,029 estimated tokens for name-plus-description metadata across the 20 skills, 1,057 for a median full skill, and 20,832 for all canonical files.

**Exported bundles.** `keel export` flattens every core skill into one rules file. The checked-in `examples/AGENTS.md` is about 83 KB, or roughly **20.7k estimated tokens**, and a host that treats that file as always-on carries all of it on every request. That is fine for a capable context window, but it is not free. For a smaller bundle, copy only the skills you want into a separate pack directory and export that pack with `--root`.

Run `keel stats` (or `keel stats --json`) for the live numbers. The estimate is `ceil(characters / 4)`: a budgeting heuristic, not a real tokenizer. Actual model token counts differ, and code blocks tend to cost slightly more than prose. For reference, `keel lint` warns above 1,200 estimated tokens per skill and fails above 1,600.

**Rule of thumb:** installing four core skills for a project and letting the agent load one or two at a time is much cheaper than exporting everything into an always-on rules file.

---

## 4. Can two skills conflict?

They can create tension, yes, and a few pairs need a clear precedence rule. The shipped pack is designed to fit together, but you should know these edges:

- **`lazy-senior-dev` vs `test-before-claim`, `security-review`, `error-handling-real`, and `migration-safe`.** "Lazy" applies to scope, abstractions, configuration, and dependencies, never to safety or verification. `lazy-senior-dev` explicitly says to run the relevant tests; `test-before-claim` governs any completion claim. When they meet, correctness and proof win, and scope stays small.
- **`minimal-diff` vs `test-before-claim` or `ship-checklist`.** Adding a regression test or updating docs because your change requires it is "fallout," which `minimal-diff` allows. Drive-by cleanups are not. If a review asks for a cleanup mid-task, split it into its own change.
- **`no-unrequested-abstraction` vs `refactor-without-breaking`.** The refactoring rule applies when the user actually asked for a refactor. Otherwise, concrete code first; abstractions wait for a second real caller.
- **`read-before-write` and `plan-then-build` vs `minimal-diff`.** Reading and planning can be broad; editing stays narrow. A plan is not permission to touch extra files.
- **`root-cause-first` vs `debugger-loop`.** They overlap by design. Both require reproduction before editing; `debugger-loop` adds experiment discipline for intermittent or multi-layer failures. Loading both for a hard bug is reasonable.

**Precedence when rules collide:**

1. An explicit user instruction wins.
2. Safety, security, data integrity, and honest verification outrank brevity or speed.
3. The more specific skill for the moment outranks a general one.
4. State which rule you set aside and why.

The exported bundle preamble says the same thing: follow an explicit user instruction and say which rule was set aside. If two skills create recurring friction in your workflow, do not install both for that project.

---

## 5. How do I pick a subset for my project?

Start with the four core guardrails, then add only skills that address a pain you have actually seen:

```bash
keel install lazy-senior-dev root-cause-first minimal-diff test-before-claim --target claude
```

A practical selection guide:

| If your agent... | Add |
| --- | --- |
| Edits unfamiliar code from filenames or memory | `read-before-write` |
| Jumps into multi-file features without a plan | `plan-then-build` |
| Ships over-engineered helpers, flags, and layers | `no-unrequested-abstraction`, `lazy-senior-dev` |
| Patches symptoms or guesses at flaky bugs | `root-cause-first`, `debugger-loop` |
| Claims success without running checks | `test-before-claim`, `ship-checklist` |
| Touches auth, input parsing, HTML, shell, or secrets | `security-review` |
| Writes schema changes or backfills | `migration-safe` |
| Adds packages casually | `dependency-skeptic` |
| Optimizes without measuring | `perf-profile-first` |
| Refactors and breaks behavior | `refactor-without-breaking` |
| Makes noisy commits or huge PRs | `commit-hygiene`, `minimal-diff`, `code-review-checklist` |
| Changes public APIs, flags, or wire formats | `api-contract-guard` |

Explore without installing:

```bash
keel list                    # every skill, version, token cost, and tags
keel list --tag debugging    # filter by tag
keel show debugger-loop      # read the full skill
keel install debugger-loop --target codex --dry-run
```

Keep the set small. Two to five skills per project is usually enough; every extra rule competes for attention and context. Cursor rules and exported bundles are the most likely to be always-on, so be especially selective there.

---

## 6. Do I need AGENTS.md, CLAUDE.md, GEMINI.md, or installed skills?

You need **one delivery mode per agent**, not all of them.

- **Installed skills** are separate `SKILL.md` (or Cursor `.mdc`) files. Prefer these when your agent loads skills: each skill can trigger independently, and you avoid putting the whole pack in every prompt. Use `keel install`.
- **Exported bundles** are single always-on rules files for agents that read project instructions. Use `keel export` with a target matching the file convention:

| Agent | File convention | Command |
| --- | --- | --- |
| Claude Code | `CLAUDE.md` | `keel export --target claude -o CLAUDE.md` |
| Codex | `AGENTS.md` | `keel export --target codex -o AGENTS.md` |
| OpenCode | `AGENTS.md` | `keel export --target opencode -o AGENTS.md` |
| Gemini CLI | `GEMINI.md` | `keel export --target gemini -o GEMINI.md` |
| Cursor | `.cursor/rules/keel-skills.mdc` | `keel export --target cursor -o .cursor/rules/keel-skills.mdc` |
| Generic | `AGENTS.md` | `keel export --target path -o AGENTS.md` |

`AGENTS.md` and `CLAUDE.md` are instruction-file conventions, not the skill format. Keel skills are always `SKILL.md`; the bundle is a flattened export with a preamble and target-specific wrapper.

Two cautions:

1. **`keel export -o FILE` overwrites an existing file.** It does not merge with your project-specific `AGENTS.md` or `CLAUDE.md`. Export to stdout or a scratch file, then merge by hand, or write only when the file does not exist yet.
2. **Do not install the same skills and also load an export bundle containing them.** That duplicates every rule in context. Pick installed skills for skill-capable agents, or one bundle for agents that only read a rules file. Cursor's export is marked `alwaysApply: false`; set it to `true` only if you truly want the whole bundle on every request.

---

## 7. How do I update skills when the pack changes?

keel installs copies; there is no lockfile or install state. Updating is a deliberate reinstall:

1. Get the newer pack — pull the repository or install the newer package — and confirm it is healthy with `keel lint` (or `keel index --check`).
2. Preview the overwrite with `keel install <skills> --target <target> --dry-run`.
3. Re-run `keel install <skills> --target <target>` (or `all`) to overwrite the destination files.
4. If you use a bundle, re-run `keel export` to a scratch file, review the diff, and merge it into your `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` / `.mdc`.
5. Commit the updated project-scoped files so teammates and CI see the same version.

Things to know:

- Re-installing overwrites the target file for each skill. Local edits to an installed copy are lost. Put your own rules in your own skill names, not in edited copies of pack skills.
- For user-level installs, use `--dest "$HOME"` (or `$HOME` in PowerShell) again.
- Pin a pack tag or commit in your project README or lockfile-of-record so "latest" does not silently change behavior for the team.
- Skill versions are semantic (`1.0.0`); a rule or procedure change should bump the skill's `version`.
- If you copied a skill into your own pack, merge upstream changes by hand rather than overwriting your version.

---

## 8. How do I write and install my own skill?

Scaffold it inside a pack, edit it, lint it, install it:

```bash
keel new review-api-errors
# edit skills/review-api-errors/SKILL.md
keel lint --fix-index
keel stats
keel install review-api-errors --target claude --dry-run
keel install review-api-errors --target claude
```

`keel new`:

- creates `skills/<name>/SKILL.md` with lint-clean starter content;
- updates `skills.json`;
- refuses to overwrite an existing skill or use a reserved command name (`all`, `new`, `list`, `show`, `install`, `lint`, `stats`, `export`, `index`);
- requires a lowercase slug of 2–64 letters, digits, and single hyphens.

Your skill must satisfy the same schema as the pack: five frontmatter fields, five required H2 sections, minimum counts, and the token budget. [WRITING_SKILLS.md](WRITING_SKILLS.md) has the full reference and three worked examples.

To keep a private pack separate from this repository, create a directory with a `skills/` folder and point keel at it:

```bash
keel --root ../my-team-skills new review-api-errors
keel --root ../my-team-skills lint --fix-index
keel --root ../my-team-skills install review-api-errors --target codex
```

Or set `KEEL_ROOT` to the pack path. The 10 optional skills in `community-skills/` follow the same format but are deliberately excluded from `skills.json`, installs, and exports. To adopt one, read it, copy its directory into `skills/` (or into your own pack), run `keel lint --fix-index`, and review it; it becomes installable from that pack. If you install the pack as a wheel, also add the new skill's entry to `[tool.setuptools.data-files]` in `pyproject.toml`. Do not edit files that `keel install` wrote into `.claude/` or `.agents/`; edit the skill in the pack and reinstall.

---

## 9. What does `keel lint` actually check?

`keel lint` validates the pack and exits non-zero if there are any errors. It checks:

- **Layout:** `skills/` exists, is non-empty, and contains only skill directories with a `SKILL.md`; names are unique and match directories.
- **Frontmatter:** the five required fields are present and no others; `name` is a 2–64 character slug; `description` is one line of 40–240 characters; `when_to_use` is one line of 20–320 characters; `tags` has 1–6 unique lowercase slugs; `version` is a semantic-version string (quote it to keep YAML from coercing it).
- **Sections:** `## The Rule`, `## Procedure`, `## Anti-patterns`, `## Checklist`, and `## Example` all exist. Missing or duplicate sections are errors; out-of-order required sections and extra H2 sections are warnings.
- **Content minimums:** `The Rule` is at least 40 characters; `Procedure` has at least 3 sequentially numbered steps; `Anti-patterns` has at least 3 `- ` bullets; `Checklist` has at least 4 `- [ ]` items; `Example` is at least 80 characters. Lines inside fenced code blocks are ignored for these counts.
- **Token budget:** over 1,600 estimated tokens is an error; 1,201–1,600 is a warning. The estimate is `ceil(raw characters / 4)`.
- **Index freshness:** `skills.json` must match the current `skills/` content exactly.

Useful flags:

```bash
keel lint                 # check skills and index freshness
keel lint --fix-index     # regenerate skills.json first, then lint
keel lint --no-index      # skip the skills.json check
keel lint --json          # machine-readable report
keel index --check        # only verify skills.json is current
```

Warnings do not fail the command, but you should clear them before publishing. The complete code list lives in [WRITING_SKILLS.md](WRITING_SKILLS.md#6-what-keel-lint-checks).

---

## 10. How should a team share skills?

Treat skills like any other reviewed configuration:

1. **Pick a project-scoped delivery mode.** Usually that is installing the chosen subset into the repo (`.claude/skills/`, `.agents/skills/`, `.opencode/skills/`, `.gemini/skills/`, or `.cursor/rules/`) or committing one export bundle. Project-scoped files travel through Git with no extra setup.
2. **Commit the generated files.** Teammates get the exact same skills on pull. Avoid relying on user-level installs (`--dest "$HOME"`) for anything the team requires.
3. **Pin the source.** Record the pack version or commit in the PR or repo docs. When the pack updates, reinstall, review the diff, and commit it like code.
4. **Review changes like code.** A skill changes agent behavior for everyone. Require review for rule changes and version bumps, especially for `security-review`, `migration-safe`, and `test-before-claim`.
5. **Check the pack in CI** if you fork or add custom skills:
   ```bash
   python -m keel lint
   python -m keel index --check
   ```
6. **Share the token cost.** Run `keel stats` when adding skills and keep the installed set lean, especially for Cursor rules or exported always-on bundles.
7. **License notices.** MIT allows internal forks and modifications; keep the copyright and permission notice when you redistribute.

A small shared `.claude/skills/` or `.agents/skills/` directory of 3–6 agreed guardrails is usually more effective than giving every engineer the whole pack and hoping they curate it themselves.

---

## 11. Does it work offline? Does it send anything over the network?

Yes, it works offline. Keel requires Python 3.10 or newer and uses only the Python standard library. The CLI makes no network calls. There is no telemetry, no update check, no analytics, no background process, and no lifecycle hook.

- **Once you have the repository or package**, every command — `list`, `show`, `install`, `lint`, `stats`, `new`, `export`, `index` — runs locally with no network access.
- **Getting the pack in the first place** requires network access or a copied directory, like any repository or Python package.
- **Skills are plain Markdown.** They contain no executable scripts, and keel installs no scripts. Your agent may still send prompts to its model provider; keel does not change your agent's own network behavior.
- **Verify it yourself:** `keel/` imports only standard-library modules (`argparse`, `json`, `os`, `re`, `sys`, `pathlib`, `dataclasses`, `difflib`, `typing`), and there is no HTTP or socket code.

---

## 12. What license applies?

keel-skills is released under the **MIT License**. That covers the CLI in `keel/`, the skills in `skills/`, the optional examples in `community-skills/`, the docs, and the assets unless a file says otherwise. See the repository's [`LICENSE`](../LICENSE) file for the exact wording.

In practice, MIT means you can use, modify, and redistribute the pack — including internally at work and in commercial products — provided you keep the copyright and permission notice with copies or substantial portions of the software. The software is provided "as is," without warranty.

Skills are text and do not execute anything themselves, but your agent does execute its own actions. Review skills from any source before installing them, and keep [`security-review`](../skills/security-review/SKILL.md) in your own toolkit for changes that touch auth, input, or secrets.
