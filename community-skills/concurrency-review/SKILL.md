---
name: concurrency-review
description: Review concurrent and async code for races, deadlocks, lost updates, and leaked tasks before they become flaky production incidents.
when_to_use: Reviewing or writing code that uses threads, async/await, goroutines, locks, queues, shared caches, database transactions, or background jobs.
tags: [concurrency, async, code-review, reliability, threads]
version: "0.1.0"
---

# Concurrency Review

## The Rule

Shared mutable state needs one owner and one synchronization rule. A check and the action depending on it must be one atomic step, locks are never held across I/O or `await`, and every spawned task has an owner, a bound, and a failure path.

## Procedure

1. List the shared state the change touches: variables, caches, files, DB rows, pools, captured objects. For each, name the writer and what serializes access.
2. Find check-then-act sequences (`if not exists: create`, read-modify-write) and make them atomic: unique constraint or upsert, `SELECT ... FOR UPDATE`, compare-and-swap, or version column with retry.
3. Check lock discipline: one documented lock order, no lock across network, disk, DB calls, or `await`, acquisition timeouts, no foreign code under a lock.
4. Inspect every interleaving point: `await`, channel or queue receive, pool submit, callback, signal handler. Confirm invariants hold at each and no loop shares mutable state.
5. Bound all concurrency: semaphores, worker pools, queue sizes, timeouts, cancellation. Fire-and-forget tasks must be awaited, tracked, or detached with logged errors.
6. Require idempotency for anything retried or delivered at least once (queues, webhooks, payments): persist a dedupe key before the side effect.
7. Verify visibility and single-thread assumptions: no non-atomic double-checked locking, no shared mutable defaults, and no belief that single-threaded async code is race-free.
8. Demand a test that fails without the fix: a stress test, a barrier forcing the bad interleaving, a race detector (`go test -race`), or a scheduler hook.

## Anti-patterns

- `if (!cache.has(key)) cache.set(key, await load(key));`: both requests load and the slower write wins.
- Holding a mutex or DB transaction across an API call, email send, or template render.
- `asyncio.create_task(...)` or `go func()` with no reference, error handling, or shutdown wait.
- Locking on `this`, a string, or a boxed primitive; locking two resources in opposite orders.
- Reading a balance, computing in app code, and writing it back without a row lock or version.

## Checklist

- [ ] Every shared mutable value has one owner and one synchronization rule.
- [ ] Check-then-act paths are atomic (constraint, lock, or compare-and-swap).
- [ ] No lock or transaction is held across I/O or `await`.
- [ ] Every spawned task is bounded, awaited, and logs its errors.
- [ ] Retried operations are idempotent with a persisted dedupe key.
- [ ] A race detector or forced-interleaving test backs the change.

## Example

```python
# Bad: check-then-act across an await; both requests insert
async def claim(user_id: str) -> bool:
    if not await db.exists("claims", user_id=user_id):
        await asyncio.sleep(0)  # another task interleaves here
        await db.insert("claims", user_id=user_id)
        return True
    return False

# Good: atomic; the database picks a winner
async def claim(user_id: str, key: str) -> bool:
    row = await db.fetch_one(
        "INSERT INTO claims (user_id, key) VALUES ($1, $2) "
        "ON CONFLICT DO NOTHING RETURNING user_id", user_id, key)
    return row is not None
```
