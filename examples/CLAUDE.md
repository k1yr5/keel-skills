<!-- keel-skills:begin target=claude version=0.1.0 skills=20 -->
# Keel Skills: bundled rules for Claude Code

Place this file at your project root as `CLAUDE.md` (or merge it into an existing `CLAUDE.md`).

How to apply this bundle:

- Load a skill's full procedure when its trigger matches the task; skip rules that do not apply.
- If a rule conflicts with an explicit user instruction, follow the user and say which rule you set aside.
- Rules raise the floor, not the ceiling: keep judgment, and state what you verified.

## api-contract-guard

> Treat public functions, HTTP routes, CLI flags, schemas, and wire formats as contracts: extend compatibly and never silently break callers. Load before changing any interface. Use when: Before changing an exported function signature, API response or status code, CLI flag or output, event schema, config key, file format, or shared database column. (v1.0.0; tags: api, compatibility, versioning, contracts)

Someone built code against the interface you are about to change. They will not read your pull request before their build breaks.

### The Rule

A public contract may change only in ways existing callers survive. Extend additively by default. Anything that removes, renames, retypes, makes required, or changes the meaning of existing behavior needs an explicit version boundary, a caller inventory, and a deprecation path.

A contract is anything outside your module can depend on: exported names, HTTP routes and status codes, request and response shapes, CLI flags and output, event payloads, config keys, environment variables, file formats, and database columns read by other code.

### Procedure

1. Name the contract surface being changed and the version or release it belongs to.
2. Search for every consumer you can find in the repository: callers, tests, examples, docs, scripts, fixtures, generated clients, and downstream services named in code or config.
3. Classify the change: additive (new optional field, new route, new flag), behavioral (same shape, different semantics), or breaking (removed, renamed, retyped, newly required, newly rejected).
4. For additive changes, keep old behavior as the default and make the new path opt-in. Do not tighten validation in the same release that introduces a field.
5. For behavioral or breaking changes, choose a boundary: new version, new route or flag, or expand/contract rollout. Keep the old path working through a published deprecation window.
6. Update the schema, contract tests, docs, examples, and changelog in the same change. Update all in-repo callers rather than leaving them to break later.
7. Verify both paths: an old payload or invocation still works, and the new one works too. If you cannot keep compatibility, stop and make the break explicit instead of shipping it quietly.

### Anti-patterns

- Renaming a JSON field or column in place because the new name is cleaner.
- Changing a default value, sort order, rounding rule, or status code without calling it out as a behavior change.
- Adding a required function argument or request field without a default or a version bump.
- Hardening validation so requests that succeeded yesterday now fail with a 400.
- Repurposing a status code, error code, enum value, or CLI exit code to mean something new.
- Removing a CLI flag, config key, or endpoint because repository search found no callers.
- Marking something "internal" after external clients already depend on it.

### Checklist

- [ ] The contract surface and its version are identified.
- [ ] All in-repo callers, tests, docs, and examples were searched and updated.
- [ ] The change is classified as additive, behavioral, or breaking.
- [ ] Existing callers still work through the old shape or have a deprecation path.
- [ ] Breaking changes ship behind a new version, route, flag, or expand/contract rollout.
- [ ] Schema, contract tests, and docs change in the same pull request.
- [ ] Both the old path and the new path are tested where compatibility is promised.

### Example

Request: rename `user_name` to `username` in the `GET /users/{id}` JSON response.

Breaking change shipped quietly:

```json
{"id": 7, "username": "ada"}
```

Compatible expand step, released as v2.3 and removed only in v3.0:

```json
{"id": 7, "username": "ada", "user_name": "ada"}
```

The docs mark `user_name` as deprecated and give the removal release. The handler populates both fields from one source of truth. A contract test asserts both keys exist, and downstream code can migrate on its own schedule. If the field is also a CLI flag, add `--username` while keeping `--user-name` as an alias until the same boundary.

## code-review-checklist

> Review diffs for correctness, scope, security, tests, and maintainability with actionable, severity-ranked comments. Load when reviewing a pull request, self-reviewing before commit, or responding to review. Use when: Before requesting review on your own branch, while reviewing a teammate's pull request, or when resolving review comments and deciding whether a change is ready to approve. (v1.0.0; tags: code-review, pull-requests, quality, feedback)

A good review catches the bug before production and teaches the author something reusable. A bad review blocks on indentation and misses the missing authorization check.

### The Rule

Review the change, not the author. Every comment must be actionable, tied to a line or artifact, and labeled blocking or non-blocking. Correctness, security, and data loss outrank style; anything a formatter can fix is not a blocker. Approve only when you would ship it yourself.

### Procedure

1. Read the description and ticket, then the diff stat. Restate the intended change in one sentence. If the diff does not match that sentence, stop and ask before reviewing details.
2. Correctness pass: trace inputs to outputs. Check empty and null cases, boundary values, error paths, concurrency, resource cleanup, and compatibility with existing callers.
3. Test pass: do the tests exercise the changed behavior? Would they fail without the change? Do they cover the failure cases and not just the happy path? Run them locally when feasible.
4. Risk pass: trust boundaries, secrets, authorization, injection, migration and rollback safety, performance regressions, and public contract changes.
5. Readability pass: local consistency, naming, dead code, and missing docs. Limit comments to things that affect understanding or maintenance; skip personal taste.
6. Write each comment with severity, location, the problem, and a concrete suggestion or question. Separate blocking findings from non-blocking suggestions in the verdict.
7. Re-review after updates. Resolve threads only when addressed, and state residual risks in the approval. Self-review your own diff with the same checklist before requesting review.

### Anti-patterns

- "LGTM" without reading the tests, running anything, or checking the risky parts.
- Rubber-stamping a 2,000-line diff because CI is green.
- Blocking a bug fix on personal style preferences that a formatter or linter should own.
- Vague comments like "this is confusing" with no explanation or suggested direction.
- Demanding a rewrite or unrelated cleanup in a focused pull request.
- Ignoring deleted, skipped, or weakened tests and generated files you should not review by hand.
- Approving with unresolved security, data-loss, or contract-breaking issues.

### Checklist

- [ ] The diff matches the ticket, and scope is appropriate.
- [ ] Correctness and edge cases were traced through the code, not assumed.
- [ ] Tests actually cover the change and would fail without it.
- [ ] Security, authorization, and secrets were checked.
- [ ] Backward compatibility and migration rollback were considered.
- [ ] Every comment has a location, severity, and concrete next step.
- [ ] No pure style blockers or unrelated scope creep were demanded.
- [ ] The verdict states approval or required changes plus residual risks.

### Example

Review comments on a CSV export pull request:

```text
[blocking] api/export.py:41
`limit` comes from the query string and is interpolated into SQL:
f"SELECT ... LIMIT {limit}". Use a bound parameter. With the current code,
`?limit=1; DROP TABLE exports` reaches the database. Add a regression test
in tests/test_export.py next to the existing pagination test.

[blocking] tests/test_export.py:88
The new test asserts 200 for an unauthenticated request, but the existing
contract requires 401. Check whether the route is missing the auth dependency.

[suggestion, non-blocking] api/export.py:60
This buffers all rows in memory. Acceptable for the current 1,000-row cap;
consider streaming as a follow-up once the cap is raised.

Verdict: request changes (2 blocking issues). Scope matches REPORT-214.
```

The author knows exactly what blocks merge, why, where, and what does not need to be done now.

## commit-hygiene

> Make each commit one reviewable, reversible change with a clear why, passing tests, and no stray files. Load before staging or committing, or when splitting a messy working tree. Use when: Before staging or committing changes, when splitting a large working tree into commits, writing a commit message, or deciding whether generated and unrelated files belong in a commit. (v1.0.0; tags: git, commits, review, hygiene)

A messy history is not a personality quirk. It makes every revert, bisect, and review slightly worse, and sometimes much worse.

### The Rule

A commit is a unit of intent, not a save point. Each commit builds, passes its relevant checks, contains one logical change, and explains why it exists. If reverting it would also undo an unrelated fix, the commit is too big; if it contains a secret or scratch file, it is too careless.

