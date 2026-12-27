# Changelog

All notable changes to keel-skills are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

A release versions the pack, the `keel` CLI, and `skills.json` together. Each
skill also carries its own `version` in frontmatter, bumped when that skill's
rule, procedure, or examples change.

## [Unreleased]

### Fixed

- Tables (`keel list`, `keel stats`, `scripts/bench_prompts.py`) now pad cells by
  terminal column width instead of character count. Descriptions or names with CJK
  text, fullwidth forms, emoji or combining marks pushed the later columns out of
  line; `keel/table.py` gains `display_width()` (wide/fullwidth characters and wide
  emoji count as two columns, combining marks and format characters as zero) and
  ASCII output is unchanged.
- Exported bundles now recognise ATX headings the way CommonMark does: up to
  three leading spaces and a space or tab after the hashes. A skill body that
  starts with `#\tTitle` kept its heading as a stray H2 in the bundle, and
  indented headings such as ` ## Sub` were not demoted. The first H1 is still
  dropped, indented headings are demoted in place, and four-space indented
  code lines stay untouched.
- Double-quoted frontmatter scalars now decode YAML escapes instead of JSON's:
  `\x60`, `\e`, `\ `, `\N`, `\L`, `\_`, `\P`, `\U0001F600` and raw tabs are
  accepted like PyYAML does, while unknown escapes, control characters and lone
  surrogate escapes such as `\uD800` are rejected with a clear error instead of
  passing through `json.loads`.
- Block scalars (`|` / `>`) no longer reject tab characters that sit after the block's
  indentation. A tab there is content in YAML (`  \tfoo` under two-space indentation is
  `\tfoo`), and that content is now kept instead of raising "tabs cannot be used for
  indentation". Tabs used for indentation (before a list dash, a comment, or the first line of
  a block scalar) are still rejected.
- Literal and folded block scalars (`|` / `>`) now keep the extra spaces of a
  whitespace-only line that is indented deeper than the block's content indent.
  YAML treats such a line as content (`a\n  \nb`), while the parser used to
  drop it to an empty line.
- Block scalars (`|` and `>`) take their indentation from the first non-empty
  content line, as YAML does. A later line indented less than that (for
  example a comment at one space under content at two) used to be folded into
  the value and lower the shared indent, adding spaces to every line; it now
  ends the scalar. A less-indented non-comment line is rejected instead of
  being silently absorbed.
- Frontmatter block lists whose items sit at column 0 (`tags:` followed by
  `- a` on the next line, the form PyYAML writes by default) now parse. They
  used to fail with `expected 'key: value', got '- a'`.
- Exported bundles (`keel export`) no longer collapse blank lines inside fenced
  code blocks. Runs of blank lines are still compacted in prose, and the
  checked-in example exports are unchanged.
- Folded block scalars (`key: >`) now follow YAML's folding rules. A blank
  line between paragraphs becomes a single newline instead of two, and lines
  indented deeper than the block keep the line breaks around them instead of
  being joined with spaces.

### Added

- `keel show <skill> --json` prints one skill as a JSON object: the same fields
  as `keel list --json` (`name`, `version`, `description`, `when_to_use`,
  `tags`, `tokens`, `path`) plus `content`, the rendered SKILL.md text.

## [0.1.0] - 2026-12-25

First public release: a curated pack of guardrail skills for coding agents, a
zero-dependency Python CLI that installs, lints, bundles, and measures them,
and an opt-in shelf of community skills.

### Added

**Core skill pack (20 skills under `skills/`)**

- `api-contract-guard`, `code-review-checklist`, `commit-hygiene`,
  `context-budget`, `debugger-loop`, `dependency-skeptic`, `doc-writer`,
  `error-handling-real`, `lazy-senior-dev`, `migration-safe`, `minimal-diff`,
  `no-unrequested-abstraction`, `perf-profile-first`, `plan-then-build`,
  `read-before-write`, `refactor-without-breaking`, `root-cause-first`,
  `security-review`, `ship-checklist`, and `test-before-claim`.
