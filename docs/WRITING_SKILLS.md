# Writing a Keel Skill

A keel skill is a short operating procedure for a coding agent. It is one Markdown file with strict frontmatter, five required sections, and a token budget small enough that an agent can load it mid-task without derailing the conversation.

The format is enforced by `keel lint`, so "does it work?" has two answers: the skill passes the linter, and it changes behavior on a real prompt. This guide covers both.

**Fast path:**

```bash
keel new review-api-errors
# edit skills/review-api-errors/SKILL.md
keel lint --fix-index
keel show review-api-errors
keel stats
```

`keel new` scaffolds a lint-clean draft, updates `skills.json`, and refuses to overwrite an existing skill or use a reserved command name (`all`, `new`, `list`, `show`, `install`, `lint`, `stats`, `export`, `index`).

`keel` is the console script created by `pip install .` (Python 3.10+). If you have not installed the package, use `python -m keel` from the repository root instead; every command in this guide accepts either form.

---

## 1. File layout

```text
skills/
  <name>/
    SKILL.md
```

- One skill is one directory named `<name>`, containing one `SKILL.md`. Do not put files directly in `skills/`.
- The `<name>` directory and the frontmatter `name` must match. Use lowercase letters, digits, and single hyphens (`^[a-z0-9]+(?:-[a-z0-9]+)*$`), 2–64 characters. Prefer a descriptive slug such as `root-cause-first` over `helper2`.
- Save as UTF-8. Line 1 must be `---`; frontmatter ends at the next `---` (or `...`) line.
- Keep the skill self-contained. `keel install` and `keel export` copy only `SKILL.md`; extra scripts, references, or assets in the skill directory are not installed. If a technique needs a reference table, compress it into the file or link to a stable public URL.

---

## 2. Frontmatter reference

Every keel skill has exactly these five fields. Any additional field is a lint error (`unknown-field`); any missing field is a lint error (`missing-field`).

| Field | Type | Rules | What to write |
| --- | --- | --- | --- |
| `name` | string | Required; matches directory; lowercase slug, 2–64 chars | The skill's identifier. |
| `description` | single-line string | Required; 40–240 characters after trimming; no newline | What behavior changes and why it matters. This is the skill's value proposition. |
| `when_to_use` | single-line string | Required; 20–320 characters after trimming; no newline | Concrete triggers: task types, files, risk signals, or phrases. This is how the agent knows to load it. |
| `tags` | list of strings | Required; 1–6 items; each `^[a-z0-9]+(?:-[a-z0-9]+)*$`; no duplicates | Retrieval labels for `keel list --tag <tag>`. |
| `version` | string | Required; semantic version string such as `"1.0.0"` (quote it so YAML cannot coerce it); optional prerelease/build suffix | Bump when the rule or procedure changes. Start at `"1.0.0"` for a shipped skill, `"0.1.0"` for a draft. |

### Example frontmatter

```yaml
---
name: lock-safe-migrations
description: "Prevent schema migrations from locking live tables by requiring an expand/contract plan, a lock check, and a rollback path before production DDL ships."
when_to_use: "When adding or changing a migration, index, constraint, column default, or backfill on a table that production traffic reads or writes."
tags: [database, migrations, production-safety]
version: "1.0.0"
---
```

### Frontmatter rules that bite

- **Only five fields.** Keel's portable subset does not allow `author`, `license`, `allowed-tools`, `metadata`, or other Agent Skills extensions. Cursor frontmatter is generated at install/export time; do not write it yourself.
- **YAML subset only.** Supported: `key: scalar` (plain, single-quoted, or double-quoted), inline lists (`[a, b]`), block lists, literal/folded block scalars, booleans, null, and integers. Rejected: nested mappings, flow mappings (`{a: b}`), anchors, aliases, and duplicate keys.
- **Quote `version`.** Lint requires a string. Quoting also prevents surprises if a version is shortened to `1.0` later.
- **Keep `description` and `when_to_use` on one line each.** Lint rejects embedded newlines, and block scalars (`>` or `|`) make it easy to trip that rule. Plain quoted strings are the simplest choice.
- **Description earns attention; `when_to_use` earns the load.** Do not repeat the same sentence in both.