### Procedure

1. Inspect `git status --short` and the full diff before staging anything, including untracked files. Know exactly what you are about to include.
2. Group changes by intent: behavior change, the tests that prove it, pure refactor or formatting, dependency update, docs. Do not mix a refactor with a feature or a fix.
3. Stage explicit paths or hunks, for example `git add -p`. Use `git add -A` only after you have reviewed every untracked file and confirmed that nothing local, generated, or secret is present.
4. Run the tests relevant to that commit before committing, or state clearly why no test applies. Never commit on top of a known failing test without marking the commit as intentionally broken.
5. Write an imperative subject line of 72 characters or fewer, no trailing period. Leave a blank line, then explain why the change is needed, notable tradeoffs, and the issue or ticket if one exists. Follow repository conventions such as Conventional Commits when they are already in use.
6. Verify the result with `git show --stat` and `git status`. The commit should contain exactly the intended files and the working tree should be clean or hold only known follow-up edits.
7. Never commit secrets, `.env` files, keys, tokens, virtualenvs, `node_modules`, build output, logs, editor backups, or large binaries. Never force-push a shared branch or rewrite commits that belong to someone else.

### Anti-patterns

- A single "update stuff" commit mixing a feature, a format pass, and a dependency bump.
- Committing while tests fail and promising to fix it in the next commit.
- Blindly staging everything and shipping `.env`, a token, a local database, or a scratch file.
- Subjects like "WIP", "fix", "changes", or "." with no body explaining why.
- Committing generated artifacts or lockfile churn without the manifest or tool change that caused it.
- Mixing a rename with logic changes so reviewers cannot tell what actually changed.
- Rewriting shared branch history or reverting someone else's work to make your diff cleaner.

### Checklist

- [ ] I reviewed `git status` and the full diff before staging.
- [ ] The commit has one logical intent and excludes unrelated changes.
- [ ] Relevant tests pass at this commit, or the gap is explicitly noted.
- [ ] No secrets, local files, logs, build output, or stray artifacts are staged.
- [ ] The subject is imperative, at most 72 characters, and the body explains why.
- [ ] The message follows any convention the repository already uses.
- [ ] `git show --stat` confirms the commit contains exactly what I intended.

### Example

One careless commit of a feature branch:

```text
update
- add CSV export, reformat reports.py, bump httpx, add local .env.test
```

Three reviewable commits instead:

```text
feat(export): add CSV format to monthly reports endpoint

Adds `format=csv` while keeping JSON as the default response.
Uses stdlib csv.writer so cells with commas and quotes are escaped.
Refs: REPORT-214

test(export): cover CSV escaping, headers, and auth

chore(deps): pin httpx to 0.28.1 for the CSV streaming fix

CVE-2025-0000 affects the previous version's chunked reads.
```

Each commit can be reviewed, tested, bisected, and reverted on its own. The `.env.test` file never reaches the repository.

## context-budget

> Spend the context window deliberately: load only what the task needs, write durable notes, and compact before quality drops. Load for long tasks, large repos, or multi-file changes. Use when: At the start of long or multi-file work, when exploring a large repository, when tool output is huge, or when the conversation is approaching auto-compaction. (v1.0.0; tags: context, tokens, long-tasks, notes)

A coding agent does not get tired; its context gets crowded. Quality falls when the signal-to-noise ratio does, and compaction is not a reset button.

### The Rule

Context is a working set, not a landfill. Every token loaded must help the current step, and anything worth remembering beyond the next few actions belongs in a durable file, not in the chat scroll. Load a skill or document when its trigger fires, never just in case.

### Procedure

1. Write a three-line anchor before exploring: the goal, the definition of done, and the constraints. Keep it visible or save it in a scratch note.
2. Locate before reading. Search for symbols, strings, and call sites, then read targeted line ranges. Avoid loading vendored code, generated files, lockfiles, minified bundles, binaries, and whole log files.
3. For any task longer than a few tool calls, keep a scratch file with verified facts, file paths and line numbers, decisions, commands run, and open questions. Chat history is volatile; the file is not.
4. Batch independent searches and reads. Extract the one error or signature you need from large output and discard the rest instead of re-pasting it.
5. At phase boundaries, write a checkpoint: goal, what is now known, what changed, what is next. Drop dead ends and obsolete hypotheses instead of carrying them forward.
6. If compaction or summarization occurs, re-read the files you will edit and re-run any check whose result you rely on. Treat remembered line numbers and plans as stale until verified.
7. When every search rediscovers the same facts or notes contradict the code, stop and restart with a tight summary rather than pushing through.

### Anti-patterns

- Dumping a 5,000-line file into context "to understand the codebase".
- Reading the same file five times because notes were never written down.
- Keeping a 2,000-line passing test log after extracting the one failure.
- Loading all twenty skills or every available tool description when one trigger matches.
- Continuing after compaction with an old plan and stale line numbers.
- Asking the model to remember a list of files or IDs from twenty turns ago.
- Pasting whole repository trees, lockfiles, or base64 blobs into the conversation.

### Checklist

- [ ] The goal and definition of done are written in a short anchor.
- [ ] Files were located by search and read in targeted ranges.
- [ ] A scratch note holds facts, paths, decisions, and open questions for long work.
- [ ] No vendored, generated, or huge output was loaded without filtering.
- [ ] Raw tool output was summarized and discarded once used.
- [ ] A checkpoint was written at each phase boundary.
- [ ] After any compaction, edited files and relied-upon checks were re-verified.

### Example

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

## debugger-loop

> Run a disciplined debug loop: reproduce, narrow, hypothesize, instrument, verify, and prevent recurrence. Load when a failure is intermittent, complex, or resists a first glance. Use when: When a bug is intermittent, crosses layers or services, resists a quick look, or has already survived one failed fix attempt; also for concurrency, caching, and environment-specific failures. (v1.0.0; tags: debugging, methodology, experiments, verification)

Random edits feel like progress because the file changes. A debug loop feels slower for ten minutes and then saves the afternoon.

### The Rule

Debugging is the scientific method with a keyboard. Never change two variables at once, never keep an edit that does not explain the failure, and never declare victory until the original reproduction passes for the right reason. A timeboxed dead end is data; an untested guess is noise.

### Procedure

1. Stabilize the failure. Capture the exact reproduction command, inputs, versions, environment, logs, and frequency. Shrink it to the smallest case that still fails. For intermittent bugs, raise the reproduction rate with a loop, load, or fixed seeds before theorizing.
2. Localize by binary search: bisect commits, skip half the pipeline, cut the input in half, or stub one layer at a time. Track the boundary between "still bad" and "known good".
3. State one hypothesis and one prediction: "If X causes this, then doing Y will produce Z." Run one experiment and record the result.
4. Instrument minimally and reversibly: a targeted log with a correlation ID, a breakpoint, an assertion, or a metric. Avoid print spam. Keep a short log of experiment, observation, and conclusion.
5. When the cause is confirmed, write the causal chain from trigger to symptom. Test any link that is still an assumption before editing production code.
6. Fix the root cause and add a regression test, making it deterministic if the bug was flaky. Remove all diagnostics and dead experiments.
7. Re-run the original reproduction, a stress loop for intermittent bugs, and the relevant suite. Report the cause, the fix, the evidence, and anything still unknown.

### Anti-patterns

- Shotgun edits that change several things at once, then keeping whichever combination stops the crash.
- Adding a `try/except`, sleep, or retry before understanding the failure.
- Instrumenting with noisy prints and leaving them in the final diff.
- Changing tests or expected outputs to match the broken behavior.
- Working without a reproduction and calling the bug "not reproducible" when environment or data differs.
- Ignoring flaky failures as "probably CI noise" without evidence.
- Grinding for hours without writing down what has been ruled out or asking for missing data.

### Checklist

