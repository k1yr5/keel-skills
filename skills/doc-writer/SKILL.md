---
name: doc-writer
description: "Write docs a busy developer can use: task-oriented, accurate to the code, runnable examples, and honest about limits. Load when editing README, guides, API docs, docstrings, or changelogs."
when_to_use: "When writing or updating a README, quickstart, how-to guide, API reference, docstring, error message, changelog, or launch post that describes how software behaves."
tags: [docs, writing, readme, examples]
version: 1.0.0
---

# Doc Writer

Documentation is not a transcript of what the author knows. It is a path from a reader's problem to a working result, and every broken step on that path costs a user.

## The Rule

Docs are product surface, not decoration. Every command must run, every example must match the current interface, and every page must answer: what is this, who is it for, how do I use it, and what can go wrong? If code and docs disagree, fix the docs in the same change or mark the behavior unverified.

## Procedure

1. Identify the reader, their goal, and where they will read: README, quickstart, how-to, reference, error message, or changelog. Write for their next action, not for completeness.
2. Verify behavior yourself by running commands or reading the implementation. Never document from memory, a sibling project, or a roadmap item.
3. Lead with the outcome and the shortest complete example. Put prerequisites before commands and make every command copy-pasteable.
4. Organize by task, with descriptive headings and one idea per paragraph. Use tables for lookup, short lists for steps, and links for depth. Define jargon on first use.
5. Document failure modes, limits, compatibility, and security notes where they affect a reader's decision. Say explicitly what is not supported.
6. Update docs in the same change as the behavior. Search for old flags, paths, names, and outputs; check links, code fences, and example results.
7. Follow the quickstart from a clean state when feasible. Record anything you could not verify instead of implying it was tested.

## Anti-patterns

- A README that lists features but has no runnable quickstart or install step.
- Documenting planned or imagined behavior as if it already ships.
- Stale commands, flags, paths, or sample output that contradict the current tool.
- Walls of prose with no headings, or vague instructions like "configure it as needed".
- Words like "simply", "just", or "obviously" in front of a hard step.
- Placeholder links, "coming soon", or screenshots that no longer match the UI.
- Docstrings that only restate the signature, like `"""Return the user."""` on `get_user()`.

## Checklist

- [ ] The reader, their goal, and the document's purpose are clear in the first screen.
- [ ] Every command was actually run and its output matches.
- [ ] The main example is copy-pasteable, with prerequisites stated first.
- [ ] The content describes current behavior, not the roadmap.
- [ ] Limits, failure modes, and compatibility notes are covered where relevant.
- [ ] Links, code fences, paths, and flag names are checked.
- [ ] Docs, examples, and changelog changed in the same commit as the code.

## Example

Weak configuration section:

````markdown
## Configuration
Keel supports various options. Configure it as needed for your environment.
````

Useful section for the same feature:

````markdown
## Install the skills for Cursor

Run this from a clone of the repository (Python 3.10+, no dependencies):

```bash
python -m keel install all --target cursor --dest ~/my-app
```

This writes 20 `.mdc` rule files under `~/my-app/.cursor/rules/`. Existing
files with the same names are overwritten. `--dest` defaults to the current
directory. To install one skill, pass its name instead of `all`.

If you need a single always-on rule instead, export the bundle:

```bash
python -m keel export --target cursor \
  --output ~/my-app/.cursor/rules/keel-skills.mdc
```
````

The second version names the outcome, gives two verified commands, states where files land, and explains overwrite and defaults. A reader can act without opening the source.
