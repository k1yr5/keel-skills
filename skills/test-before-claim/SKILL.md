---
name: test-before-claim
description: "Never claim fixed, passing, or done without running the check that proves it and reporting exact output. Load before declaring work complete or summarizing verification."
when_to_use: "Before writing a final summary, saying tests pass, marking a task done, handing work to a reviewer, or claiming a bug is fixed."
tags: [verification, tests, honesty, reporting]
version: 1.0.0
---

# Test Before Claim

"Should pass now" is a guess wearing a completion badge. Users cannot see your confidence; they can only rerun your claims.

## The Rule

A statement about code has the status of a guess until a command run in this session proves it. Run checks after the final edit, read the exit code and full output, and report exactly what ran, what passed, and what did not run. Never fabricate, extrapolate, or round up a result.

## Procedure

1. Before writing your final message, list every claim you intend to make: it compiles, tests pass, the bug is fixed, the command exits cleanly, the page renders, the lint is clean.
2. Choose the cheapest direct check for each claim. Prefer a single automated test over an end-to-end run, and an end-to-end run over manual reasoning.
3. Run each command after your last code or configuration edit. Do not reuse output from before the final change.
4. Read the complete output and the exit code. Check that the expected tests actually ran and were not skipped, deselected, or silently filtered.
5. For a bug fix, confirm the regression test fails without the fix when feasible, so you know it tests the bug and not just the weather.
6. If a check cannot run in this environment, say so plainly and name exactly which part is unverified. Never simulate an output or present an old run as current.
7. Summarize with the command and its observed result. Keep "verified" and "not verified" visibly separate.

## Anti-patterns

- "Done. Tests should pass now." with no test command executed after the last edit.
- Running the suite before a final tweak and reporting the earlier green result.
- Piping a failing command through `|| true`, `head`, or a filter that hides its exit status.
- Reporting one failing test as "probably unrelated" without showing its output or checking.
- Claiming manual verification without naming what was checked and what happened.
- Asking the user to test something you could have run yourself.
- Describing skipped or unavailable tests as passing because the code "obviously works".

## Checklist

- [ ] Every verification command ran after the final edit.
- [ ] I saw each exit code and read the complete output.
- [ ] I confirmed the tests I cite actually ran and were not skipped.
- [ ] The bug fix has a regression test, and I know it fails without the fix.
- [ ] Unrun, skipped, or blocked checks are named explicitly.
- [ ] My summary pairs each claim with its command and observed result.
- [ ] No phrase like "should pass", "probably fine", or "tested mentally" appears.

## Example

Weak final message:

```text
Done! The parser fix should work and tests should pass now.
```

Verifiable final message:

```text
Fixed the quoted-comma bug in keel/frontmatter.py: split values on commas
only outside quotes, including single-quoted strings.

Verified (after final edit):
- `python -m unittest discover -s tests -v` -> Ran 28 tests, OK
- `python scripts/bench_prompts.py --budget 24k --fail-over` -> exit 0, all scenarios FITS

Not run:
- Windows console rendering in a real terminal (no interactive terminal here)
```

The second message is longer because it is checkable. If the suite had failed, that would appear first, with the failing test name.
