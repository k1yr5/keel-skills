# Contributing to Keel Skills

Thanks for helping make coding agents less sloppy. Contributions are welcome: sharpen an existing skill, add one that stops a real failure mode, improve the CLI, or report a lint gap.

The bar is simple: **keep it specific, keep it tested, keep it zero-dependency.**

## Ground rules

- **Python 3.10+ standard library only.** No runtime or test dependencies. Use `unittest`, not pytest.
- **One skill, one failure mode.** A skill should be about a single recurring way agents go wrong. If it needs the word "also" three times, split it.
- **No fluff.** Every sentence should change what an agent does on its next edit. Concrete verbs, observable checks, named anti-patterns. Delete throat-clearing.
- **Claims must be checkable.** If you add a number to an example or README, derive it from a command you ran.
- **No secrets or real customer data** in examples. Use realistic but invented names, paths, and values.

## Development setup

No virtual environment or install step is required to develop or test:

```bash
python --version                    # 3.10 or newer
python -m unittest discover -s tests -v
python -m keel lint
python -m keel index --check
python scripts/bench_prompts.py --budget 24k --fail-over
```

`pip install -e .` is optional if you want the `keel` console script while editing.

## Adding a skill

### 1. Scaffold it

```bash
python -m keel new my-skill-name
```

Names are lowercase slugs (`a-z`, `0-9`, single hyphens), 2–64 characters, and must match the directory `skills/<name>/`. Reserved CLI words such as `all`, `new`, and `install` are rejected. The command creates `skills/<name>/SKILL.md` and rebuilds `skills.json`. The scaffold is lint-clean from the start, so passing lint is the floor, not the goal.

### 2. Write the frontmatter

```yaml
---
name: my-skill-name
description: "One or two sharp sentences: what this enforces and when to load it."
when_to_use: "Concrete task types, files, risk signals, or phrases that mean this skill applies."
tags: [category, topic, another-tag]
version: 0.1.0
---
```

| Field | Rules |
| --- | --- |
| `name` | Lowercase slug, 2–64 chars, equals the folder name, unique |
| `description` | Single line, 40–240 chars; the main trigger an agent sees |
| `when_to_use` | Single line, 20–320 chars; concrete situations, not "when relevant" |
| `tags` | Inline list or block list, 1–6 unique lowercase-hyphen slugs |
| `version` | Semantic version string, e.g. `1.0.0` or `0.1.0` |

Only those five keys are allowed. The parser is a deliberately small YAML subset: scalars, quoted strings, inline and block lists, and simple block scalars. It rejects anchors, flow mappings, and ambiguous indentation. Inline `# comments` are stripped; quote values containing `#` followed by a space.

### 3. Fill the five required sections

Headings are exact H2s and must appear in this order:

```markdown
# Title

## The Rule
## Procedure
## Anti-patterns
## Checklist
## Example
```

- **The Rule** (at least 40 characters): one non-negotiable rule. State the behavior it forbids and the behavior it requires.
- **Procedure** (at least 3 steps): numbered `1.`, `2.`, `3.`, ... in sequence with no gaps. Each step is an action an agent can take, not a restatement of the rule.
- **Anti-patterns** (at least 3 bullets): concrete things agents actually do. "Bad code" is not an anti-pattern; a bullet describing a specific bad pattern is.
- **Checklist** (at least 4 items): unchecked `- [ ]` boxes. Each item must be verifiable from the final diff, command output, or artifact.
- **Example**: at least 80 characters. Show a real before/after, a concrete command and its output, or a filled template. Prefer real numbers and exact commands over vague snippets.

Keep each skill compact. Lint warns above **1,200 estimated tokens** and fails above **1,600**. The current pack ranges from 842 to 1,181 tokens. If a skill grows past the warning, cut repetition before cutting the example.

### 4. Index, register, and document

1. Rebuild the index: `python -m keel index` (or `python -m keel lint --fix-index`).
2. Add the skill to the `[tool.setuptools.data-files]` table in `pyproject.toml` so installed wheels include it. `lint` cannot see this table; reviewers should.
3. Add a row to the skills table in `README.md` and update counts if the total changed.
4. Regenerate checked-in examples so CI's drift check stays green:

   ```bash
   python -m keel export --target codex    --output examples/AGENTS.md
   python -m keel export --target claude   --output examples/CLAUDE.md
   python -m keel export --target gemini   --output examples/GEMINI.md
   python -m keel export --target cursor   --output examples/cursor/keel-skills.mdc
   python -m keel export --target opencode --output examples/opencode/AGENTS.md
   ```

