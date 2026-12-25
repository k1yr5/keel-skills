---
name: perf-budget
description: Set measurable latency, bundle-size, query, and memory budgets, measure with realistic load, and gate regressions in CI before optimizing.
when_to_use: Designing a feature with performance risk, reviewing a hot path, adding a dependency to the client bundle, or setting up performance regression gates for release.
tags: [performance, benchmarking, web-vitals, profiling, ci]
version: "0.1.0"
---

# Performance Budget

Performance is a feature with a number attached; without one checked in CI, it regresses one pull request at a time.

## The Rule

Measure before optimizing, state the budget as a number, and verify with a benchmark or load test that resembles production. Optimize the measured bottleneck, never a guess and never at the cost of correctness.

## Procedure

1. Write the budget before the code, with percentiles and conditions: LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 at p75 on mid-tier mobile; initial JS ≤ 170 KB gzipped; API p95 latency per endpoint; query count per request; memory per worker.
2. Measure a baseline on production-like data and hardware with warmup, at least 10 runs, percentiles (p50, p95, p99), throughput, and error rate. Never trust one cold `time` output.
3. Profile before editing: flame graph, sampling profiler, query plan (`EXPLAIN ANALYZE`), network waterfall, or heap snapshot. Rank by total time or bytes, not by how clever the optimization sounds.
4. Fix the biggest measured cost first: N+1 queries (batch or join, verify query count), a missing index (confirm the plan uses it), serialization in a loop, unbounded concurrency, unused payload fields, main-thread blocking.
5. Bound everything: pagination on every list endpoint, limits on batch inputs, caches with explicit size, TTL, and invalidation, streaming for large responses, timeouts on external calls.
6. Re-measure after each change with the same harness and report the delta with variance. Revert optimizations that do not move the number or add complexity.
7. Put the budget in CI: Lighthouse CI budgets, `size-limit`, `pytest-benchmark` or `k6` thresholds, or a query-count assertion in tests. Fail on regressions beyond a stated tolerance, such as 10%.
8. Recheck the budget when data volume, traffic, or dependencies change; an unvisited budget is folklore.

## Anti-patterns

- Micro-optimizing (`for` versus `forEach`) while an endpoint runs 200 queries per request.
- `SELECT *` plus serializing whole ORM objects to clients that need three fields.
- Loading a 600 KB charting library on first paint for a dashboard behind a login.
- Reporting only average latency, which hides the p99 users who actually churn.
- Adding a cache with no invalidation plan and calling a correctness bug "fast".

## Checklist

- [ ] Budget numbers with percentiles and conditions are written in the pull request.
- [ ] Baseline and after numbers come from the same harness and data size.
- [ ] A profiler, query plan, or bundle analyzer identified the bottleneck.
- [ ] Query count per request is bounded, no N+1, and list endpoints paginate.
- [ ] Caches have a size limit, TTL, and invalidation path.
- [ ] CI fails when the budget regresses beyond tolerance.

## Example

Gate it in CI with Lighthouse CI assertions:

```json
{
  "ci": {
    "collect": { "url": ["http://localhost:4173/"], "numberOfRuns": 5 },
    "assert": {
      "assertions": {
        "largest-contentful-paint": ["error", { "maxNumericValue": 2500 }],
        "total-byte-weight": ["error", { "maxNumericValue": 300000 }]
      }
    }
  }
}
```