- Every skill uses the five-field frontmatter (`name`, `description`,
  `when_to_use`, `tags`, `version`) and the required sections `The Rule`,
  numbered `Procedure`, `Anti-patterns`, `Checklist`, and `Example`.

**`keel` CLI (Python 3.10+, standard library only)**

- `keel list [--tag TAG] [--json]` and `keel show SKILL` to browse the catalog.
- `keel install SKILL...|all --target TARGET [--dest DIR] [--path DIR] [--dry-run]`
  with six targets: Claude Code (`.claude/skills/<name>/SKILL.md`), Codex
  (`.agents/skills/<name>/SKILL.md`), OpenCode (`.opencode/skills/<name>/SKILL.md`),
  Cursor (`.cursor/rules/<name>.mdc` with adapted frontmatter), Gemini CLI
  (`.gemini/skills/<name>/SKILL.md`), and a custom `path` target.
- `keel export --target TARGET [-o FILE|DIR]` to bundle the whole pack into one
  `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, or Cursor `.mdc` instruction file.
- `keel lint [--json] [--fix-index] [--no-index]`: validates the frontmatter
  YAML subset, names, description and `when_to_use` lengths, tags, semver
  strings, section order and minimums, duplicate names, and `skills.json`
  freshness; reports estimated tokens per skill.
- `keel index [--check]` to generate or verify `skills.json`, and `keel stats
  [--json]` for per-skill token counts and per-target overhead.
- `keel new NAME` to scaffold a lint-clean skill and refresh the index.
- `--root DIR` and `KEEL_ROOT` for pointing the CLI at another pack checkout;
  `python -m keel` works without installing.

**Index, measurement, and tests**

- `skills.json` (schema version 1) generated deterministically from `skills/`.
- Token estimator `ceil(characters / 4)` exposed through `keel lint`, `keel
  stats`, and `scripts/bench_prompts.py`, which checks the pack against a
  configurable context budget (CI runs `--budget 24k --fail-over`).
- Standard-library `unittest` suite under `tests/` covering the frontmatter
  parser, lint failures, catalog and index, every install target, export
  bundles, and scaffolding.
- GitHub Actions CI: tests on Ubuntu and Windows with Python 3.10, 3.12, and
  3.13; lint and index freshness checks; prompt-budget bench; drift check on
  the checked-in exports; install smoke test per target; wheel and console
  script check.

**Community skills (10, opt-in, under `community-skills/`)**

- `sql-migration-safety`, `accessibility-pass`, `regex-safety`, `shell-safety`,
  `concurrency-review`, `secrets-hygiene`, `i18n-ready`, `logging-discipline`,
  `license-audit`, and `perf-budget`, each at `version: "0.1.0"`.
- These are additive: they are not indexed in `skills.json`, not packaged in
  the wheel, and not installed or exported by the `keel` CLI. They are
  installed by copying `community-skills/<name>/SKILL.md` into an agent's
  skills directory, with Cursor frontmatter noted in
  `community-skills/README.md`.

**Documentation, examples, and community files**

- `README.md`, `CONTRIBUTING.md`, `docs/WRITING_SKILLS.md`,
  `docs/COMPARISON.md`, `docs/SHOWCASE.md`, and `docs/PITCH.md`.
- Checked-in exports in `examples/`: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
  `opencode/AGENTS.md`, and `cursor/keel-skills.mdc`.
- Community health files: this changelog, `CODE_OF_CONDUCT.md` (Contributor
  Covenant 2.1), `SECURITY.md` with the prompt-injection threat model and
  community-skill review process, issue forms for bug reports, skill proposals,
  and feature requests, and a pull request template.

### Security

- `community-skills/` is deliberately outside the CLI's install and export
  paths so unreviewed community prompts never enter a project through
  `keel install all` or `keel export`.
- `SECURITY.md` documents how community skills are reviewed for hidden
  instructions, secret access, and exfiltration, and how to report a
  vulnerability privately.
