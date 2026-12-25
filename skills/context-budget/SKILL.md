---
name: context-budget
description: "Spend the context window deliberately: load only what the task needs, write durable notes, and compact before quality drops. Load for long tasks, large repos, or multi-file changes."
when_to_use: "At the start of long or multi-file work, when exploring a large repository, when tool output is huge, or when the conversation is approaching auto-compaction."
tags: [context, tokens, long-tasks, notes]
version: 1.0.0
---

# Context Budget

A coding agent does not get tired; its context gets crowded. Quality falls when the signal-to-noise ratio does, and compaction is not a reset button.

## The Rule

Context is a working set, not a landfill. Every token loaded must help the current step, and anything worth remembering beyond the next few actions belongs in a durable file, not in the chat scroll. Load a skill or document when its trigger fires, never just in case.

## Procedure

1. Write a three-line anchor before exploring: the goal, the definition of done, and the constraints. Keep it visible or save it in a scratch note.
2. Locate before reading. Search for symbols, strings, and call sites, then read targeted line ranges. Avoid loading vendored code, generated files, lockfiles, minified bundles, binaries, and whole log files.
3. For any task longer than a few tool calls, keep a scratch file with verified facts, file paths and line numbers, decisions, commands run, and open questions. Chat history is volatile; the file is not.
4. Batch independent searches and reads. Extract the one error or signature you need from large output and discard the rest instead of re-pasting it.
5. At phase boundaries, write a checkpoint: goal, what is now known, what changed, what is next. Drop dead ends and obsolete hypotheses instead of carrying them forward.
6. If compaction or summarization occurs, re-read the files you will edit and re-run any check whose result you rely on. Treat remembered line numbers and plans as stale until verified.
7. When every search rediscovers the same facts or notes contradict the code, stop and restart with a tight summary rather than pushing through.

## Anti-patterns

- Dumping a 5,000-line file into context "to understand the codebase".
- Reading the same file five times because notes were never written down.
- Keeping a 2,000-line passing test log after extracting the one failure.
- Loading all twenty skills or every available tool description when one trigger matches.
- Continuing after compaction with an old plan and stale line numbers.
- Asking the model to remember a list of files or IDs from twenty turns ago.
- Pasting whole repository trees, lockfiles, or base64 blobs into the conversation.

## Checklist

- [ ] The goal and definition of done are written in a short anchor.
- [ ] Files were located by search and read in targeted ranges.
- [ ] A scratch note holds facts, paths, decisions, and open questions for long work.
- [ ] No vendored, generated, or huge output was loaded without filtering.
- [ ] Raw tool output was summarized and discarded once used.
- [ ] A checkpoint was written at each phase boundary.
- [ ] After any compaction, edited files and relied-upon checks were re-verified.

## Example

Debugging a failing checkout with a 20,000-line application log and a 50,000-line test log:

```bash
# wasteful: both whole files enter context, plus eight unrelated modules
cat app.log test-output.log
sed -n '1,4000p' src/checkout.py

# budgeted: find the signal first, then read the owning code
rg -n "ERROR|Traceback" app.log | tail -n 20
rg -n "FAILED|AssertionError" test-output.log | tail -n 20
sed -n '60,120p' src/checkout.py
```

Then persist what matters before the next step:

```markdown
# notes.md
Goal: checkout retry must not 500
Facts: app.log:18422 KeyError 'cart_id'; checkout.py:88 reads cart["cart_id"]
Hypothesis: retry handler rebuilds the cart dict without cart_id
Next: read retry_handler.py:30-90, add failing test, checkpoint
```

If the session compacts here, the next step is obvious and does not depend on remembering earlier scroll.
