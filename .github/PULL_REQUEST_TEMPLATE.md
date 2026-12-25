# Pull Request

## Summary

<!-- What does this change and why? One short paragraph a reviewer can read first. -->

## Type of change

- [ ] Bug fix in the `keel` CLI, installer, linter, or exporter
- [ ] New or changed core skill under `skills/`
- [ ] New or changed community skill under `community-skills/`
- [ ] Documentation, examples, or contributor files
- [ ] Tests, CI, or packaging
- [ ] Refactor with no behavior change

## Related issues

<!-- "Closes #123" or "Relates to #456". Write "none" if there is no issue. -->

## What changed

<!-- Bullet the important edits. For skill changes, name the rule or step that changed and why the old text was wrong or incomplete. -->

## How I verified it

<!-- Paste commands you ran and what they reported. Examples:
- python -m unittest discover -s tests -v
- python -m keel lint
- python -m keel index --check
- keel install <skill> --target claude --dest <temp dir> --dry-run
Do not paste secrets or private paths. -->

## Skill checks (only if this PR adds or edits a SKILL.md)

- [ ] I ran the linter against this skill; frontmatter, section order, counts, and token estimate match the rules.
- [ ] `description` is one line of 40 to 240 characters and `when_to_use` is one line of 20 to 320 characters; they say different things.
- [ ] The file is 350 to 600 words and stays under 900 estimated tokens.
- [ ] `The Rule` is observable from a diff or command output, and every anti-pattern names its replacement.
- [ ] `Procedure` steps are numbered from 1 with no gaps and end with verification.
- [ ] `Example` is real, minimal code, not pseudocode.
- [ ] A community skill lives at `community-skills/<name>/SKILL.md`, uses `version: "0.1.0"`, and changes no other file than a new row in `community-skills/README.md`.
- [ ] A core skill change updates `skills.json` with `keel index` and keeps the pinned version rules in mind.
- [ ] I tested the skill in at least one agent (name which in "How I verified it") or explained why that was not possible.

## Prompt-injection and safety review (community skills)

- [ ] The diff contains no invisible or zero-width characters, bidirectional overrides, HTML comments, encoded blobs, or instructions hidden from human readers.
- [ ] The skill never asks an agent to read or transmit secrets, contact external URLs, install packages, run remote scripts, disable safety checks, skip verification, hide actions, or change its own configuration.
- [ ] Example commands are local, illustrative, and safe to run.
- [ ] I have read the full text of every added or changed skill file, not only the diff summary.

## Checklist

- [ ] My change is focused; unrelated edits are in separate pull requests.
- [ ] New or changed CLI behavior has tests, and existing tests still pass.
- [ ] I regenerated any checked-in exports or indexes affected by this change (`examples/`, `skills.json`).
- [ ] Documentation that describes the changed behavior is updated.
- [ ] I added a note under the right heading in `CHANGELOG.md` when this is user-visible.
- [ ] I agree to follow the [Code of Conduct](../CODE_OF_CONDUCT.md).

## Breaking changes

<!-- Describe any breaking change and the migration path, or write "none". -->