- [ ] A deterministic or high-rate reproduction exists and is recorded.
- [ ] Binary search narrowed the failure to a specific layer or first bad value.
- [ ] Each experiment had one hypothesis, one prediction, and one variable.
- [ ] Experiments and conclusions are logged, including dead ends.
- [ ] The full causal chain from trigger to symptom is written and supported.
- [ ] A regression test fails before the fix and passes after it.
- [ ] Diagnostics are removed and the original reproduction now passes.
- [ ] Remaining unknowns or environmental caveats are reported honestly.

### Example

A CLI crashes only when run with `python -m app sync --jobs 4`:

```text
Repro: crashes 7 of 10 runs with --jobs 4; 0 of 20 runs with --jobs 1.
Narrow: failure needs more than one worker -> suspect shared state, not parsing.
Hypothesis: one Session object is created at startup and reused across threads.
Prediction: if true, concurrent workers will log the same session id.
Experiment: log thread name + session id at acquire; add barrier to widen overlap.
Observed: worker-02 and worker-04 both log session 0x3f2 before either closes it.
Chain: shared factory -> two threads call execute() on one connection ->
       protocol error corrupts the stream -> worker raises IntegrityError.
Fix: thread-local session factory; original 4-worker repro now passes 50/50 runs.
Regression: test_sync_thread_safety runs 8 workers x 20 iterations, repeated 5 times.
```

`--jobs 1` working was not the fix; it was the clue that pointed at concurrency.

## dependency-skeptic

> Question every new dependency: check what it replaces, its maintenance, security, license, and total cost before adding it. Load before adding, upgrading, or removing packages. Use when: Before adding a library, build tool, plugin, or GitHub Action; before a broad dependency upgrade; or when reviewing a lockfile diff with new transitive packages. (v1.0.0; tags: dependencies, supply-chain, security, maintenance)

`pip install` feels like one line. It is actually a promise to ship, trust, and patch someone else's code on every platform you support, forever.

### The Rule

Every dependency is code you now maintain, ship, and trust. Add one only when it beats the simplest alternative on total cost: runtime size, transitive packages, security surface, license, maintenance, and upgrade burden. Saving ten lines today is not a reason; an unmaintained transitive tree is a reason to say no.

### Procedure

1. Define the exact need and constraints: runtime and platform, supported language versions, size budget, license policy, offline or browser requirements, and who will maintain the integration.
2. Check existing dependencies and the standard library first. Write down what you would otherwise use and why it falls short.
3. Evaluate each candidate on release recency, issue and security responsiveness, license compatibility, transitive dependency count, install and package size, known advisories, target-version support, and name provenance against typosquatting.
4. Compare against the simplest in-repo alternative: a small function or module with tests, or a smaller, narrower package. Prototype the risky part if the choice is close.
5. Prefer focused, maintained packages with permissive compatible licenses and few transitive dependencies. Reject unpinned git or URL sources, install-time scripts, and abandoned projects unless the risk is explicitly accepted and documented.
6. Add the dependency with a constrained version range and lockfile update, and record the rationale in the pull request or commit. For upgrades, read the changelog and breaking notes, upgrade one group at a time, and run the test suite on every supported runtime.
7. Remove packages that are no longer imported. Inspect the lockfile diff for unexpected transitive additions before committing.

### Anti-patterns

- Installing a package for something the standard library or six lines of local code already does.
- Choosing a framework for one endpoint or a date library for one format call.
- Ignoring transitive dependencies, install scripts, and resulting image or bundle size.
- Pulling from an unpinned branch, a random fork, or a package with a name one letter off a popular one.
- Introducing a license that conflicts with how the project is distributed.
- Running a bulk `upgrade all` inside a feature branch and calling the test failure unrelated.
- Shipping a development or test-only package as a runtime dependency.
- Leaving two HTTP clients, two date libraries, or two CLI frameworks in the same project by accident.

### Checklist

- [ ] The exact need and constraints are written down.
- [ ] Standard library and existing dependencies were checked first.
- [ ] Maintenance, license, security advisories, and target-version support were reviewed.
- [ ] Transitive dependency count and install or bundle size were considered.
- [ ] The simplest in-repo alternative was compared honestly.
- [ ] Version range is constrained and the lockfile change is intentional.
- [ ] Tests pass on supported runtimes after adding or upgrading.
- [ ] Rationale is recorded, and unused or duplicate packages are removed.

### Example

Need: display `"1 file"` or `"3 files"` on an upload page.

```text
Candidate: inflect
- 1 call site, 1 phrase
- adds transitive dependencies and install weight for a single rule
- decision: reject

In-repo alternative (tested):
  def file_count(n: int) -> str:
      return f"{n} file" if n == 1 else f"{n} files"
```

Now a case where a dependency earns its place: "parse and convert time zones for arbitrary IANA zones across DST." Check the standard library first and use `zoneinfo`; if the deployment platform lacks the system tz database, the narrow `tzdata` package is justified. Record that reasoning in the pull request, pin it in the lockfile, and note that it exists only for timezone data. That is a dependency decision; `inflect` was a reflex.

## doc-writer

> Write docs a busy developer can use: task-oriented, accurate to the code, runnable examples, and honest about limits. Load when editing README, guides, API docs, docstrings, or changelogs. Use when: When writing or updating a README, quickstart, how-to guide, API reference, docstring, error message, changelog, or launch post that describes how software behaves. (v1.0.0; tags: docs, writing, readme, examples)

Documentation is not a transcript of what the author knows. It is a path from a reader's problem to a working result, and every broken step on that path costs a user.

### The Rule

Docs are product surface, not decoration. Every command must run, every example must match the current interface, and every page must answer: what is this, who is it for, how do I use it, and what can go wrong? If code and docs disagree, fix the docs in the same change or mark the behavior unverified.

### Procedure

1. Identify the reader, their goal, and where they will read: README, quickstart, how-to, reference, error message, or changelog. Write for their next action, not for completeness.
2. Verify behavior yourself by running commands or reading the implementation. Never document from memory, a sibling project, or a roadmap item.
3. Lead with the outcome and the shortest complete example. Put prerequisites before commands and make every command copy-pasteable.
4. Organize by task, with descriptive headings and one idea per paragraph. Use tables for lookup, short lists for steps, and links for depth. Define jargon on first use.
5. Document failure modes, limits, compatibility, and security notes where they affect a reader's decision. Say explicitly what is not supported.
6. Update docs in the same change as the behavior. Search for old flags, paths, names, and outputs; check links, code fences, and example results.
7. Follow the quickstart from a clean state when feasible. Record anything you could not verify instead of implying it was tested.

### Anti-patterns

- A README that lists features but has no runnable quickstart or install step.
- Documenting planned or imagined behavior as if it already ships.
- Stale commands, flags, paths, or sample output that contradict the current tool.
- Walls of prose with no headings, or vague instructions like "configure it as needed".
- Words like "simply", "just", or "obviously" in front of a hard step.
- Placeholder links, "coming soon", or screenshots that no longer match the UI.
- Docstrings that only restate the signature, like `"""Return the user."""` on `get_user()`.

### Checklist

- [ ] The reader, their goal, and the document's purpose are clear in the first screen.
- [ ] Every command was actually run and its output matches.
- [ ] The main example is copy-pasteable, with prerequisites stated first.
- [ ] The content describes current behavior, not the roadmap.
- [ ] Limits, failure modes, and compatibility notes are covered where relevant.
- [ ] Links, code fences, paths, and flag names are checked.
- [ ] Docs, examples, and changelog changed in the same commit as the code.

### Example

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

## error-handling-real

> Handle only errors you can act on, at the boundary that can act on them, with specific types and preserved causes. Load when writing I/O, parsing, network, CLI, or validation code. Use when: When writing or reviewing code that reads files, calls networks, parses input, validates user data, touches the filesystem, or runs as a CLI or service boundary. (v1.0.0; tags: errors, exceptions, reliability, boundaries)

Swallowing an exception does not fix the failure. It erases the evidence and leaves the caller to debug a wrong result instead of a clear error.

### The Rule

Catch only what you can handle and only where you can handle it. Every error is either recovered, translated with its original cause attached, or propagated. Never swallow it, never return a silent default on failure, and never log-and-rethrow the same exception at every layer.