| Weak | Better |
| --- | --- |
| `description: "A helpful skill for testing."` | `description: "Make the agent reproduce a failing bug in a test before fixing it, then verify the test fails without the fix."` |
| `when_to_use: "Use when appropriate."` | `when_to_use: "When a task fixes a reported bug, a flaky test, or a regression, or when an agent is about to claim a fix works."` |
| `tags: [Misc, Testing Stuff]` | `tags: [testing, regression, bug-fix]` |

---

## 3. Body structure

After the frontmatter, write an H1 title, a short framing paragraph, and the five required H2 sections **with these exact titles and in this order**:

```markdown
# Human-Readable Title

One or two sentences on why this rule exists. Optional, but useful for humans
browsing the pack.

## The Rule

## Procedure

## Anti-patterns

## Checklist

## Example
```

Lint extracts H2 headings outside fenced code blocks. Required sections out of order produce a warning (`section-order`); extra H2 sections produce a warning (`extra-section`); duplicate H2 titles are an error (`duplicate-section`). H3 subheadings are not counted and are allowed inside a section.

| Section | Lint requirement | What belongs there |
| --- | --- | --- |
| `## The Rule` | At least 40 characters | One non-negotiable, observable rule in two or three sentences. If you cannot tell whether an agent violated it from the diff or output, rewrite it. |
| `## Procedure` | At least 3 numbered steps, starting at `1.` with no gaps (`1. `, `2. `, `3. ` at line start) | Ordered actions. Four to seven steps is the sweet spot. Start each with a verb, name what to inspect or produce, and end with verification and reporting. Sub-bullets are fine but do not count as steps. |
| `## Anti-patterns` | At least 3 `- ` bullets at line start | Specific, observable behaviors to avoid. "Wrapping the error in a blank `except`" beats "being careless." |
| `## Checklist` | At least 4 unchecked `- [ ] ` items at line start | Self-check items the agent can verify from its diff or command output. Using `- [x]` or `* [ ]` does not count. Five to seven items is typical. |
| `## Example` | At least 80 characters | One concrete scenario showing the rule applied: task, sloppy version, disciplined version, verification. Code blocks are welcome and ignored by heading/section parsing. |

### Counting rules to know

`keel lint` ignores everything inside fenced code blocks (backtick or tilde fences) when it counts headings, numbered steps, bullets, and checkboxes. That is a feature for code samples, and a trap if you put a real checklist inside a fence. Keep required sections, procedure steps, anti-patterns, and checklist items outside fences.

A section heading must be an H2 (`## Procedure`), not bold text, not H3, and not a heading inside a fence. Section titles are case-sensitive.

### A minimal skeleton

```markdown
---
name: example-skill
description: "Say what behavior this changes in plain language so a reader knows the payoff before loading it."
when_to_use: "Name the concrete task types, files, or risk signals that should make an agent load this skill."
tags: [example, workflow]
version: "0.1.0"
---

# Example Skill

Why this rule exists, in one or two sentences.

## The Rule

State one non-negotiable rule that an observer could verify from the diff or output.

## Procedure

1. State the task and the observable outcome.
2. Inspect the relevant code and constraints before changing anything.
3. Apply the smallest concrete action that follows the rule.
4. Verify the result with a command and record what happened.

## Anti-patterns

- Describe a specific failure an agent actually commits.
- Describe another observable failure mode.
- Describe a third shortcut that hides the problem.

## Checklist

- [ ] The rule is stated in one testable sentence.
- [ ] Every procedure step names a concrete action.
- [ ] Anti-patterns describe behavior that can be observed.
- [ ] Verification was run after the final edit.

## Example

Task: show a short, realistic request.
Without this skill: describe what goes wrong and what it costs.
With this skill: show the concrete diff or output that follows the procedure.
Verified by: name the command, artifact, or observation.
```

---

## 4. Length and token budget

Keel uses a deterministic, dependency-free estimate: `tokens = ceil(characters / 4)` over the raw file, including frontmatter and whitespace. It is a budgeting heuristic, not a tokenizer; real token counts vary by model, and code blocks tend to cost slightly more than prose.

| Estimated tokens | Raw characters (approx.) | Lint result |
| --- | --- | --- |
| Up to 1,200 | Up to 4,800 | Target range. No token warning. |
| 1,201–1,600 | 4,801–6,400 | Warning (`token-budget`). Trim before shipping. |
| Over 1,600 | Over 6,400 | Error (`token-budget`). Skill fails lint. |

