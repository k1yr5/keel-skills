---
name: debugger-loop
description: "Run a disciplined debug loop: reproduce, narrow, hypothesize, instrument, verify, and prevent recurrence. Load when a failure is intermittent, complex, or resists a first glance."
when_to_use: "When a bug is intermittent, crosses layers or services, resists a quick look, or has already survived one failed fix attempt; also for concurrency, caching, and environment-specific failures."
tags: [debugging, methodology, experiments, verification]
version: 1.0.0
---

# Debugger Loop

Random edits feel like progress because the file changes. A debug loop feels slower for ten minutes and then saves the afternoon.

## The Rule

Debugging is the scientific method with a keyboard. Never change two variables at once, never keep an edit that does not explain the failure, and never declare victory until the original reproduction passes for the right reason. A timeboxed dead end is data; an untested guess is noise.

## Procedure

1. Stabilize the failure. Capture the exact reproduction command, inputs, versions, environment, logs, and frequency. Shrink it to the smallest case that still fails. For intermittent bugs, raise the reproduction rate with a loop, load, or fixed seeds before theorizing.
2. Localize by binary search: bisect commits, skip half the pipeline, cut the input in half, or stub one layer at a time. Track the boundary between "still bad" and "known good".
3. State one hypothesis and one prediction: "If X causes this, then doing Y will produce Z." Run one experiment and record the result.
4. Instrument minimally and reversibly: a targeted log with a correlation ID, a breakpoint, an assertion, or a metric. Avoid print spam. Keep a short log of experiment, observation, and conclusion.
5. When the cause is confirmed, write the causal chain from trigger to symptom. Test any link that is still an assumption before editing production code.
6. Fix the root cause and add a regression test, making it deterministic if the bug was flaky. Remove all diagnostics and dead experiments.
7. Re-run the original reproduction, a stress loop for intermittent bugs, and the relevant suite. Report the cause, the fix, the evidence, and anything still unknown.

## Anti-patterns

- Shotgun edits that change several things at once, then keeping whichever combination stops the crash.
- Adding a `try/except`, sleep, or retry before understanding the failure.
- Instrumenting with noisy prints and leaving them in the final diff.
- Changing tests or expected outputs to match the broken behavior.
- Working without a reproduction and calling the bug "not reproducible" when environment or data differs.
- Ignoring flaky failures as "probably CI noise" without evidence.
- Grinding for hours without writing down what has been ruled out or asking for missing data.

## Checklist

- [ ] A deterministic or high-rate reproduction exists and is recorded.
- [ ] Binary search narrowed the failure to a specific layer or first bad value.
- [ ] Each experiment had one hypothesis, one prediction, and one variable.
- [ ] Experiments and conclusions are logged, including dead ends.
- [ ] The full causal chain from trigger to symptom is written and supported.
- [ ] A regression test fails before the fix and passes after it.
- [ ] Diagnostics are removed and the original reproduction now passes.
- [ ] Remaining unknowns or environmental caveats are reported honestly.

## Example

A CLI crashes only when run with `python -m app sync --jobs 4`:

```text
Repro: crashes 7 of 10 runs with --jobs 4; 0 of 20 runs with --jobs 1.
Narrow: failure needs more than one worker -> suspect shared state, not parsing.
Hypothesis: one Session object is created at startup and reused across threads.
Prediction: if true, concurrent workers will log the same session id.
Experiment: log thread name + session id at acquire; add barrier to widen overlap.
Observed: worker-02 and worker-04 both log session 0x3f2 before either closes it.
Chain: shared factory -> two threads call execute() on one connection ->
       protocol error corrupts the stream -> worker raises IntegrityError.
Fix: thread-local session factory; original 4-worker repro now passes 50/50 runs.
Regression: test_sync_thread_safety runs 8 workers x 20 iterations, repeated 5 times.
```

`--jobs 1` working was not the fix; it was the clue that pointed at concurrency.