### Procedure

1. At the boundary, list the realistic failure modes: invalid input, missing file, permission denied, timeout, malformed response, conflict, partial write, rate limit.
2. Decide each failure's fate before coding: prevent with validation, recover with bounded retry, translate to a caller-facing error, or let it propagate. If no one can act on it, propagate.
3. Validate inputs at trust boundaries. Error messages should name the offending value (redacted when sensitive), the expectation, and ideally the fix.
4. Catch the narrowest exception type that matches the failure. Never use a bare `except:` or wrap a large unrelated block in `except Exception`.
5. When translating, keep the cause: `raise ConfigError(...) from exc`. Add context fields instead of stringifying and discarding the traceback.
6. Log once, at the boundary that decides how to report the failure. Use a context manager or `finally` for cleanup so errors cannot skip it.
7. Write tests for the failure paths: bad input, missing resource, upstream error, and cleanup. An error branch with no test is usually an error branch that does not work.

### Anti-patterns

- `except Exception: pass` or a bare `except:` around parsing, network calls, or a whole function body.
- Catching a failure and returning `{}`, `[]`, `None`, or `False` so the caller silently continues with wrong data.
- `raise NewError(str(exc))` without `from exc`, which throws away the original traceback.
- Retrying every failure forever, including validation errors that will never succeed.
- Catching and logging in three layers, then catching again in the HTTP handler.
- Raising generic `Exception("error")` with no offending value, operation, or expected state.
- Leaking secrets, tokens, full request bodies, or credentials in error messages and logs.

### Checklist

- [ ] Each `except` names a specific exception type and wraps only the failing operation.
- [ ] Every caught error is recovered, translated with a cause, or propagated; none vanish.
- [ ] Error messages include actionable context and no secrets.
- [ ] Retries are limited to transient, idempotent failures and have a cap or deadline.
- [ ] Cleanup happens through context managers or `finally`.
- [ ] Failure paths have tests that assert the error type and useful message.
- [ ] No silent `None` or empty default replaces a failed operation.

### Example

Loading an optional JSON config is a common place to hide three different bugs:

```python
# bad: missing file, bad JSON, permission error, and invalid encoding all become {}
try:
    return json.loads(path.read_text())
except Exception:
    return {}
```

```python
class ConfigError(Exception):
    """Raised when a config file exists but cannot be used."""

def load_config(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}  # absence is the one explicitly supported case
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"{path}: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: expected a JSON object, got {type(data).__name__}")
    return data
```

Permission, decoding, and malformed-content errors now reach the caller with enough context to fix them.

## lazy-senior-dev

> Apply YAGNI and delete-before-add discipline: ship the smallest change that solves today's problem. Load when a task invites new abstractions, config, or 'just in case' code. Use when: Before any feature, bug fix, or refactor where you might add files, layers, options, helpers, or dependencies that the request did not ask for. (v1.0.0; tags: yagni, minimalism, code-quality, over-engineering)

A lazy senior developer is not careless. They are allergic to code that has to be maintained without paying rent.

### The Rule

Add only what the current request requires, and delete before you add. If a proposed symbol, option, layer, or dependency cannot name a real caller that exists today, it does not ship. One implementation means no interface; one value means no config; one call site means no helper.

### Procedure

1. Restate the request as one observable outcome. Write down what is explicitly out of scope.
2. Inventory what already exists before creating anything: search for a function to reuse, a branch to delete, or code to simplify. Prefer modifying or removing over adding.
3. Implement the smallest patch at the call site. Duplicate two short blocks rather than inventing a shared abstraction for them.
4. Interrogate every addition with "What breaks if I omit this?" If the answer is "nothing today", omit it and record the idea in the issue tracker instead of the codebase.
5. Skip speculative config, flags, extension points, fallback paths, and unused exports. Do not add a dependency for something the standard library or five lines of local code handle.
6. Run the relevant tests and read the final diff. If the net addition is larger than the problem sounds, cut until it is not.

### Anti-patterns

- A `Repository`, `Factory`, or `Strategy` layer wrapped around a single implementation with no second caller in sight.
- Config flags and environment variables that no user, test, or deployment actually sets.
- A `utils.py` helper introduced for one call site, or a wrapper that only forwards arguments to the standard library.
- Refactoring adjacent code "while I am here" and hiding it inside the feature diff.
- Adding a package to avoid writing a short, obvious function.

### Checklist

- [ ] Every new symbol has a caller that exists today.
- [ ] No new config, flag, hook, or environment variable was added for one value.
- [ ] A second implementation or caller was required before any abstraction appeared.
- [ ] Deletion or reuse was considered before any addition.
- [ ] The diff contains no speculative future-proofing and no dependency for a one-liner.
- [ ] Tests prove the requested behavior, and the net diff is as small as the problem allows.

### Example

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

## migration-safe

> Make schema, data, config, and API migrations zero-downtime and reversible: expand, backfill, verify, switch, then contract. Load before writing database migrations, renames, backfills, or cutovers. Use when: Before changing a database schema, renaming or dropping columns, backfilling large tables, changing enum values or config formats, or cutting over between storage systems in production. (v1.0.0; tags: migrations, databases, zero-downtime, rollback)

A migration that works on an empty test database proves almost nothing. Production has old code running during the deploy, rows arriving during the backfill, and no undo button unless you built one.

### The Rule

Never combine an incompatible change with a single deploy. Expand so old and new shapes coexist, backfill in bounded, idempotent, resumable batches, verify before switching, and contract only after the rollback window no longer needs the old shape. Every migration has a backup and rollback plan before it touches real data.

### Procedure

1. Inventory current and target shapes, data volume, every reader and writer, rolling-deploy behavior, and engine limits such as lock duration and replication lag. Name the backup or point-in-time recovery point and the rollback trigger.
2. Expand first: add nullable columns, new tables, or new indexes using online or concurrent options, without breaking currently deployed code. Deploy application code that tolerates both shapes.
3. Backfill in bounded batches keyed by primary key or a checkpoint. Make each batch idempotent and resumable, throttle it, and track progress. Capture rows written during the backfill through dual-write or change capture.
4. Verify before switching: row counts, null checks, checksums, and invariant queries. Run dual-read comparison or shadow reads on real traffic and investigate mismatches before acting on them.
5. Switch reads, then writes, behind a flag where possible. Deploy in stages and watch errors, latency, lock waits, and replication.
6. Contract only after old code is gone and the rollback window has passed: drop old columns or indexes, remove dual-write, delete obsolete flags. Keep the down migration honest about what it can restore.
7. Rehearse on a production-like snapshot and record timings, batch size, lock behavior, abort criteria, and exact rollback steps. Put verification queries in the runbook.

### Anti-patterns

- Renaming a column or table in one deploy while old and new application instances are both running.
- Adding a `NOT NULL` column with no default to a large table in one migration.
- Running one unbounded `UPDATE` over millions of rows and holding locks for its duration.
- A backfill that is not idempotent or cannot resume after a timeout or crash.
- Dropping the old column in the same pull request that adds the new one.
- Changing enum values, status codes, or serialized shapes that the previous app version cannot parse.
- A destructive down migration that drops data with no backup, or "verifying" by row count while checksums disagree.

### Checklist

- [ ] Backup or recovery point and rollback trigger are defined before any change.
- [ ] Expand step is compatible with old and new application code.
- [ ] Backfill batches are bounded, idempotent, resumable, and throttled.
- [ ] Writes during the backfill are captured by dual-write or equivalent.
- [ ] Counts, checksums, and invariants are verified before switching reads.
- [ ] Switch is staged or flagged, with monitoring for errors and lag.
- [ ] Contract is a later deploy, after the rollback window and old code removal.
- [ ] Rehearsal timings and exact rollback steps are documented.

### Example

Rename `users.name` to `full_name` without downtime:

