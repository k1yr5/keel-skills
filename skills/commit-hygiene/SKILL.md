---
name: commit-hygiene
description: "Make each commit one reviewable, reversible change with a clear why, passing tests, and no stray files. Load before staging or committing, or when splitting a messy working tree."
when_to_use: "Before staging or committing changes, when splitting a large working tree into commits, writing a commit message, or deciding whether generated and unrelated files belong in a commit."
tags: [git, commits, review, hygiene]
version: 1.0.0
---

# Commit Hygiene

A messy history is not a personality quirk. It makes every revert, bisect, and review slightly worse, and sometimes much worse.

## The Rule

A commit is a unit of intent, not a save point. Each commit builds, passes its relevant checks, contains one logical change, and explains why it exists. If reverting it would also undo an unrelated fix, the commit is too big; if it contains a secret or scratch file, it is too careless.

## Procedure

1. Inspect `git status --short` and the full diff before staging anything, including untracked files. Know exactly what you are about to include.
2. Group changes by intent: behavior change, the tests that prove it, pure refactor or formatting, dependency update, docs. Do not mix a refactor with a feature or a fix.
3. Stage explicit paths or hunks, for example `git add -p`. Use `git add -A` only after you have reviewed every untracked file and confirmed that nothing local, generated, or secret is present.
4. Run the tests relevant to that commit before committing, or state clearly why no test applies. Never commit on top of a known failing test without marking the commit as intentionally broken.
5. Write an imperative subject line of 72 characters or fewer, no trailing period. Leave a blank line, then explain why the change is needed, notable tradeoffs, and the issue or ticket if one exists. Follow repository conventions such as Conventional Commits when they are already in use.
6. Verify the result with `git show --stat` and `git status`. The commit should contain exactly the intended files and the working tree should be clean or hold only known follow-up edits.
7. Never commit secrets, `.env` files, keys, tokens, virtualenvs, `node_modules`, build output, logs, editor backups, or large binaries. Never force-push a shared branch or rewrite commits that belong to someone else.

## Anti-patterns

- A single "update stuff" commit mixing a feature, a format pass, and a dependency bump.
- Committing while tests fail and promising to fix it in the next commit.
- Blindly staging everything and shipping `.env`, a token, a local database, or a scratch file.
- Subjects like "WIP", "fix", "changes", or "." with no body explaining why.
- Committing generated artifacts or lockfile churn without the manifest or tool change that caused it.
- Mixing a rename with logic changes so reviewers cannot tell what actually changed.
- Rewriting shared branch history or reverting someone else's work to make your diff cleaner.

## Checklist

- [ ] I reviewed `git status` and the full diff before staging.
- [ ] The commit has one logical intent and excludes unrelated changes.
- [ ] Relevant tests pass at this commit, or the gap is explicitly noted.
- [ ] No secrets, local files, logs, build output, or stray artifacts are staged.
- [ ] The subject is imperative, at most 72 characters, and the body explains why.
- [ ] The message follows any convention the repository already uses.
- [ ] `git show --stat` confirms the commit contains exactly what I intended.

## Example

One careless commit of a feature branch:

```text
update
- add CSV export, reformat reports.py, bump httpx, add local .env.test
```

Three reviewable commits instead:

```text
feat(export): add CSV format to monthly reports endpoint

Adds `format=csv` while keeping JSON as the default response.
Uses stdlib csv.writer so cells with commas and quotes are escaped.
Refs: REPORT-214

test(export): cover CSV escaping, headers, and auth

chore(deps): pin httpx to 0.28.1 for the CSV streaming fix

CVE-2025-0000 affects the previous version's chunked reads.
```

Each commit can be reviewed, tested, bisected, and reverted on its own. The `.env.test` file never reaches the repository.
