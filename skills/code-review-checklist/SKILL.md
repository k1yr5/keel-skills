---
name: code-review-checklist
description: "Review diffs for correctness, scope, security, tests, and maintainability with actionable, severity-ranked comments. Load when reviewing a pull request, self-reviewing before commit, or responding to review."
when_to_use: "Before requesting review on your own branch, while reviewing a teammate's pull request, or when resolving review comments and deciding whether a change is ready to approve."
tags: [code-review, pull-requests, quality, feedback]
version: 1.0.0
---

# Code Review Checklist

A good review catches the bug before production and teaches the author something reusable. A bad review blocks on indentation and misses the missing authorization check.

## The Rule

Review the change, not the author. Every comment must be actionable, tied to a line or artifact, and labeled blocking or non-blocking. Correctness, security, and data loss outrank style; anything a formatter can fix is not a blocker. Approve only when you would ship it yourself.

## Procedure

1. Read the description and ticket, then the diff stat. Restate the intended change in one sentence. If the diff does not match that sentence, stop and ask before reviewing details.
2. Correctness pass: trace inputs to outputs. Check empty and null cases, boundary values, error paths, concurrency, resource cleanup, and compatibility with existing callers.
3. Test pass: do the tests exercise the changed behavior? Would they fail without the change? Do they cover the failure cases and not just the happy path? Run them locally when feasible.
4. Risk pass: trust boundaries, secrets, authorization, injection, migration and rollback safety, performance regressions, and public contract changes.
5. Readability pass: local consistency, naming, dead code, and missing docs. Limit comments to things that affect understanding or maintenance; skip personal taste.
6. Write each comment with severity, location, the problem, and a concrete suggestion or question. Separate blocking findings from non-blocking suggestions in the verdict.
7. Re-review after updates. Resolve threads only when addressed, and state residual risks in the approval. Self-review your own diff with the same checklist before requesting review.

## Anti-patterns

- "LGTM" without reading the tests, running anything, or checking the risky parts.
- Rubber-stamping a 2,000-line diff because CI is green.
- Blocking a bug fix on personal style preferences that a formatter or linter should own.
- Vague comments like "this is confusing" with no explanation or suggested direction.
- Demanding a rewrite or unrelated cleanup in a focused pull request.
- Ignoring deleted, skipped, or weakened tests and generated files you should not review by hand.
- Approving with unresolved security, data-loss, or contract-breaking issues.

## Checklist

- [ ] The diff matches the ticket, and scope is appropriate.
- [ ] Correctness and edge cases were traced through the code, not assumed.
- [ ] Tests actually cover the change and would fail without it.
- [ ] Security, authorization, and secrets were checked.
- [ ] Backward compatibility and migration rollback were considered.
- [ ] Every comment has a location, severity, and concrete next step.
- [ ] No pure style blockers or unrelated scope creep were demanded.
- [ ] The verdict states approval or required changes plus residual risks.

## Example

Review comments on a CSV export pull request:

```text
[blocking] api/export.py:41
`limit` comes from the query string and is interpolated into SQL:
f"SELECT ... LIMIT {limit}". Use a bound parameter. With the current code,
`?limit=1; DROP TABLE exports` reaches the database. Add a regression test
in tests/test_export.py next to the existing pagination test.

[blocking] tests/test_export.py:88
The new test asserts 200 for an unauthenticated request, but the existing
contract requires 401. Check whether the route is missing the auth dependency.

[suggestion, non-blocking] api/export.py:60
This buffers all rows in memory. Acceptable for the current 1,000-row cap;
consider streaming as a follow-up once the cap is raised.

Verdict: request changes (2 blocking issues). Scope matches REPORT-214.
```

The author knows exactly what blocks merge, why, where, and what does not need to be done now.
