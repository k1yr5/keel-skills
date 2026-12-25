---
name: read-before-write
description: "Read the real implementation, callers, and tests before editing any line. Load at the start of tasks touching existing or unfamiliar code so you never patch from filenames or memory."
when_to_use: "When modifying a repository you have not fully read in this session, adding behavior to an existing function, or changing a symbol whose name looks self-explanatory."
tags: [reading, codebase, discovery, discipline]
version: 1.0.0
---

# Read Before Write

Filenames are marketing. Tests are requirements. The code is the only source of truth, and in this session you have not read it yet.

## The Rule

Do not edit code you have not read in this session. Read the whole relevant file, search every caller of anything you will change, and check the tests before forming a plan. Names, stale docs, and memories of a similar repository are not evidence.

## Procedure

1. Locate the entry point with search instead of guessing. Start from the route, command, component, or test name in the request.
2. Read the entire file that owns the behavior, not only the lines around the requested change. Note its inputs, outputs, side effects, error handling, and invariants.
3. Search for all usages of every symbol you intend to change, including tests, templates, configuration, scripts, and dynamic references such as `getattr` or string-based registries.
4. Read the tests that cover the area. Treat assertions and fixtures as encoded requirements, even when the implementation looks wrong.
5. Check generated or vendored status before editing. If a file is produced by a tool, find the source and change that instead.
6. Summarize the facts you verified and the assumptions still open. Resolve open assumptions by reading more; only edit once none can change the design.
7. Match local conventions for naming, error handling, and structure. If you must break a convention, state why.

## Anti-patterns

- Patching a line based on a single search result without opening the surrounding function.
- Assuming a function is pure, synchronous, cached, or idempotent because its name suggests so.
- Adding a duplicate helper because you did not search for an existing one under a different name.
- Reconstructing an API signature from memory instead of opening the definition.
- Ignoring an existing test because it "looks outdated" rather than understanding what it protects.
- Editing a generated file, lockfile, or vendored directory directly.
- Declaring a symbol unused without checking every caller and reference format.

## Checklist

- [ ] I read the complete owning file, not just a snippet.
- [ ] I searched every call site of every symbol I plan to change.
- [ ] I read the relevant tests, fixtures, and configuration.
- [ ] I confirmed whether the target file is generated or vendored.
- [ ] I wrote down invariants and resolved uncertainties before editing.
- [ ] My change matches the local conventions I observed.
- [ ] I can explain what the existing code does without looking at my notes.

## Example

Task: "Add pagination to `fetch_orders`." Without reading, an agent adds `page=1` and `per_page=50` arguments, then is surprised when results repeat.

Reading `client.py` reveals that `fetch_orders` returns a generator, the HTTP client already follows `next_cursor` links automatically, and `fetch_orders` stops early only because of its own `limit` check. The tests confirm that callers rely on lazy iteration.

```python
# guessed without reading: wrong layer, duplicates results
def fetch_orders(conn, page=1, per_page=50): ...

# actual fix after reading: let the existing cursor loop continue
def fetch_orders(conn, limit: int | None = None):
    for order in conn.get("/orders"):  # client follows next_cursor
        if limit is not None and seen >= limit:
            break
        yield order
```

The correct change was five lines in the function that already owned iteration. Reading found it; guessing did not.