The shipped skills currently sit between 842 and 1,181 estimated tokens; shorter is better when the rule stays clear. Aim for **450–1,000 tokens** for a new skill and treat 1,200 as the recommended ceiling (1,600 is the hard limit).

### Where the budget goes

- **Discovery metadata** is `name`, `description`, `when_to_use`, and `tags`. A maximal 240-character description plus 320-character `when_to_use` costs roughly 160–200 estimated tokens before the body. Keep both dense.
- **The body** is loaded when the skill triggers. `keel stats` reports canonical tokens (whole file), body tokens, description length, and the per-target overhead of frontmatter and adaptation.
- **Exports are heavier.** `keel export` concatenates every skill with headings, metadata, and a preamble. Exporting all 20+ skills into one always-on `AGENTS.md` puts the entire pack in context at once. Prefer installed skills where the host supports progressive disclosure, or export a subset by copying the skills you want into a separate pack directory and exporting with `--root`.

### Trimming without losing the rule

1. Delete motivation paragraphs that repeat the rule.
2. Convert prose steps into numbered imperatives.
3. Keep one example, not three; make it the hardest case the rule handles.
4. Cut code samples to the lines that show the difference. Full files belong in docs.
5. Remove adjectives. "Verify with the focused test and the full suite" beats "thoroughly and carefully verify everything."

---

## 5. Do and don't

| Do | Don't |
| --- | --- |
| Encode **one** behavior change per skill. | Bundle five unrelated rules into a "best practices" manifesto. |
| State triggers a model can recognize in a task: file types, commands, risk words. | Write "use when helpful" or "for quality work." |
| Write a rule an observer can check: "run the check after the final edit and report the exit code." | Write a rule that cannot be verified: "be rigorous." |
| Start procedure steps with verbs and end with verification. | Write an essay of background and hope the agent extracts the steps. |
| Name observable anti-patterns an agent actually commits. | Moralize with "don't be lazy" or "avoid bad code." |
| Show a realistic before/after or command and result in `Example`. | Use a placeholder like "imagine a bug" with no specifics. |
| Use exact H2 titles in order and confirmed checklist items (`- [ ]`). | Rely on a fence for bullets, `- [x]` items, or bold pseudo-headings to count. |
| Keep the file under 1,200 estimated tokens and lint-clean. | Paste a 300-line reference file into `Example`. |
| Test the skill on a real prompt before sharing it. | Assume a lint pass means the skill changes behavior. |
| Bump `version` when the rule or procedure changes. | Silently rewrite a rule teams already depend on. |

### Conflict is part of authoring

A skill must coexist with the other skills in the pack and with explicit user instructions. When testing, ask what should happen if a conflicting instruction is active. The pack's standard is: follow an explicit user instruction, name which rule was set aside, and apply the more specific or safety-critical skill for the situation. State such precedence inside the rule only where it matters.

---

## 6. What `keel lint` checks

Run `keel lint` before every handoff. `keel lint --fix-index` regenerates `skills.json` first; `keel lint --no-index` checks skills without verifying the index; `keel lint --json` emits machine-readable output. Lint exits non-zero on errors; warnings alone still exit zero.

| Severity | Code | Trigger |
| --- | --- | --- |
| error | `frontmatter` | Missing or unterminated frontmatter, invalid YAML subset, duplicate key, indentation problem |
| error | `missing-field` / `unknown-field` | Required field absent; any field outside the five allowed |
| error | `name-type` / `name-format` / `name-length` / `name-mismatch` / `duplicate-name` | Invalid or mismatched skill name |
| error | `description-type` / `description-format` / `description-length` | `description` not a string, multiline, or outside 40–240 chars |
| error | `when-to-use-type` / `when-to-use-format` / `when-to-use-length` | `when_to_use` not a string, multiline, or outside 20–320 chars |
| error | `tags-type` / `tags-empty` / `tags-count` / `tag-type` / `tag-format` / `tag-duplicate` | Tags not a list, empty, more than 6, wrong type, bad slug, or repeated |
| error | `version-type` / `version-format` | Version not a string or not semantic versioning |
| error | `empty-body` / `missing-section` / `duplicate-section` | Empty body, absent required H2, or repeated H2 |
| error | `rule-too-short` | `The Rule` under 40 characters |
| error | `procedure-numbered` / `procedure-numbering` | Fewer than 3 numbered steps, or numbering does not run 1..N |
| error | `anti-patterns-count` | Fewer than 3 `- ` bullets in `Anti-patterns` |
| error | `checklist-items` | Fewer than 4 `- [ ]` items in `Checklist` |
| error | `example-too-short` | `Example` under 80 characters |
| error | `token-budget` | More than 1,600 estimated tokens |
| error | `index-missing` / `index-stale` | `skills.json` absent or out of date with `skills/` (unless `--no-index`) |
| warning | `token-budget` | 1,201–1,600 estimated tokens |
| warning | `section-order` / `extra-section` | Required sections out of order; an H2 outside the five standard sections |
| error | `unexpected-entry` / `missing-skill-file` / `read-error` / `missing-skills-dir` / `no-skills` | Pack layout problems (file in `skills/`, missing `SKILL.md`, unreadable file, or empty pack) |

