---
name: minimal-diff
description: "Keep every diff scoped to one intent, with no drive-by renames, reformatting, or unrelated cleanups. Load before editing code, reviewing a branch, or preparing a pull request."
when_to_use: "Before the first edit on an existing codebase, when touching files with messy formatting, or whenever you notice adjacent problems that are tempting to fix in the same change."
tags: [diffs, scope, pull-requests, discipline]
version: 1.0.0
---

# Minimal Diff

Reviewers do not reject large diffs because they are lazy. They reject them because unrelated changes hide defects and make rollback dangerous.

## The Rule

Every changed line must trace to the task. If a reviewer cannot connect a hunk to the request, delete the hunk or split it into its own change. One diff, one intent: never mix behavior changes with refactoring, formatting, or dependency upgrades.

## Procedure

1. Before editing, write a one-sentence intent for the change and capture the baseline with `git status --short` and `git diff --stat`.
2. Open only the files needed. When you spot an adjacent issue, add it to a "noticed, not touching" list and leave the code alone.
3. Change existing lines narrowly. Match the surrounding style even if you would format it differently, and avoid reordering imports, renaming symbols, or rewording comments unless required.
4. After editing, run `git diff --stat` and read the complete diff from top to bottom before running tests.
5. Label each hunk in your head as required, fallout, or drive-by. Fallout means tests, types, docs, or generated files that the required change forces you to update. Revert every drive-by hunk.
6. If fallout is unexpectedly large, stop and reassess the approach instead of forcing it through. If someone asks for a cleanup mid-task, split it instead of appending it.
7. Run the nearest tests, then inspect the final diff once more for whitespace-only or accidental changes.

## Anti-patterns

- Running a formatter or import sorter across a whole file while fixing a one-line bug.
- Renaming a helper, class, or parameter during a behavior change so the real fix is buried.
- Upgrading dependencies or regenerating lockfiles in a feature or bug-fix pull request.
- Fixing unrelated lint warnings because "CI might complain" when CI does not flag them.
- Deleting code you believe is unused without searching all call sites, templates, and dynamic references.
- Adding a new file when a small edit to an existing file would do.

## Checklist

- [ ] The change has one stated intent.
- [ ] Every hunk maps directly to that intent or is forced fallout from it.
- [ ] No unrelated formatting, import churn, renames, or comment rewrites appear.
- [ ] Adjacent issues are recorded for later, not fixed inline.
- [ ] New files are strictly necessary.
- [ ] I read the full diff line by line, not just the stat summary.
- [ ] The commit message describes the same scope as the diff.

## Example

Task: "Fix the retry count in the uploader." The uploader currently retries three times even when `max_retries=1`.

```diff
 # uploader.py
-def upload(blob, max_retries=3):
-    for attempt in range(3):
+def upload(blob, max_retries=3):
+    for attempt in range(max_retries):
         try:
             return client.put(blob)
         except Timeout:
             continue
```

That is the whole functional diff, plus one test that requests `max_retries=1` and asserts a single attempt. Renaming `blob` to `payload`, sorting imports, and reformatting the file belong in separate commits, if anywhere. Reviewers can now see the bug and the fix in ten seconds.
