---
name: ship-checklist
description: "Run the final pre-ship gate: scope verified, tests and lint green, docs updated, rollout and rollback ready, and monitoring named. Load right before opening a PR, merging, tagging, or deploying."
when_to_use: "Immediately before opening a pull request, merging to main, cutting a release, or deploying to production, and when deciding whether work is truly ready to hand off."
tags: [release, checklist, shipping, deployment]
version: 1.0.0
---

# Ship Checklist

The last five minutes before merge are the cheapest place to catch a missing migration, a stale generated file, or an untested claim. Use them.

## The Rule

Shipping is a verified state, not a feeling. Nothing ships until its verification is green after the last edit, its failure mode is observable, and someone can undo it. If anything is unverified, say so before merge, not after.

## Procedure

1. Freeze scope. Compare the full diff to the ticket and remove stray files, debug output, dead experiments, and commented code. Confirm no secrets are present and generated files are current (for this repository that includes `skills.json`).
2. Run the full gate on the final code: tests, lint, type checks, format checks, and build or package steps when they exist. Record the exact commands and results. Fix failures or stop and report them; do not skip them quietly.
3. Exercise the changed boundary end to end: invoke the CLI, call the route, render the component, or dry-run the migration against realistic input. Mocked unit tests do not prove wiring.
4. Update docs, changelog, version, examples, and indexes in the same change. Run the commands in the quickstart or examples to make sure they still work.
5. Write rollout notes: deploy order, feature flag or default, required migrations or backfills, config changes, monitoring signals, dashboards, and thresholds that trigger rollback.
6. Write the rollback: exact steps such as flag off, revert a specific commit, or restore data, who decides, and what data could be lost. If rollback is impossible, state that and get explicit acceptance before proceeding.
7. Read the final diff and CI status once more. Hand off a summary: what changed, verification with observed output, rollout and rollback, known risks, and follow-ups. Only then merge, tag, or deploy.

## Anti-patterns

- Merging with a failing or skipped CI job that nobody has explained.
- Reporting a green local run from before the last edit.
- Shipping behavior changes with no changelog, migration note, or version bump when the project expects one.
- A risky change with no feature flag, rollback step, or monitoring.
- Ignoring generated-file drift, such as a stale `skills.json` index, after a green test run.
- Leaving debug prints, dead feature flags, commented-out code, or `TODO` stubs in the diff.
- Force-pushing or disabling a check to make the gate green.
- Handing off a summary that lists changes but not what was verified or what remains risky.

## Checklist

- [ ] Scope matches the ticket and the diff contains no debug or stray files.
- [ ] The full test, lint, and build gate ran after the final edit and is green.
- [ ] An end-to-end check of the changed boundary was run and recorded.
- [ ] Docs, changelog, version, examples, and generated indexes are current.
- [ ] Rollout order, flags, and monitoring signals are written down.
- [ ] Rollback steps or an explicit no-rollback acceptance exist.
- [ ] CI is green and the final diff was re-read.
- [ ] Handoff states changes, verification, risks, and follow-ups.

## Example

A pull request handoff comment ready for review:

```markdown
## What changed
- Add `format=csv` to `GET /reports/monthly`; JSON remains the default.
- Add CSV escaping/auth tests and update `docs/api.md` and changelog.

## Verification (after final edit)
- `python -m unittest discover -s tests` -> 34 tests, OK
- `python -m keel lint` -> passed, 20 skills, 0 errors, skills.json in sync
- `curl -s -o /tmp/r.csv -w "%{http_code} %{content_type}" .../reports/monthly?format=csv`
  -> 200 text/csv; response has header + 3 rows, quoted comma preserved
- JSON contract test: response identical to baseline fixture

## Rollout / rollback
- No migration or config change. Standard deploy.
- Rollback: revert commit 4f2c1ab (additive route branch only).

## Risks / follow-ups
- Rows buffer in memory; fine under the 1,000-row cap. Follow-up #482 for streaming.
```

A reviewer can approve or challenge specific claims. If the CSV `curl` had returned 500, or the full suite had not been rerun after the docs edit, this block would not be written yet.