Warnings are worth fixing before a release. A linter pass is the floor, not proof that the skill works.

---

## 7. Workflow: from recurring failure to shipped skill

1. **Start with a real failure.** Pick one wrong behavior you have seen an agent produce more than once. If you cannot point to a concrete sloppy output, you are not ready to write the rule.
2. **Scaffold:** `keel new <name>` creates `skills/<name>/SKILL.md` and updates `skills.json`.
3. **Write the rule first.** Finish `The Rule`, then derive steps that enforce it. If a step does not serve the rule, delete the step.
4. **Write the example from memory of a real task.** A before/after with actual code or commands is worth more than three abstractions.
5. **Lint:** `keel lint --fix-index` until there are zero errors and zero warnings.
6. **Check cost:** `keel stats` confirms the per-skill and per-target token load.
7. **Test behavior:** run the same prompt with and without the skill on a scratch project. The agent should produce a visibly different diff or report, and the skill should not fire on unrelated tasks.
8. **Preview the install:** `keel install <name> --target <target> --dry-run`, then install for real.
9. **Ship the file and the index together:** `skills/<name>/SKILL.md` and `skills.json`. Install a fresh copy from the pack with `keel install <name> --target claude`.

---

## 8. Three worked examples

These three skills are complete, lint-shaped examples. They are not part of the shipped pack; copy the structure or use them as a starting point. Token estimates use keel's `ceil(chars / 4)` estimator over the whole file.

### Example A: `lock-safe-migrations` (production safety)

A rule for schema changes on live tables. It shows how to turn an incident class into a procedure with concrete alternatives, bounded steps, and an explicit "unverified" reporting path. (About 826 estimated tokens.)

````markdown
---
name: lock-safe-migrations
description: "Prevent schema migrations from locking live tables by requiring an expand/contract plan, a lock check, and a rollback path before production DDL ships."
when_to_use: "When adding or changing a migration, index, constraint, column default, or backfill on a table that production traffic reads or writes."
tags: [database, migrations, production-safety]
version: "1.0.0"
---

# Lock-Safe Migrations

A migration that blocks writes for minutes is an outage with a deploy timestamp.

## The Rule

Name the lock each migration takes, bound how long it holds, and split blocking or destructive DDL into expand, migrate, and contract steps. Never ship a single migration that rewrites a large live table while traffic is running.

## Procedure

1. List every table and index the migration touches, with row count and current read/write traffic.
2. Classify each statement by the lock it takes on your database version. Split any statement that holds an exclusive lock through a full-table rewrite, index build, or unbounded backfill into separate migrations.
3. Expand first: add nullable columns or new tables and deploy code that writes both old and new shapes.
4. Backfill in small, resumable batches with throttling; then add constraints as `NOT VALID` and validate them separately.
5. Contract last: remove old reads and writes in one deploy, then drop old columns or tables in a later deploy after a verified backup.
6. Time the migration on production-scale staging or a restored snapshot, and report the measured lock duration or mark it unverified.

## Anti-patterns

- Adding a non-null column with a volatile default or changing a column type in one live-table `ALTER TABLE`.
- Backfilling with a single unbounded `UPDATE` while the table serves writes.
- Creating an index without the concurrent option inside a deploy transaction on a large table.
- Dropping or renaming a column in the same release that stops writing it.
- Reporting "migration is safe" without measuring lock time on production-scale data.

## Checklist

