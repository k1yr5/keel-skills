---
name: plan-then-build
description: "Write a short, verifiable plan before editing multi-step work, then execute and update it as facts change. Load for features, refactors, migrations, or tasks over about 30 minutes."
when_to_use: "Before starting any task that touches multiple files, needs investigation first, involves a migration or refactor, or has more than one plausible implementation path."
tags: [planning, execution, features, process]
version: 1.0.0
---

# Plan Then Build

Most failed agent tasks do not fail at typing. They fail because the agent started editing before it knew what "done" meant or which files were involved.

## The Rule

No multi-step edit without a written plan that names the goal, the files, the steps, and the verification. Keep the plan as short as the work allows. Treat it as a contract you update when reality disagrees, not a prediction you defend after the code proves it wrong.

## Procedure

1. Clarify the goal, non-goals, constraints, and one observable success check. Ask the user only questions that block the design; make reasonable assumptions explicit for the rest.
2. Inspect enough of the codebase to ground the plan: entry points, existing patterns, tests, and the files likely to change.
3. Write an ordered plan of two to ten steps in dependency order. Name exact files or symbols and mark risky or unknown steps.
4. Give every milestone a verification: a test command, an end-to-end call, a lint or build, or a concrete artifact to inspect.
5. For risky, irreversible, or genuinely ambiguous choices, present the options and your recommendation before editing. Otherwise proceed without asking for permission to do the obvious.
6. Execute one step at a time. Run the nearest check after each step and mark it done only when the check passes. When a fact changes the plan, stop and revise the plan before continuing.
7. Before finishing, compare the result to the original goal and non-goals. Report deviations, anything unverified, and follow-ups.

## Anti-patterns

- Starting a forty-file refactor with no written steps and "exploring as we go".
- A plan with no verification, so every step is declared complete by optimism.
- Asking the user a dozen trivial questions instead of stating reasonable assumptions.
- Silently widening scope mid-task because another problem looked interesting.
- Writing a plan so detailed it is just the code, then treating it as unchangeable.
- Abandoning the plan after the first surprise without telling the user.
- Running an irreversible migration, drop, or force-push with no rollback step in the plan.

## Checklist

- [ ] The goal, non-goals, and observable success check are written.
- [ ] The plan is grounded in files and symbols I actually read.
- [ ] Steps are ordered by dependency and small enough to verify.
- [ ] Every step or milestone has a concrete verification.
- [ ] Risks, unknowns, and rollback for irreversible actions are named.
- [ ] The plan was updated when implementation facts changed.
- [ ] The final summary compares the result to the original plan and names deviations.

## Example

Task: "Add a CSV export option to the existing JSON reports endpoint."

```markdown
# Plan: CSV export for GET /reports/export

Goal: `GET /reports/export?format=csv` returns the same rows as JSON, with auth unchanged.
Non-goals: XLSX, background jobs, streaming for >100 MB files.

1. Read `api/reports.py`, auth dependency, and existing export tests. [done]
2. Add tests in `tests/test_reports_csv.py`: auth required, header row, commas/quotes/newlines escaped. [expect fail]
3. Add `format` query param (default `json`); implement CSV branch with stdlib `csv.writer`. [verify: new tests pass]
4. Add contract test proving default JSON response is byte-identical. [verify: old + new tests pass]
5. Update `docs/api.md` and changelog. [verify: command examples run]
6. Run full suite and lint; review diff scope. [verify: all green]

Risks: buffering large reports in memory; documented as a non-goal and follow-up issue.
Rollback: revert the two commits; no schema or data migration.
```

When step 3 reveals the report query is already streamed, update step 3's note and keep going. The plan changes; the definition of done does not.