```text
Phase 1 - Expand (deploy A)
  ALTER TABLE users ADD COLUMN full_name TEXT NULL;
  App writes `name` and `full_name`; still reads `name`. Rolling deploy is safe.

Phase 2 - Backfill (resumable, batches of 5,000 by id)
  UPDATE users SET full_name = name
  WHERE id > :last_id AND id <= :last_id + 5000 AND full_name IS NULL;
  Save the checkpoint; writes already populate full_name via dual-write.

Phase 3 - Verify
  SELECT count(*) FROM users WHERE name IS NOT NULL AND full_name IS NULL;  -- 0
  SELECT count(*) FROM users WHERE full_name IS DISTINCT FROM name;         -- 0

Phase 4 - Switch (deploy B)
  App reads `full_name`, keeps writing both. Monitor for one rollback window.
  Rollback = deploy A code; both columns are still populated.

Phase 5 - Contract (later deploy, old code gone)
  Stop dual-write, then DROP COLUMN name in a separate migration after a backup.
```

The dangerous drop happens last, not first.

## minimal-diff

> Keep every diff scoped to one intent, with no drive-by renames, reformatting, or unrelated cleanups. Load before editing code, reviewing a branch, or preparing a pull request. Use when: Before the first edit on an existing codebase, when touching files with messy formatting, or whenever you notice adjacent problems that are tempting to fix in the same change. (v1.0.0; tags: diffs, scope, pull-requests, discipline)

Reviewers do not reject large diffs because they are lazy. They reject them because unrelated changes hide defects and make rollback dangerous.

### The Rule

Every changed line must trace to the task. If a reviewer cannot connect a hunk to the request, delete the hunk or split it into its own change. One diff, one intent: never mix behavior changes with refactoring, formatting, or dependency upgrades.

### Procedure

1. Before editing, write a one-sentence intent for the change and capture the baseline with `git status --short` and `git diff --stat`.
2. Open only the files needed. When you spot an adjacent issue, add it to a "noticed, not touching" list and leave the code alone.
3. Change existing lines narrowly. Match the surrounding style even if you would format it differently, and avoid reordering imports, renaming symbols, or rewording comments unless required.
4. After editing, run `git diff --stat` and read the complete diff from top to bottom before running tests.
5. Label each hunk in your head as required, fallout, or drive-by. Fallout means tests, types, docs, or generated files that the required change forces you to update. Revert every drive-by hunk.
6. If fallout is unexpectedly large, stop and reassess the approach instead of forcing it through. If someone asks for a cleanup mid-task, split it instead of appending it.
7. Run the nearest tests, then inspect the final diff once more for whitespace-only or accidental changes.

### Anti-patterns

- Running a formatter or import sorter across a whole file while fixing a one-line bug.
- Renaming a helper, class, or parameter during a behavior change so the real fix is buried.
- Upgrading dependencies or regenerating lockfiles in a feature or bug-fix pull request.
- Fixing unrelated lint warnings because "CI might complain" when CI does not flag them.
- Deleting code you believe is unused without searching all call sites, templates, and dynamic references.
- Adding a new file when a small edit to an existing file would do.

### Checklist

- [ ] The change has one stated intent.
- [ ] Every hunk maps directly to that intent or is forced fallout from it.
- [ ] No unrelated formatting, import churn, renames, or comment rewrites appear.
- [ ] Adjacent issues are recorded for later, not fixed inline.
- [ ] New files are strictly necessary.
- [ ] I read the full diff line by line, not just the stat summary.
- [ ] The commit message describes the same scope as the diff.

### Example

Task: "Fix the retry count in the uploader." The uploader currently retries three times even when `max_retries=1`.

```diff
 # uploader.py
-def upload(blob, max_retries=3):
-    for attempt in range(3):
+def upload(blob, max_retries=3):
+    for attempt in range(max_retries):
         try:
             return client.put(blob)
         except Timeout:
             continue
```

That is the whole functional diff, plus one test that requests `max_retries=1` and asserts a single attempt. Renaming `blob` to `payload`, sorting imports, and reformatting the file belong in separate commits, if anywhere. Reviewers can now see the bug and the fix in ten seconds.

## no-unrequested-abstraction

> Resist premature abstraction: no interfaces, factories, layers, or generic frameworks until a second real use exists. Load when a design proposal adds indirection or 'reusable' machinery. Use when: When designing modules, adding extension points, reviewing a proposal with new interfaces or layers, or when you feel tempted to make code reusable before its second real caller exists. (v1.0.0; tags: abstraction, design, simplicity, yagni)

Duplication is a debt you can repay when you understand it. The wrong abstraction is a mortgage you pay on every future change.

### The Rule

Write the concrete version first. Introduce an abstraction only when at least two real callers need the same thing and change for the same reason, and only if it deletes more complexity than it adds. One implementation means no interface, and predicted reuse is not reuse.

### Procedure

1. Implement the request at the call site with concrete names and values. Do not design for hypothetical callers.
2. When a second real use appears, put both copies side by side. Extract only the part that is truly identical and changes for the same reason.
3. Before adding an interface, factory, base class, plugin hook, or new layer, name two current implementations or callers it serves. If you cannot, keep the concrete code.
4. Design the smallest shared shape: a plain function or data class first, an interface only when callers must vary an implementation at runtime. No unused parameters, options, or hooks.
5. Keep a layer only if it enforces a real boundary such as authentication, storage, or a third-party protocol. "Clean architecture" alone is not a justification.
6. Test behavior through the public surface. If tests must mock three internal collaborators to check one branch, the abstraction is in the way.
7. Record in the pull request what would justify generalizing next, so the next engineer does not have to guess.

### Anti-patterns

- A `BaseProcessor` with one subclass, or an interface whose only implementation mirrors every method one-to-one.
- A plugin system, event bus, or registry built for a single built-in format or handler.
- A configuration-driven rules engine replacing two ordinary `if` branches.
- A six-layer architecture for one CRUD endpoint with no second consumer.
- Dependency injection machinery used to pass one function or client into one caller.
- A generic `utils.py` grab bag whose functions share a folder, not a reason.

### Checklist

- [ ] Any new abstraction has at least two real, current callers or implementations.
- [ ] The extracted part is identical across them and changes for the same reason.
- [ ] No speculative parameters, hooks, options, or extension points were added.
- [ ] The public surface is smaller or easier to explain than before.
- [ ] Every layer has a named force it enforces, not a stylistic label.
- [ ] Tests exercise behavior through the public API without mocking internals.
- [ ] The concrete fallback was considered and rejected for a specific reason.

### Example

Task: "Let customers pay by card." Do not start with a payment framework.

```python
# first provider: concrete, readable, one file
class StripeGateway:
    def charge(self, amount_cents: int, token: str) -> ChargeId:
        response = self._client.charges.create(amount=amount_cents, source=token)
        return ChargeId(response.id)
```

When a second provider is actually integrated and callers select it from configuration, extract only the shared contract both providers already satisfy:

```python
class PaymentGateway(Protocol):
    def charge(self, amount_cents: int, token: str) -> ChargeId: ...

# two real implementations now exist
gateways: dict[str, PaymentGateway] = {"stripe": StripeGateway(...), "adyen": AdyenGateway(...)}
```

There is still no factory, no plugin registry, and no capability flags. Those wait for a third provider or a real caller that needs them.

## perf-profile-first

> Measure before optimizing: profile a real workload, fix the dominant cost, and re-measure to prove the gain. Load when code is slow, memory-heavy, or someone proposes a performance rewrite. Use when: When a user reports slowness or high memory use, before changing an algorithm or adding a cache, or when reviewing a pull request that claims a performance improvement. (v1.0.0; tags: performance, profiling, benchmarking, measurement)

Optimizing without measuring is guessing with extra confidence. The bottleneck is rarely where the intuition points, and the second bottleneck is usually created by the first "fix".

### The Rule

No optimization without a baseline and a profile. Fix the dominant cost the data shows, one change at a time, and re-measure the same workload. If you cannot show before and after numbers from a reproducible benchmark, you have not made it faster; you have made it different.

### Procedure

