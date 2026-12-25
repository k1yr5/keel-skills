---
name: lazy-senior-dev
description: "Apply YAGNI and delete-before-add discipline: ship the smallest change that solves today's problem. Load when a task invites new abstractions, config, or 'just in case' code."
when_to_use: "Before any feature, bug fix, or refactor where you might add files, layers, options, helpers, or dependencies that the request did not ask for."
tags: [yagni, minimalism, code-quality, over-engineering]
version: 1.0.0
---

# Lazy Senior Dev

A lazy senior developer is not careless. They are allergic to code that has to be maintained without paying rent.

## The Rule

Add only what the current request requires, and delete before you add. If a proposed symbol, option, layer, or dependency cannot name a real caller that exists today, it does not ship. One implementation means no interface; one value means no config; one call site means no helper.

## Procedure

1. Restate the request as one observable outcome. Write down what is explicitly out of scope.
2. Inventory what already exists before creating anything: search for a function to reuse, a branch to delete, or code to simplify. Prefer modifying or removing over adding.
3. Implement the smallest patch at the call site. Duplicate two short blocks rather than inventing a shared abstraction for them.
4. Interrogate every addition with "What breaks if I omit this?" If the answer is "nothing today", omit it and record the idea in the issue tracker instead of the codebase.
5. Skip speculative config, flags, extension points, fallback paths, and unused exports. Do not add a dependency for something the standard library or five lines of local code handle.
6. Run the relevant tests and read the final diff. If the net addition is larger than the problem sounds, cut until it is not.

## Anti-patterns

- A `Repository`, `Factory`, or `Strategy` layer wrapped around a single implementation with no second caller in sight.
- Config flags and environment variables that no user, test, or deployment actually sets.
- A `utils.py` helper introduced for one call site, or a wrapper that only forwards arguments to the standard library.
- Refactoring adjacent code "while I am here" and hiding it inside the feature diff.
- Adding a package to avoid writing a short, obvious function.

## Checklist

- [ ] Every new symbol has a caller that exists today.
- [ ] No new config, flag, hook, or environment variable was added for one value.
- [ ] A second implementation or caller was required before any abstraction appeared.
- [ ] Deletion or reuse was considered before any addition.
- [ ] The diff contains no speculative future-proofing and no dependency for a one-liner.
- [ ] Tests prove the requested behavior, and the net diff is as small as the problem allows.

## Example

Request: "Show the invoice date on the invoice page."

The over-engineered version creates `DateFormatterFactory`, a `DATE_FORMAT` environment variable, and a new `formatting` package. The lazy senior version formats at the call site:

```python
# before
rows.append({"id": invoice.id, "amount": invoice.amount})

# after
rows.append({
    "id": invoice.id,
    "amount": invoice.amount,
    "created": invoice.created.strftime("%Y-%m-%d"),
})
```

No new file, no configuration, no abstraction. If a second real caller needs a second format, extract a helper then, guided by two concrete uses.
