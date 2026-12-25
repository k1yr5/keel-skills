---
name: refactor-without-breaking
description: "Change structure while preserving behavior: lock behavior with tests, move in small verified steps, and separate refactoring from feature work. Load before renaming, extracting, moving modules, or restructuring code."
when_to_use: "Before renaming symbols, extracting functions, moving modules, introducing parameter objects, or cleaning up code, especially when test coverage in the area is thin or the code is shared."
tags: [refactoring, tests, behavior, safety]
version: 1.0.0
---

# Refactor Without Breaking

A refactor that changes behavior is not a refactor. It is a feature or a bug fix hiding inside a structural change, where nobody thinks to look for it.

## The Rule

Refactoring means observable behavior is unchanged. If behavior changes, that is a bug fix or feature and belongs in a separate change. Tests are the safety net; when coverage is thin, add characterization tests that pin current behavior before moving anything.

## Procedure

1. Define the scope and the behavior that must not change: return values, error types and messages, side-effect order, output formatting, public API, and performance characteristics that callers rely on.
2. Establish the safety net. Run the existing tests and record the baseline. Add characterization tests for untested behavior around the target, including edge cases, before editing production code.
3. Choose one named, mechanical refactor at a time: rename, extract function, inline variable, move module, introduce parameter object, or replace conditional with polymorphism only where it pays.
4. Apply the smallest step, then compile and run the relevant tests. Keep each step green before starting the next one.
5. Update every reference with search or tooling: callers, tests, docs, templates, config, dynamic imports, and serialized names. Do not leave aliases unless compatibility requires them.
6. Keep formatting, renames, and logic edits in separate steps or commits so a diff can be read mechanically. If a public API changes, add the compatibility or deprecation layer as its own step.
7. Run the full relevant suite at the end. Compare the final diff and confirm no feature or bug fix slipped in; split it out if one did.

## Anti-patterns

- Calling a rewrite a "refactor" while quietly fixing bugs, changing output order, or altering error handling.
- Starting a large restructuring with no tests and no characterization of current behavior.
- Editing tests to match new behavior when the task was supposed to preserve behavior.
- One giant step that renames, moves, and edits logic in the same diff.
- Renaming a public symbol or module without searching dynamic imports, templates, config, and docs.
- Deleting "dead" code without checking runtime references and feature flags.
- Reordering side effects while extracting a function, changing when I/O or errors happen.

## Checklist

- [ ] The scope and invariants that must stay identical are written down.
- [ ] The existing test suite passed before any refactor edit.
- [ ] Characterization tests cover the touched behavior that lacked tests.
- [ ] Each step is one mechanical refactor and keeps tests green.
- [ ] Every reference to moved or renamed symbols was updated.
- [ ] No feature, bug fix, or unrelated formatting is mixed into the refactor.
- [ ] Public behavior is preserved, or an explicit compatibility step exists.

## Example

`checkout()` is an 80-line function mixing pricing, tax, and persistence. The goal is to extract tax calculation without changing behavior.

Step 1, tests only, separate commit: add characterization tests for rounding, discounts, tax-exempt items, and the order of validation errors. Run them; they pass against current code.

Step 2, refactor only, no behavior change:

```python
# before (inside checkout)
tax = 0
for item in items:
    if not item.tax_exempt:
        tax += round(item.subtotal * region.rate)
total = subtotal - discount + tax

# after: extracted verbatim, same order, same rounding
def calculate_tax(items, region):
    tax = 0
    for item in items:
        if not item.tax_exempt:
            tax += round(item.subtotal * region.rate)
    return tax

tax = calculate_tax(items, region)
total = subtotal - discount + tax
```

Run the characterization tests: still green. Only now, in a separate commit, fix the rounding bug the tests exposed and update the expected value with the fix's test. Reviewers can trust the refactor because nothing else moved with it.