1. Define the workload and the user-visible metric: p50 or p95 latency, throughput, peak memory, query count, or payload size. Name the endpoint, command, or path and a realistic data size.
2. Record a baseline on unmodified code with a reproducible command, warmup, and several runs. Save the environment, dataset, and commit so the comparison is honest.
3. Profile to find the dominant cost: CPU profiler or sampling flame graph, allocation traces, query logs with `EXPLAIN ANALYZE`, tracing spans, or a bundle analyzer. Confirm how much total time the hotspot can possibly recover.
4. Write one hypothesis with an expected impact and choose the smallest fix: a better algorithm, removing an N+1 query, batching, adding an index, or caching with a known invalidation path. Avoid caches until the profile justifies one.
5. Make one change and run the correctness tests first. A faster wrong answer is not an optimization.
6. Re-run the identical benchmark several times and compare medians and spread, not your best run. Check whether the change moved cost to memory, database load, network calls, or another stage.
7. Keep the change only if the gain is material and worth its complexity. Record before and after, tradeoffs, and what remains slow. Revert experiments that did not help.

### Anti-patterns

- Micro-optimizing a loop that does not appear in the profile while the N+1 query dominates.
- Adding an unbounded cache or memoization with no invalidation story and no before measurement.
- Rewriting a service in a new framework before profiling the current one.
- Comparing runs on different datasets, machines, or warmup states.
- Reporting the single best run, or a percentage with no absolute numbers.
- Making code async when the time is spent in CPU-bound Python or a synchronous database call.
- Ignoring memory, lock contention, or downstream load that the "optimization" shifted elsewhere.

### Checklist

- [ ] The workload, data size, and user-visible metric are defined.
- [ ] A reproducible baseline with several runs is recorded before editing.
- [ ] A profile or query plan identifies the dominant cost.
- [ ] The hypothesis and expected impact were written before the change.
- [ ] The fix is the smallest change that addresses the measured hotspot.
- [ ] Correctness tests pass after the change.
- [ ] The same benchmark was re-run multiple times and results include variance.
- [ ] Before and after numbers plus tradeoffs are reported; unhelpful changes were reverted.

### Example

Report: `GET /reports/monthly` takes 1.3 s at p95 and times out in the dashboard.

```text
Baseline (20 runs, 50,000 orders, same dataset):
  p50 = 1180 ms, p95 = 1320 ms, SQL queries/request = 412
Profile (cProfile + query log):
  71% of wall time in order_loader: one SELECT per order -> N+1
Change (one commit):
  fetch orders and items in two batched queries, group items in a dict
After (same 20-run harness, same data):
  p50 = 142 ms, p95 = 181 ms, SQL queries/request = 3
Correctness: all 14 report tests pass, totals identical to baseline fixture
```

The cache was never added. The measured hotspot was query count, and the report now includes absolute numbers, query counts, and the exact command used for both runs.

## plan-then-build

> Write a short, verifiable plan before editing multi-step work, then execute and update it as facts change. Load for features, refactors, migrations, or tasks over about 30 minutes. Use when: Before starting any task that touches multiple files, needs investigation first, involves a migration or refactor, or has more than one plausible implementation path. (v1.0.0; tags: planning, execution, features, process)

Most failed agent tasks do not fail at typing. They fail because the agent started editing before it knew what "done" meant or which files were involved.

### The Rule

No multi-step edit without a written plan that names the goal, the files, the steps, and the verification. Keep the plan as short as the work allows. Treat it as a contract you update when reality disagrees, not a prediction you defend after the code proves it wrong.

### Procedure

1. Clarify the goal, non-goals, constraints, and one observable success check. Ask the user only questions that block the design; make reasonable assumptions explicit for the rest.
2. Inspect enough of the codebase to ground the plan: entry points, existing patterns, tests, and the files likely to change.
3. Write an ordered plan of two to ten steps in dependency order. Name exact files or symbols and mark risky or unknown steps.
4. Give every milestone a verification: a test command, an end-to-end call, a lint or build, or a concrete artifact to inspect.
5. For risky, irreversible, or genuinely ambiguous choices, present the options and your recommendation before editing. Otherwise proceed without asking for permission to do the obvious.
6. Execute one step at a time. Run the nearest check after each step and mark it done only when the check passes. When a fact changes the plan, stop and revise the plan before continuing.
7. Before finishing, compare the result to the original goal and non-goals. Report deviations, anything unverified, and follow-ups.

### Anti-patterns

- Starting a forty-file refactor with no written steps and "exploring as we go".
- A plan with no verification, so every step is declared complete by optimism.
- Asking the user a dozen trivial questions instead of stating reasonable assumptions.
- Silently widening scope mid-task because another problem looked interesting.
- Writing a plan so detailed it is just the code, then treating it as unchangeable.
- Abandoning the plan after the first surprise without telling the user.
- Running an irreversible migration, drop, or force-push with no rollback step in the plan.

### Checklist

- [ ] The goal, non-goals, and observable success check are written.
- [ ] The plan is grounded in files and symbols I actually read.
- [ ] Steps are ordered by dependency and small enough to verify.
- [ ] Every step or milestone has a concrete verification.
- [ ] Risks, unknowns, and rollback for irreversible actions are named.
- [ ] The plan was updated when implementation facts changed.
- [ ] The final summary compares the result to the original plan and names deviations.

### Example

Task: "Add a CSV export option to the existing JSON reports endpoint."

```markdown
# Plan: CSV export for GET /reports/export

Goal: `GET /reports/export?format=csv` returns the same rows as JSON, with auth unchanged.
Non-goals: XLSX, background jobs, streaming for >100 MB files.

1. Read `api/reports.py`, auth dependency, and existing export tests. [done]
2. Add tests in `tests/test_reports_csv.py`: auth required, header row, commas/quotes/newlines escaped. [expect fail]
3. Add `format` query param (default `json`); implement CSV branch with stdlib `csv.writer`. [verify: new tests pass]
4. Add contract test proving default JSON response is byte-identical. [verify: old + new tests pass]
5. Update `docs/api.md` and changelog. [verify: command examples run]
6. Run full suite and lint; review diff scope. [verify: all green]

Risks: buffering large reports in memory; documented as a non-goal and follow-up issue.
Rollback: revert the two commits; no schema or data migration.
```

When step 3 reveals the report query is already streamed, update step 3's note and keep going. The plan changes; the definition of done does not.

## read-before-write

> Read the real implementation, callers, and tests before editing any line. Load at the start of tasks touching existing or unfamiliar code so you never patch from filenames or memory. Use when: When modifying a repository you have not fully read in this session, adding behavior to an existing function, or changing a symbol whose name looks self-explanatory. (v1.0.0; tags: reading, codebase, discovery, discipline)

Filenames are marketing. Tests are requirements. The code is the only source of truth, and in this session you have not read it yet.

### The Rule

Do not edit code you have not read in this session. Read the whole relevant file, search every caller of anything you will change, and check the tests before forming a plan. Names, stale docs, and memories of a similar repository are not evidence.

### Procedure

1. Locate the entry point with search instead of guessing. Start from the route, command, component, or test name in the request.
2. Read the entire file that owns the behavior, not only the lines around the requested change. Note its inputs, outputs, side effects, error handling, and invariants.
3. Search for all usages of every symbol you intend to change, including tests, templates, configuration, scripts, and dynamic references such as `getattr` or string-based registries.
4. Read the tests that cover the area. Treat assertions and fixtures as encoded requirements, even when the implementation looks wrong.
5. Check generated or vendored status before editing. If a file is produced by a tool, find the source and change that instead.
6. Summarize the facts you verified and the assumptions still open. Resolve open assumptions by reading more; only edit once none can change the design.
7. Match local conventions for naming, error handling, and structure. If you must break a convention, state why.

### Anti-patterns

- Patching a line based on a single search result without opening the surrounding function.
- Assuming a function is pure, synchronous, cached, or idempotent because its name suggests so.
- Adding a duplicate helper because you did not search for an existing one under a different name.
- Reconstructing an API signature from memory instead of opening the definition.
- Ignoring an existing test because it "looks outdated" rather than understanding what it protects.
- Editing a generated file, lockfile, or vendored directory directly.
- Declaring a symbol unused without checking every caller and reference format.