- [ ] Every touched table and index is listed with the locking step.
- [ ] No migration mixes expand, backfill, and contract work.
- [ ] Backfills are batched, resumable, and throttled.
- [ ] Index creation uses the concurrent form where the engine supports it.
- [ ] A rollback or forward-fix plan is written down.
- [ ] Lock duration was measured, or explicitly marked unverified.

## Example

Task: add a required `currency` column to `invoices` (12 million rows).

Without this skill: one migration adds `currency text NOT NULL DEFAULT 'USD'` and a non-concurrent index. The table rewrite holds an exclusive lock and checkout writes stall for four minutes.

With this skill:
1. Migration A adds nullable `currency` and builds the index concurrently.
2. A batched backfill updates 5,000 rows at a time with a pause between batches.
3. Code deploys writing `currency` on every new invoice.
4. Migration B adds `CHECK (currency IS NOT NULL) NOT VALID`, then `VALIDATE CONSTRAINT` in a separate step.
5. A later migration drops the temporary default after a verified backup.

Verified by: timing lock holds on a restored production snapshot; `SELECT count(*) FROM invoices WHERE currency IS NULL` returns 0; the index is valid.
````

**What to copy here:** steps name the actual DDL tactic instead of saying "be careful"; the example includes the numbers that make the risk real; the checklist mirrors the failure modes.

### Example B: `keyboard-reachability` (testable UX quality)

Accessibility rules drift into vague advice. This version makes keyboard access observable: specific keys, specific focus behavior, and a manual walkthrough that counts as verification. (About 833 estimated tokens.)

````markdown
---
name: keyboard-reachability
description: "Ensure every interactive control can be reached, operated, and seen with a keyboard alone. Load when building or reviewing menus, dialogs, forms, or custom controls."
when_to_use: "When a change adds or edits interactive UI, custom buttons, dialogs, menus, focus styles, or keyboard shortcuts, or when accessibility is part of the review."
tags: [accessibility, frontend, ui, keyboard]
version: "1.0.0"
---

# Keyboard Reachability

A mouse is optional; the keyboard is not.

## The Rule

Every interactive control must be reachable in a logical Tab order, operable with standard keys, visibly focused, and free of keyboard traps. Use a native interactive element before adding ARIA roles or custom key handlers.

## Procedure

1. List every interactive element the change adds or modifies, including icon buttons, hover-only actions, custom dropdowns, dialog close buttons, and drag handles.
2. Prefer native `<button>`, `<a href>`, `<input>`, `<select>`, or `<dialog>`. Add ARIA only when no native element can express the control.
3. Walk the flow using only the keyboard: Tab and Shift+Tab for order, Enter and Space to activate, Escape to close overlays, and arrow keys inside composite widgets.
4. On open, move focus into a modal and keep Tab inside it; on close, restore focus to the trigger. Never remove focus outlines without an equally visible replacement.
5. Run automated checks as a supplement, then record the exact keyboard path you walked and what happened.

## Anti-patterns

- A clickable `<div>` or `<span>` with `onClick` and no keyboard behavior.
- `outline: none` or `outline: 0` with no visible `:focus-visible` replacement.
- A dialog that leaves focus on the page behind it or never returns focus to its trigger.
- A menu that opens only on hover and cannot be opened or navigated from the keyboard.
- Positive `tabIndex` values used to patch a confusing focus order.

## Checklist

- [ ] Every interactive control is reachable with Tab in a logical order.
- [ ] Enter and Space activate buttons; Escape closes dialogs and menus.
- [ ] Focus is visible at every stop and never hidden behind sticky elements.
- [ ] Opening a modal moves focus inside; closing it restores focus to the trigger.
- [ ] Native controls were used where possible, and no keyboard trap remains.
- [ ] The keyboard walkthrough is recorded in the change description.

## Example

Task: add an icon-only "Delete draft" button that opens a confirmation dialog.

Without this skill: a clickable `<span onClick>` opens a `<div>` overlay, CSS removes the outline, and focus stays on the page behind the overlay. A keyboard user cannot reach or dismiss the action.

With this skill:
1. The trigger is `<button type="button" aria-label="Delete draft">`.
2. The confirmation uses native `<dialog>` and opens with `showModal()`.
3. On open, focus moves to the Cancel button; Tab stays inside the dialog.
4. Confirming deletes the row and returns focus to the next draft's Delete button.
5. `:focus-visible` gets a 2px outline with at least 3:1 contrast.

