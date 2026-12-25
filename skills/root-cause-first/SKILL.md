---
name: root-cause-first
description: "Trace every bug to a verified root cause before editing. Load when debugging a failure, flaky test, regression, or unexplained output so you fix the cause, not the symptom."
when_to_use: "When something is broken, throwing, returning wrong data, or failing intermittently, especially if a quick guard, retry, sleep, or try/except looks tempting."
tags: [debugging, root-cause, bugs, reliability]
version: 1.0.0
---

# Root Cause First

A symptom patch buys quiet, not correctness. The error will return through the same hole wearing a different stack trace.

## The Rule

No fix without a causal chain. Reproduce the failure, trace it to the first wrong value or state, and prove why that state occurred before changing production code. A change that only hides the error is a second bug borrowed against the first.

## Procedure

1. Reproduce the failure with the smallest command, input, or test that still shows it. Capture the exact expected and actual result, including environment details that matter.
2. Read the full stack trace and the code around every frame you own. Identify the earliest point where reality diverges from the intended contract; later failures are consequences, not causes.
3. Write one falsifiable hypothesis in the form "X happens because Y is Z" and predict what you should observe if it is true. Test it with a targeted log, breakpoint, or assertion before editing.
4. Explain the complete chain: what triggered the bad state, why nothing caught it earlier, and why the symptom appears where it does. If you cannot finish that sentence, keep tracing.
5. Search for other paths that share the same cause, including sibling handlers, callers, and tests.
6. Fix the cause at its source. Add a regression test that fails on the old behavior and passes on the new one.
7. Re-run the original reproduction, the full relevant suite, and the new test. Remove every temporary log and debug hook.

## Anti-patterns

- Wrapping the failing call in `try/except` and returning a default so the error disappears.
- Adding a retry loop, a `sleep`, or a wider timeout to mask a race or a leaked resource.
- Loosening or deleting an assertion so the test matches the buggy output.
- Editing only the line named in the traceback without reading its callers and callees.
- Declaring a fix without predicting its effect or reproducing the original failure afterward.
- Spraying defensive `None` checks everywhere instead of finding why the value was missing.

## Checklist

- [ ] The failure was reproduced before any code changed, with exact output recorded.
- [ ] The causal chain is written in one or two sentences with evidence for each link.
- [ ] The leading hypothesis was tested before editing.
- [ ] The fix lands at the first faulty state, not at the visible crash site.
- [ ] A regression test fails on the previous code and passes on the fix.
- [ ] The original reproduction and the relevant test suite pass.
- [ ] Temporary diagnostics and overly broad guards were removed.

## Example

`test_export` fails only when it runs after `test_archive`. The symptom patch adds `await asyncio.sleep(2)` and passes by luck.

The root-cause path instead finds that `archive` leaves a module-level `TENANT` variable set to the previous tenant, and `export` reads it. The chain is: test order changes shared state, `export` trusts ambient state, the wrong tenant has no rows, and the assertion fails. The fix resets the fixture and makes tenant a parameter:

```python
# before: hidden global shared across tests
TENANT = "default"

# after: explicit input, isolated per call
def export_rows(tenant: str) -> list[Row]: ...

# regression test
def test_export_ignores_previous_tenant(): ...
```

The sleep was never part of the fix.
