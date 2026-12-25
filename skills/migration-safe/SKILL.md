---
name: migration-safe
description: "Make schema, data, config, and API migrations zero-downtime and reversible: expand, backfill, verify, switch, then contract. Load before writing database migrations, renames, backfills, or cutovers."
when_to_use: "Before changing a database schema, renaming or dropping columns, backfilling large tables, changing enum values or config formats, or cutting over between storage systems in production."
tags: [migrations, databases, zero-downtime, rollback]
version: 1.0.0
---

# Migration Safe

A migration that works on an empty test database proves almost nothing. Production has old code running during the deploy, rows arriving during the backfill, and no undo button unless you built one.

## The Rule

Never combine an incompatible change with a single deploy. Expand so old and new shapes coexist, backfill in bounded, idempotent, resumable batches, verify before switching, and contract only after the rollback window no longer needs the old shape. Every migration has a backup and rollback plan before it touches real data.

## Procedure

1. Inventory current and target shapes, data volume, every reader and writer, rolling-deploy behavior, and engine limits such as lock duration and replication lag. Name the backup or point-in-time recovery point and the rollback trigger.
2. Expand first: add nullable columns, new tables, or new indexes using online or concurrent options, without breaking currently deployed code. Deploy application code that tolerates both shapes.
3. Backfill in bounded batches keyed by primary key or a checkpoint. Make each batch idempotent and resumable, throttle it, and track progress. Capture rows written during the backfill through dual-write or change capture.
4. Verify before switching: row counts, null checks, checksums, and invariant queries. Run dual-read comparison or shadow reads on real traffic and investigate mismatches before acting on them.
5. Switch reads, then writes, behind a flag where possible. Deploy in stages and watch errors, latency, lock waits, and replication.
6. Contract only after old code is gone and the rollback window has passed: drop old columns or indexes, remove dual-write, delete obsolete flags. Keep the down migration honest about what it can restore.
7. Rehearse on a production-like snapshot and record timings, batch size, lock behavior, abort criteria, and exact rollback steps. Put verification queries in the runbook.

## Anti-patterns

- Renaming a column or table in one deploy while old and new application instances are both running.
- Adding a `NOT NULL` column with no default to a large table in one migration.
- Running one unbounded `UPDATE` over millions of rows and holding locks for its duration.
- A backfill that is not idempotent or cannot resume after a timeout or crash.
- Dropping the old column in the same pull request that adds the new one.
- Changing enum values, status codes, or serialized shapes that the previous app version cannot parse.
- A destructive down migration that drops data with no backup, or "verifying" by row count while checksums disagree.

## Checklist

- [ ] Backup or recovery point and rollback trigger are defined before any change.
- [ ] Expand step is compatible with old and new application code.
- [ ] Backfill batches are bounded, idempotent, resumable, and throttled.
- [ ] Writes during the backfill are captured by dual-write or equivalent.
- [ ] Counts, checksums, and invariants are verified before switching reads.
- [ ] Switch is staged or flagged, with monitoring for errors and lag.
- [ ] Contract is a later deploy, after the rollback window and old code removal.
- [ ] Rehearsal timings and exact rollback steps are documented.

## Example

Rename `users.name` to `full_name` without downtime:

```text
Phase 1 - Expand (deploy A)
  ALTER TABLE users ADD COLUMN full_name TEXT NULL;
  App writes `name` and `full_name`; still reads `name`. Rolling deploy is safe.

Phase 2 - Backfill (resumable, batches of 5,000 by id)
  UPDATE users SET full_name = name
  WHERE id > :last_id AND id <= :last_id + 5000 AND full_name IS NULL;
  Save the checkpoint; writes already populate full_name via dual-write.

Phase 3 - Verify
  SELECT count(*) FROM users WHERE name IS NOT NULL AND full_name IS NULL;  -- 0
  SELECT count(*) FROM users WHERE full_name IS DISTINCT FROM name;         -- 0

Phase 4 - Switch (deploy B)
  App reads `full_name`, keeps writing both. Monitor for one rollback window.
  Rollback = deploy A code; both columns are still populated.

Phase 5 - Contract (later deploy, old code gone)
  Stop dual-write, then DROP COLUMN name in a separate migration after a backup.
```

The dangerous drop happens last, not first.