5. If token totals changed and you update numbers in `README.md`, copy them from `python -m keel stats` and `python scripts/bench_prompts.py`, never from memory. Test counts in the README badges and architecture tree should match `python -m unittest discover -s tests -v`.

### 5. Verify

```bash
python -m unittest discover -s tests -v
python -m keel lint
python -m keel index --check
python scripts/bench_prompts.py --budget 24k --fail-over
```

If you changed `skills/`, the test `PackQualityTests.test_checked_in_examples_match_cli_export` will fail until the examples are regenerated. That is intentional.

## Changing an existing skill

- Keep the filename, slug, and section structure stable.
- Bump `version` for substantive changes (for example `1.0.0` to `1.1.0`; `2.0.0` if the rule's meaning changes).
- Re-run `python -m keel index` and regenerate examples and any README numbers you touched.
- If you change a rule, show the reason in your pull request: a real failure mode, an ambiguity agents hit, or a lint/bench improvement.

## Lint error codes

| Code | Meaning |
| --- | --- |
| `frontmatter` | Missing, unterminated, or unparsable frontmatter |
| `missing-field`, `unknown-field` | Required field absent or unsupported key present |
| `name-format`, `name-length`, `name-mismatch`, `duplicate-name` | Slug, length, folder, or uniqueness violation |
| `description-length`, `description-format`, `description-type` | Description outside 40–240 chars, multi-line, or not a string |
| `when-to-use-length`, `when-to-use-format`, `when-to-use-type` | `when_to_use` outside 20–320 chars or malformed |
| `tags-type`, `tags-empty`, `tags-count`, `tag-format`, `tag-type`, `tag-duplicate` | Tag list problems |
| `version-type`, `version-format` | Version is not a quoted semver string |
| `missing-section`, `duplicate-section` | Five exact H2 sections are required once each |
| `rule-too-short`, `procedure-numbered`, `procedure-numbering`, `anti-patterns-count`, `checklist-items`, `example-too-short` | Section content shape violations |
| `token-budget` | Warning above 1,200 estimated tokens; error above 1,600 |
| `missing-skill-file`, `unexpected-entry`, `no-skills`, `missing-skills-dir` | Pack layout problems |
| `index-missing`, `index-stale` | `skills.json` missing, invalid, or not matching `skills/` |

Warnings: `section-order`, `extra-section`, `token-budget` (1,201–1,600 tokens). Fix warnings when practical; they do not fail CI, errors do.

## Changing the CLI

- Keep everything in `keel/` standard library only and Python 3.10 compatible (use `from __future__ import annotations`).
- Add or update behavior in a small pure function so it can be unit-tested without a subprocess; wire it in `keel/cli.py`.
- Update tests in `tests/test_keel.py`. New commands or flags should have at least one success test and one failure test.
- If you add a target, update `TARGETS`, `render_skill`, `install_skills`, the README compatibility matrix, and the install tests for every target.
- Preserve printed output contracts where practical: tests and users read the `wrote <path>` lines.

## Pull request checklist

- [ ] The change has one clear intent and is scoped to it.
- [ ] `python -m unittest discover -s tests -v` passes.
- [ ] `python -m keel lint` passes with 0 errors (0 warnings preferred).
- [ ] `python -m keel index --check` passes.
- [ ] `python scripts/bench_prompts.py --budget 24k --fail-over` passes, or budget changes are explained.
- [ ] New or changed skills are added to `pyproject.toml` data files and the README table.
- [ ] Checked-in examples are regenerated, and any README metrics match real command output.
- [ ] No new dependencies, generated junk, secrets, or unrelated formatting are included.

## Commit style

Use imperative subjects, 72 characters or fewer, with a short body explaining why when it is not obvious. Separate a skill's content change from CLI or tooling changes when they can stand alone. See `skills/commit-hygiene/SKILL.md` for the long version.

## Reporting issues

Open an issue with the command you ran, what you expected, what happened, and your Python version and OS. For a skill quality problem, describe the agent behavior the skill failed to stop; a concrete bad diff or transcript snippet is more useful than a general complaint. For security issues in the CLI or bundled data, avoid posting exploit details publicly until a fix is available.

## License

By contributing, you agree that your contributions are licensed under the MIT License in [LICENSE](LICENSE).