Verified by: unplugging the mouse and walking Tab to Delete draft, Enter to open, Tab and Shift+Tab inside the dialog, Enter to confirm, and observing focus return to the next draft row. The automated axe scan reports no critical issues.
````

**What to copy here:** "accessible" became a list of testable keys and focus states; the example names the verification walkthrough, not just the final markup.

### Example C: `dependency-gate` (supply-chain and simplicity)

This rule has a cheap default path (use the standard library or existing code) and a short checklist for the cases where a package is genuinely justified. (About 811 estimated tokens.)

````markdown
---
name: dependency-gate
description: "Require a written justification and a smaller-alternative check before adding any third-party package. Load when a task proposes a new library, SDK, CLI tool, or runtime dependency."
when_to_use: "Before editing a manifest, lockfile, Dockerfile, or import when the change adds a third-party package, upgrades a major version, or reaches for a library to solve a small problem."
tags: [dependencies, supply-chain, code-review, yagni]
version: "1.0.0"
---

# Dependency Gate

A dependency is code you ship, patch, and trust for as long as the product lives.

## The Rule

Before adding a third-party package, prove the standard library or existing project code cannot do the job cheaply, check the exact version's license, maintenance, advisories, and transitive size, and record why the dependency earns its place.

## Procedure

1. State the job in one sentence and list the standard-library and already-installed alternatives with their cost.
2. Check the exact version's license compatibility, release activity, open security advisories, install size, and transitive dependency count.
3. Reject packages that duplicate an existing dependency's job, lack maintenance, or bring a compiler or runtime for a small convenience.
4. If the package passes, constrain the version per repository policy, update the lockfile, and import only the surface you need.
5. Add one test at your integration boundary that proves the product behavior, not the library's internals.
6. Record the justification in the pull request or an ADR, including what would make you remove the dependency later.

## Anti-patterns

- Installing a large date or utility library to replace five lines of standard-library code.
- Adding a package without checking its license or transitive dependencies.
- Introducing a second HTTP client, test runner, or date library beside the one already in use.
- Pulling an unreviewed latest version or vendoring source without its license notice.
- Hiding a new dependency inside a generated lockfile diff with no explanation.

## Checklist

- [ ] The change states the job and why stdlib or existing code cannot do it cheaply.
- [ ] License, release activity, advisories, and transitive size were checked for the exact version.
- [ ] No existing dependency already covers the same job.
- [ ] Version constraints follow repository policy, and the lockfile is updated.
- [ ] A product-level test covers the integration, not the library's own behavior.
- [ ] The justification and removal trigger are written in the PR or an ADR.

## Example

Task: accept dates written as `2026-03-01` or `03/01/2026` in a CSV importer.

Without this skill: the agent adds a date-parsing library plus six transitive packages (12 MB, two unmaintained) to support two known formats, and never checks the license.

With this skill: `datetime.strptime` handles both formats in twelve lines with explicit error messages for invalid rows. Four tests cover both formats, an invalid date, and a wrong format.

Verified by: the focused importer tests pass; the dependency manifest and lockfile are unchanged. The PR notes that free-form, localized dates would justify revisiting a library with a license and security review.
````

**What to copy here:** the rule is expensive only when a dependency is proposed; the default path is cheaper than the gate. The example includes both the "stdlib wins" outcome and the explicit condition that would change the answer.

---

## 9. Pre-ship checklist for authors

- [ ] The skill changes one behavior, and a real task triggered the idea.
- [ ] Folder name, `name`, and all five frontmatter fields match the rules.
- [ ] `description` and `when_to_use` are single lines and fit their character limits.
- [ ] The five H2 sections are present, in order, spelled exactly.
- [ ] `Procedure` has at least 3 sequentially numbered steps outside fences.
- [ ] `Anti-patterns` has at least 3 observable bullets outside fences.
- [ ] `Checklist` has at least 4 `- [ ]` items outside fences.
- [ ] `Example` contains a concrete before/after or command/result.
- [ ] `keel lint --fix-index` passes with zero errors and zero warnings.
- [ ] `keel stats` shows the skill at or under 1,200 estimated tokens (hard ceiling 1,600).
- [ ] The test prompt with and without the skill produces the intended behavior difference.
- [ ] `skills/<name>/SKILL.md` and `skills.json` are ready to ship together.
