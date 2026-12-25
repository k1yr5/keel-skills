---
name: sql-migration-safety
description: Ship schema changes with expand-and-contract migrations that stay backward compatible, avoid long locks, and can be rolled back.
when_to_use: Writing or reviewing a database migration, changing a table schema, adding an index, or backfilling data in a live production database.
tags: [database, sql, migrations, safety]
version: "0.1.0"
---

# SQL Migration Safety

Schema changes break running code before they break the database. Treat every migration as compatible with both the old and new application version.

## The Rule

Never combine a destructive or blocking schema change with the code that depends on it. Every migration ships in expand, migrate, contract order, is backward compatible with the previous release, and names its lock level and rollback plan before it touches production.

## Procedure

1. State the change in expand/contract terms: what is added now (nullable column, table, index), what code reads both shapes, and which later release drops the old shape.
2. Check the lock each statement takes on your engine (Postgres `ALTER TABLE` locks, MySQL `ALGORITHM=INSTANT`). Rewrite statements that rewrite the table or block writes on a hot table.
3. Make additions nullable or defaulted; add constraints as `NOT VALID` and `VALIDATE CONSTRAINT` separately; build indexes concurrently where the engine allows.
4. Backfill in bounded batches (1k to 10k rows) with a throttle, idempotent predicates, and progress logs, never one unbounded `UPDATE`.
5. Keep old and new columns in sync in application code (dual-write or trigger) until every reader has moved, then compare both with a verification query.
6. Ship the migration alone, run it, then deploy code that tolerates both schemas. Drop old columns, indexes, and tables only in a later release after confirming no reads remain.
7. Write the rollback before merging and time the migration on a restored production-sized snapshot. Never edit a migration that has already run anywhere.

## Anti-patterns

- Renaming a column in one deploy, or dropping it while the previous app version still selects it.
- A full-table `UPDATE`, `CREATE INDEX` without `CONCURRENTLY` in Postgres, or `ADD COLUMN ... NOT NULL` with no default on a large table.
- Editing a migration that already ran because it was merged only recently.
- Adding a foreign key or `NOT NULL` that validates every row under an `ACCESS EXCLUSIVE` lock.
- Mixing a backfill, a schema change, and a flag removal in one pull request.

## Checklist

- [ ] Migration is backward compatible with the currently deployed code.
- [ ] Lock level and expected duration are stated per statement.
- [ ] Destructive steps live in a separate, later migration.
- [ ] Backfill is batched, throttled, idempotent, and resumable.
- [ ] Rollback or forward-fix plan is written in the pull request.
- [ ] Timed against production-sized data, not an empty dev database.

## Example

```sql
-- Expand (deploy alone, safe with old code):
ALTER TABLE orders ADD COLUMN currency text;
CREATE INDEX CONCURRENTLY idx_orders_currency ON orders (currency);

-- Backfill (batched, resumable; repeat until zero rows updated):
UPDATE orders SET currency = 'USD'
WHERE id IN (SELECT id FROM orders WHERE currency IS NULL ORDER BY id LIMIT 5000);

-- Constraint without a long lock:
ALTER TABLE orders ADD CONSTRAINT orders_currency_nn
  CHECK (currency IS NOT NULL) NOT VALID;
ALTER TABLE orders VALIDATE CONSTRAINT orders_currency_nn;

-- Contract (only after code stops reading it):
ALTER TABLE orders DROP COLUMN legacy_currency_code;
```
