---
name: perf-profile-first
description: "Measure before optimizing: profile a real workload, fix the dominant cost, and re-measure to prove the gain. Load when code is slow, memory-heavy, or someone proposes a performance rewrite."
when_to_use: "When a user reports slowness or high memory use, before changing an algorithm or adding a cache, or when reviewing a pull request that claims a performance improvement."
tags: [performance, profiling, benchmarking, measurement]
version: 1.0.0
---

# Perf Profile First

Optimizing without measuring is guessing with extra confidence. The bottleneck is rarely where the intuition points, and the second bottleneck is usually created by the first "fix".

## The Rule

No optimization without a baseline and a profile. Fix the dominant cost the data shows, one change at a time, and re-measure the same workload. If you cannot show before and after numbers from a reproducible benchmark, you have not made it faster; you have made it different.

## Procedure

1. Define the workload and the user-visible metric: p50 or p95 latency, throughput, peak memory, query count, or payload size. Name the endpoint, command, or path and a realistic data size.
2. Record a baseline on unmodified code with a reproducible command, warmup, and several runs. Save the environment, dataset, and commit so the comparison is honest.
3. Profile to find the dominant cost: CPU profiler or sampling flame graph, allocation traces, query logs with `EXPLAIN ANALYZE`, tracing spans, or a bundle analyzer. Confirm how much total time the hotspot can possibly recover.
4. Write one hypothesis with an expected impact and choose the smallest fix: a better algorithm, removing an N+1 query, batching, adding an index, or caching with a known invalidation path. Avoid caches until the profile justifies one.
5. Make one change and run the correctness tests first. A faster wrong answer is not an optimization.
6. Re-run the identical benchmark several times and compare medians and spread, not your best run. Check whether the change moved cost to memory, database load, network calls, or another stage.
7. Keep the change only if the gain is material and worth its complexity. Record before and after, tradeoffs, and what remains slow. Revert experiments that did not help.

## Anti-patterns

- Micro-optimizing a loop that does not appear in the profile while the N+1 query dominates.
- Adding an unbounded cache or memoization with no invalidation story and no before measurement.
- Rewriting a service in a new framework before profiling the current one.
- Comparing runs on different datasets, machines, or warmup states.
- Reporting the single best run, or a percentage with no absolute numbers.
- Making code async when the time is spent in CPU-bound Python or a synchronous database call.
- Ignoring memory, lock contention, or downstream load that the "optimization" shifted elsewhere.

## Checklist

- [ ] The workload, data size, and user-visible metric are defined.
- [ ] A reproducible baseline with several runs is recorded before editing.
- [ ] A profile or query plan identifies the dominant cost.
- [ ] The hypothesis and expected impact were written before the change.
- [ ] The fix is the smallest change that addresses the measured hotspot.
- [ ] Correctness tests pass after the change.
- [ ] The same benchmark was re-run multiple times and results include variance.
- [ ] Before and after numbers plus tradeoffs are reported; unhelpful changes were reverted.

## Example

Report: `GET /reports/monthly` takes 1.3 s at p95 and times out in the dashboard.

```text
Baseline (20 runs, 50,000 orders, same dataset):
  p50 = 1180 ms, p95 = 1320 ms, SQL queries/request = 412
Profile (cProfile + query log):
  71% of wall time in order_loader: one SELECT per order -> N+1
Change (one commit):
  fetch orders and items in two batched queries, group items in a dict
After (same 20-run harness, same data):
  p50 = 142 ms, p95 = 181 ms, SQL queries/request = 3
Correctness: all 14 report tests pass, totals identical to baseline fixture
```

The cache was never added. The measured hotspot was query count, and the report now includes absolute numbers, query counts, and the exact command used for both runs.