### Checklist

- [ ] I read the complete owning file, not just a snippet.
- [ ] I searched every call site of every symbol I plan to change.
- [ ] I read the relevant tests, fixtures, and configuration.
- [ ] I confirmed whether the target file is generated or vendored.
- [ ] I wrote down invariants and resolved uncertainties before editing.
- [ ] My change matches the local conventions I observed.
- [ ] I can explain what the existing code does without looking at my notes.

### Example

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

## refactor-without-breaking

> Change structure while preserving behavior: lock behavior with tests, move in small verified steps, and separate refactoring from feature work. Load before renaming, extracting, moving modules, or restructuring code. Use when: Before renaming symbols, extracting functions, moving modules, introducing parameter objects, or cleaning up code, especially when test coverage in the area is thin or the code is shared. (v1.0.0; tags: refactoring, tests, behavior, safety)

A refactor that changes behavior is not a refactor. It is a feature or a bug fix hiding inside a structural change, where nobody thinks to look for it.

### The Rule

Refactoring means observable behavior is unchanged. If behavior changes, that is a bug fix or feature and belongs in a separate change. Tests are the safety net; when coverage is thin, add characterization tests that pin current behavior before moving anything.

### Procedure

1. Define the scope and the behavior that must not change: return values, error types and messages, side-effect order, output formatting, public API, and performance characteristics that callers rely on.
2. Establish the safety net. Run the existing tests and record the baseline. Add characterization tests for untested behavior around the target, including edge cases, before editing production code.
3. Choose one named, mechanical refactor at a time: rename, extract function, inline variable, move module, introduce parameter object, or replace conditional with polymorphism only where it pays.
4. Apply the smallest step, then compile and run the relevant tests. Keep each step green before starting the next one.
5. Update every reference with search or tooling: callers, tests, docs, templates, config, dynamic imports, and serialized names. Do not leave aliases unless compatibility requires them.
6. Keep formatting, renames, and logic edits in separate steps or commits so a diff can be read mechanically. If a public API changes, add the compatibility or deprecation layer as its own step.
7. Run the full relevant suite at the end. Compare the final diff and confirm no feature or bug fix slipped in; split it out if one did.

### Anti-patterns

- Calling a rewrite a "refactor" while quietly fixing bugs, changing output order, or altering error handling.
- Starting a large restructuring with no tests and no characterization of current behavior.
- Editing tests to match new behavior when the task was supposed to preserve behavior.
- One giant step that renames, moves, and edits logic in the same diff.
- Renaming a public symbol or module without searching dynamic imports, templates, config, and docs.
- Deleting "dead" code without checking runtime references and feature flags.
- Reordering side effects while extracting a function, changing when I/O or errors happen.

### Checklist

- [ ] The scope and invariants that must stay identical are written down.
- [ ] The existing test suite passed before any refactor edit.
- [ ] Characterization tests cover the touched behavior that lacked tests.
- [ ] Each step is one mechanical refactor and keeps tests green.
- [ ] Every reference to moved or renamed symbols was updated.
- [ ] No feature, bug fix, or unrelated formatting is mixed into the refactor.
- [ ] Public behavior is preserved, or an explicit compatibility step exists.

### Example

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

## root-cause-first

> Trace every bug to a verified root cause before editing. Load when debugging a failure, flaky test, regression, or unexplained output so you fix the cause, not the symptom. Use when: When something is broken, throwing, returning wrong data, or failing intermittently, especially if a quick guard, retry, sleep, or try/except looks tempting. (v1.0.0; tags: debugging, root-cause, bugs, reliability)

A symptom patch buys quiet, not correctness. The error will return through the same hole wearing a different stack trace.

### The Rule

No fix without a causal chain. Reproduce the failure, trace it to the first wrong value or state, and prove why that state occurred before changing production code. A change that only hides the error is a second bug borrowed against the first.

### Procedure

1. Reproduce the failure with the smallest command, input, or test that still shows it. Capture the exact expected and actual result, including environment details that matter.
2. Read the full stack trace and the code around every frame you own. Identify the earliest point where reality diverges from the intended contract; later failures are consequences, not causes.
3. Write one falsifiable hypothesis in the form "X happens because Y is Z" and predict what you should observe if it is true. Test it with a targeted log, breakpoint, or assertion before editing.
4. Explain the complete chain: what triggered the bad state, why nothing caught it earlier, and why the symptom appears where it does. If you cannot finish that sentence, keep tracing.
5. Search for other paths that share the same cause, including sibling handlers, callers, and tests.
6. Fix the cause at its source. Add a regression test that fails on the old behavior and passes on the new one.
7. Re-run the original reproduction, the full relevant suite, and the new test. Remove every temporary log and debug hook.

### Anti-patterns

- Wrapping the failing call in `try/except` and returning a default so the error disappears.
- Adding a retry loop, a `sleep`, or a wider timeout to mask a race or a leaked resource.
- Loosening or deleting an assertion so the test matches the buggy output.
- Editing only the line named in the traceback without reading its callers and callees.
- Declaring a fix without predicting its effect or reproducing the original failure afterward.
- Spraying defensive `None` checks everywhere instead of finding why the value was missing.

### Checklist

- [ ] The failure was reproduced before any code changed, with exact output recorded.
- [ ] The causal chain is written in one or two sentences with evidence for each link.
- [ ] The leading hypothesis was tested before editing.
- [ ] The fix lands at the first faulty state, not at the visible crash site.
- [ ] A regression test fails on the previous code and passes on the fix.
- [ ] The original reproduction and the relevant test suite pass.
- [ ] Temporary diagnostics and overly broad guards were removed.

### Example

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

## security-review

> Review code for exploitable flaws before shipping: trust boundaries, injection, authz, secrets, and unsafe defaults. Load when touching auth, input parsing, file/network I/O, HTML, or dependencies. Use when: When changing authentication or authorization, request parsing, SQL or shell commands, HTML or Markdown rendering, file paths and uploads, outbound requests, webhooks, CI config, secrets handling, or dependencies. (v1.0.0; tags: security, review, auth, owasp)

Security bugs rarely look like bugs in the diff. They look like convenient shortcuts that work perfectly for honest input.

### The Rule

Trust nothing that crosses a boundary. Validate input on arrival, authorize every action on the server against the specific object, encode output for its sink, and keep secrets out of code, logs, prompts, and error messages. A security review names the exploit, not just the smell.

### Procedure

1. Map the entry points and assets in scope: routes, forms, uploads, webhooks, queue messages, CLI arguments, file parsers, rendered HTML, LLM outputs, and CI workflows.
2. Trace untrusted data from source to sink: SQL or raw queries, shells, templates, HTML and JavaScript, file paths, URLs and redirects, deserialization, `eval`, archive extraction, and tool calls made by an agent.
3. Check authentication and authorization on every handler and query: default deny, server-side enforcement, object ownership and tenant scoping, and no trust in client-supplied roles, prices, or IDs.
4. Check secrets and configuration: no credentials, tokens, or personal data in the diff, logs, prompts, or error bodies; secure defaults; certificate verification left on; least-privilege tokens.
5. Check platform controls: CSRF, CORS, cookie flags, security headers, upload size and type limits, path confinement, SSRF allowlists, rate limits, and dependency or lockfile changes.
6. Write each finding as location, exploit scenario, severity, smallest fix, and a regression test. Separate merge blockers from optional hardening.
7. Fix blockers, add tests that fail before the fix, and re-run them. Never trade security for convenience without an explicit, documented decision from the owner.

### Anti-patterns

- Building SQL, shell commands, LDAP filters, or HTML by concatenating input into strings.
- `shell=True`, `eval`, `pickle.loads`, or unsafe YAML load on untrusted data.
- Joining a user-supplied filename to an upload directory without resolving and confining the path.
- Checking roles only in the browser, or fetching objects by ID without checking ownership.
- Committing `.env` files, API keys, private keys, or tokens, or printing them in debug logs.
- Disabling TLS verification, opening CORS to `*` with credentials, or returning stack traces to clients.
- Rendering model or Markdown output as raw HTML without sanitization, or fetching user-provided URLs with no SSRF limits.

### Checklist

- [ ] I mapped every entry point in the change and the assets behind it.
- [ ] Untrusted data reaching SQL, shell, HTML, paths, URLs, or templates is parameterized, encoded, or allowlisted.
- [ ] Every object access checks authorization on the server, including tenant or owner scope.
- [ ] No secrets, tokens, or personal data appear in code, logs, prompts, or errors.
- [ ] File uploads and paths are size-limited, type-checked, and confined to an allowed root.
- [ ] New dependencies, workflows, and permissions were reviewed for supply-chain risk.
- [ ] Each finding includes an exploit scenario and a regression test.
- [ ] Blocking findings are fixed; no risky shortcut ships as a silent compromise.

### Example

Vulnerable file download endpoint:

```python
@app.get("/files")
def get_file(name: str):
    return Path(UPLOADS, name).read_text()  # name=../../etc/passwd escapes
```

Hardened version with confinement and object-level authorization:

```python
UPLOAD_ROOT = Path(UPLOADS).resolve()

@app.get("/files")
def get_file(name: str, user: User = Depends(current_user)):
    target = (UPLOAD_ROOT / name).resolve()
    if not target.is_relative_to(UPLOAD_ROOT) or not target.is_file():
        abort(404)  # no existence oracle outside the root
    if not can_read(user, target):
        abort(403)
    return send_file(target)
```

Tests cover `name=../secret.txt`, URL-encoded traversal, a valid file owned by the caller, and a valid file owned by another tenant. The review comment names the exploit instead of saying "sanitize input".

## ship-checklist

> Run the final pre-ship gate: scope verified, tests and lint green, docs updated, rollout and rollback ready, and monitoring named. Load right before opening a PR, merging, tagging, or deploying. Use when: Immediately before opening a pull request, merging to main, cutting a release, or deploying to production, and when deciding whether work is truly ready to hand off. (v1.0.0; tags: release, checklist, shipping, deployment)

The last five minutes before merge are the cheapest place to catch a missing migration, a stale generated file, or an untested claim. Use them.

### The Rule

Shipping is a verified state, not a feeling. Nothing ships until its verification is green after the last edit, its failure mode is observable, and someone can undo it. If anything is unverified, say so before merge, not after.

### Procedure

1. Freeze scope. Compare the full diff to the ticket and remove stray files, debug output, dead experiments, and commented code. Confirm no secrets are present and generated files are current (for this repository that includes `skills.json`).
2. Run the full gate on the final code: tests, lint, type checks, format checks, and build or package steps when they exist. Record the exact commands and results. Fix failures or stop and report them; do not skip them quietly.
3. Exercise the changed boundary end to end: invoke the CLI, call the route, render the component, or dry-run the migration against realistic input. Mocked unit tests do not prove wiring.
4. Update docs, changelog, version, examples, and indexes in the same change. Run the commands in the quickstart or examples to make sure they still work.
5. Write rollout notes: deploy order, feature flag or default, required migrations or backfills, config changes, monitoring signals, dashboards, and thresholds that trigger rollback.
6. Write the rollback: exact steps such as flag off, revert a specific commit, or restore data, who decides, and what data could be lost. If rollback is impossible, state that and get explicit acceptance before proceeding.
7. Read the final diff and CI status once more. Hand off a summary: what changed, verification with observed output, rollout and rollback, known risks, and follow-ups. Only then merge, tag, or deploy.

### Anti-patterns

- Merging with a failing or skipped CI job that nobody has explained.
- Reporting a green local run from before the last edit.
- Shipping behavior changes with no changelog, migration note, or version bump when the project expects one.
- A risky change with no feature flag, rollback step, or monitoring.
- Ignoring generated-file drift, such as a stale `skills.json` index, after a green test run.
- Leaving debug prints, dead feature flags, commented-out code, or `TODO` stubs in the diff.
- Force-pushing or disabling a check to make the gate green.
- Handing off a summary that lists changes but not what was verified or what remains risky.

### Checklist

- [ ] Scope matches the ticket and the diff contains no debug or stray files.
- [ ] The full test, lint, and build gate ran after the final edit and is green.
- [ ] An end-to-end check of the changed boundary was run and recorded.
- [ ] Docs, changelog, version, examples, and generated indexes are current.
- [ ] Rollout order, flags, and monitoring signals are written down.
- [ ] Rollback steps or an explicit no-rollback acceptance exist.
- [ ] CI is green and the final diff was re-read.
- [ ] Handoff states changes, verification, risks, and follow-ups.

### Example

A pull request handoff comment ready for review:

```markdown
## What changed
- Add `format=csv` to `GET /reports/monthly`; JSON remains the default.
- Add CSV escaping/auth tests and update `docs/api.md` and changelog.

## Verification (after final edit)
- `python -m unittest discover -s tests` -> 34 tests, OK
- `python -m keel lint` -> passed, 20 skills, 0 errors, skills.json in sync
- `curl -s -o /tmp/r.csv -w "%{http_code} %{content_type}" .../reports/monthly?format=csv`
  -> 200 text/csv; response has header + 3 rows, quoted comma preserved
- JSON contract test: response identical to baseline fixture

## Rollout / rollback
- No migration or config change. Standard deploy.
- Rollback: revert commit 4f2c1ab (additive route branch only).

## Risks / follow-ups
- Rows buffer in memory; fine under the 1,000-row cap. Follow-up #482 for streaming.
```

A reviewer can approve or challenge specific claims. If the CSV `curl` had returned 500, or the full suite had not been rerun after the docs edit, this block would not be written yet.

## test-before-claim

> Never claim fixed, passing, or done without running the check that proves it and reporting exact output. Load before declaring work complete or summarizing verification. Use when: Before writing a final summary, saying tests pass, marking a task done, handing work to a reviewer, or claiming a bug is fixed. (v1.0.0; tags: verification, tests, honesty, reporting)

"Should pass now" is a guess wearing a completion badge. Users cannot see your confidence; they can only rerun your claims.

### The Rule

A statement about code has the status of a guess until a command run in this session proves it. Run checks after the final edit, read the exit code and full output, and report exactly what ran, what passed, and what did not run. Never fabricate, extrapolate, or round up a result.

### Procedure

1. Before writing your final message, list every claim you intend to make: it compiles, tests pass, the bug is fixed, the command exits cleanly, the page renders, the lint is clean.
2. Choose the cheapest direct check for each claim. Prefer a single automated test over an end-to-end run, and an end-to-end run over manual reasoning.
3. Run each command after your last code or configuration edit. Do not reuse output from before the final change.
4. Read the complete output and the exit code. Check that the expected tests actually ran and were not skipped, deselected, or silently filtered.
5. For a bug fix, confirm the regression test fails without the fix when feasible, so you know it tests the bug and not just the weather.
6. If a check cannot run in this environment, say so plainly and name exactly which part is unverified. Never simulate an output or present an old run as current.
7. Summarize with the command and its observed result. Keep "verified" and "not verified" visibly separate.

### Anti-patterns

- "Done. Tests should pass now." with no test command executed after the last edit.
- Running the suite before a final tweak and reporting the earlier green result.
- Piping a failing command through `|| true`, `head`, or a filter that hides its exit status.
- Reporting one failing test as "probably unrelated" without showing its output or checking.
- Claiming manual verification without naming what was checked and what happened.
- Asking the user to test something you could have run yourself.
- Describing skipped or unavailable tests as passing because the code "obviously works".

### Checklist

- [ ] Every verification command ran after the final edit.
- [ ] I saw each exit code and read the complete output.
- [ ] I confirmed the tests I cite actually ran and were not skipped.
- [ ] The bug fix has a regression test, and I know it fails without the fix.
- [ ] Unrun, skipped, or blocked checks are named explicitly.
- [ ] My summary pairs each claim with its command and observed result.
- [ ] No phrase like "should pass", "probably fine", or "tested mentally" appears.

### Example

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

<!-- keel-skills:end -->
