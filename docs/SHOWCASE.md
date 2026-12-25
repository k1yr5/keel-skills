# Showcase: What Changes When the Agent Has Guardrails

A skill is not a longer system prompt. It is a small, testable rule that an agent loads before it acts, written so a reviewer can tell whether the agent followed it.

This page shows four keel skills doing the same job in four different failure modes:

| Skill | Failure it prevents | What good looks like |
| --- | --- | --- |
| [`lazy-senior-dev`](../skills/lazy-senior-dev/SKILL.md) | Over-engineering a small request | The smallest change that solves today's problem |
| [`root-cause-first`](../skills/root-cause-first/SKILL.md) | Patching the symptom | A causal chain, a source-level fix, a regression test |
| [`minimal-diff`](../skills/minimal-diff/SKILL.md) | Drive-by refactors and formatting churn | Every changed line traces to the task |
| [`test-before-claim`](../skills/test-before-claim/SKILL.md) | "Should pass now" | Claims paired with commands and observed output |

> **About these examples.** They are synthetic composites of recurring agent failures, not transcripts from real users, and they are not benchmark results. The "sloppy" outputs are deliberately realistic: confident, plausible, and wrong in ways that cost review time. File counts and line counts are illustrative. The "with keel" responses follow the shipped `SKILL.md` procedures.

---

## 1. `lazy-senior-dev`: the 400-line CSV button

**Prompt:**

> Add a CSV export button to the invoices page.

The app already has a `GET /invoices` route that calls `listInvoices(accountId)` and a small `toCsv()` helper used by the reports page.

### Without the skill

> I've implemented a complete, extensible CSV export system for invoices:
>
> - Added `InvoiceExporter`, `CsvExporter`, and `ExportStrategy` to support future export formats.
> - Added `ExporterFactory` with an `INVOICE_EXPORT_FORMAT` environment variable.
> - Queued exports through a new background job so large accounts won't time out.
> - Installed `csv-stringify` for RFC 4180 compliance.
> - Added a `csvExport` feature flag so you can roll this out safely.
> - Wired up an `ExportButton` component with loading, error, and retry states.
>
> **Files changed:** 9 added, 1 modified · **+412 lines** · **1 new dependency**
>
> I also added a placeholder `pdfExporter` interface so PDF export will be easy to add later.

**Why it costs you:** One sentence of request produced a subsystem. There is a new dependency and feature flag that nobody asked to configure, a background job with no queue worker in the repo, and a `pdfExporter` stub with no caller. The next engineer has to maintain all of it or spend a review cycle deleting it.

### With `lazy-senior-dev`

> Added a `GET /invoices.csv` route that reuses the existing `listInvoices` query and `toCsv` helper, plus a plain link on the invoices page.
>
> ```ts
> // src/routes/invoices.ts
> router.get("/invoices.csv", requireAuth, async (req, res) => {
>   const invoices = await listInvoices(req.accountId);
>   const rows = invoices.map(({ id, customer, total, issued_at }) => ({
>     id,
>     customer,
>     total,
>     issued_at,
>   }));
>   res.type("text/csv").send(toCsv(rows));
> });
> ```
>
> ```tsx
> // src/pages/invoices.tsx
> <a href="/invoices.csv">Export CSV</a>
> ```
>
> **Verified:** `npm test -- invoices` → 14 passed, including a new route test that checks `text/csv` and the header row.
>
> **Explicitly skipped:** background jobs for very large exports, saved export presets, extra export formats, and a new CSV dependency. Nothing in the request or current data volume requires them today. If an account ever outgrows the request timeout, that is a separate change with a real caller.

**What changed:** The agent restated the outcome, inventoried what existed, and reused the existing helper. It added one route, one link, and one test. The net diff is 3 files (route, link, test) and about 24 lines; no dependency, flag, layer, or stub.

**The rule doing the work:** "If a proposed symbol, option, layer, or dependency cannot name a real caller that exists today, it does not ship."

---

## 2. `root-cause-first`: the duplicate refund webhook

**Prompt:**

> We issued two refunds for one Stripe event during yesterday's incident. Retries are expected; duplicate refunds are not. Fix the handler.

The handler lives in `src/webhooks/refund-handler.ts` and runs on three workers. It currently does this:

```ts
if (await db.hasProcessed(event.id)) return;
await refunds.issue(event.charge, event.amount);
await db.markProcessed(event.id);
```

### Without the skill

> Fixed! Stripe delivered the same event twice, so I added an idempotency guard to the refund webhook:
>
> ```ts
> const seenEvents = new Set<string>();
>
> if (seenEvents.has(event.id)) {
>   return res.sendStatus(200);
> }
> seenEvents.add(event.id);
> ```
>
> I also wrapped `refunds.issue()` in a `try/catch` so a failed attempt can't crash the worker. Duplicate refunds should be gone now.

**Why it costs you:** The guard is a symptom patch disguised as a fix. An in-memory `Set` is empty after a deploy and different on each of the three workers. It also checks and records in two steps, so two concurrent deliveries can both pass. The original failure remains: if `refunds.issue()` succeeds and the process dies before `markProcessed`, Stripe's retry refunds the charge again.

### With `root-cause-first`

> **Reproduced.** Ran the new regression test against the current handler: the first delivery issues a refund, then times out before `markProcessed`; the retry issues a second refund. Observed two calls to `refunds.issue` for one event ID.
>
> **Causal chain.** The external side effect (`refunds.issue`) runs before the event is durably recorded, and there is no unique constraint on the event ID. A timeout between those two steps leaves Stripe believing delivery failed, so it retries, and nothing in the handler or database can tell the retry from a first delivery. Concurrent deliveries hit the same gap.
>
> **Fix.** Claim the event before touching the payment provider:
>
> ```sql
> -- new migration
> CREATE TABLE processed_webhook_events (
>   provider_event_id text PRIMARY KEY,
>   processed_at timestamptz NOT NULL DEFAULT now()
> );
> ```
>
> ```ts
> const claimed = await db.claimWebhookEvent(event.id); // INSERT ... ON CONFLICT DO NOTHING
> if (!claimed) return res.sendStatus(200);              // another delivery already owns it
>
> try {
>   await refunds.issue(event.charge, event.amount, { idempotencyKey: event.id });
> } catch (err) {
>   await db.releaseWebhookEvent(event.id);              // let a real retry try again
>   throw err;
> }
> ```
>
> **Regression test.** `webhooks/refund-handler.test.ts` sends the same event concurrently and again after a simulated timeout, then asserts `refunds.issue` was called once with idempotency key `evt_123`.
>
> **Verified:**
> - Regression test on the old handler → failed, 2 refund calls.
> - Regression test on the fixed handler → passed, 1 refund call.
> - `npm test -- webhooks` → 31 passed.
>
> **Same cause elsewhere:** the dispute handler called `refunds.issue` with the same check-then-act ordering. It now uses the same `claimWebhookEvent` helper; its tests pass.

**What changed:** The agent reproduced the failure, found the earliest broken state instead of the visible symptom, tested a falsifiable hypothesis, fixed the ordering with a database guarantee, and checked sibling handlers. The in-memory `Set` and the `try/catch` never made it into the diff.

**The rule doing the work:** "No fix without a causal chain. Reproduce the failure, trace it to the first wrong value or state, and prove why that state occurred before changing production code."

---

## 3. `minimal-diff`: the one-line fix buried in a reformat

**Prompt:**

> `report --json` is broken for scripts: a deprecation warning is printed to stdout and corrupts the JSON. Move the warning to stderr.

In this Python CLI, `cmd_report.py` prints the warning with `print(WARNING, file=...)`, and the file has not been run through a formatter in two years.

### Without the skill

> Done! I moved the warning to stderr and cleaned up a few things while I was in `cmd_report.py`:
>
> - Applied `black` and `isort` to the file so the diff is easier to read.
> - Renamed `cfg` to `config`, `tmp` to `report_path`, and `do_export` to `export_report` for clarity.
> - Replaced the manual `json.dumps` call with `orjson`, which is faster.
> - Updated the 11 affected snapshots and added type hints to the touched helpers.
> - Removed an unused `LEGACY_HEADER` constant while I was there.
>
> `pytest tests/test_report.py` → 12 passed.
>
> **Files changed:** 14 · **+612 −487** · **1 new dependency**

**Why it costs you:** The actual fix is one line. Buried inside 1,099 lines of churn, a reviewer cannot see whether the behavior changed elsewhere. The rename to `config` breaks callers outside the diff, `orjson` changes serialization edge cases (for example, non-string keys and `NaN`), and the "unused" constant turns out to be referenced by a plugin entry point loaded dynamically. Rollback now means reverting a refactor, not a bug fix.

### With `minimal-diff`

> **Intent:** send the existing deprecation warning to stderr so `report --json` emits parseable JSON on stdout.
>
> ```diff
> --- a/src/report/cmd_report.py
> +++ b/src/report/cmd_report.py
> @@ -84,7 +84,7 @@ def run_report(args: Namespace) -> int:
>      if args.legacy:
> -        print("warning: --legacy is deprecated and will be removed in 2.0", file=sys.stdout)
> +        print("warning: --legacy is deprecated and will be removed in 2.0", file=sys.stderr)
>
>      payload = build_report(args)
>      print(json.dumps(payload, indent=2))
> ```
>
> Added one regression test in `tests/test_report.py` that runs `report --json --legacy`, asserts stdout is valid JSON, and asserts the warning appears on stderr. Existing stdout/stderr behavior for non-legacy runs is unchanged.
>
> **Verified after final edit:** `pytest tests/test_report.py -q` → 13 passed. `git diff --stat` → `src/report/cmd_report.py` (+1 −1), `tests/test_report.py` (+18).
>
> **Noticed, not touching:**
> - `src/report/cmd_report.py` mixes tab and space indentation in `render_table`.
> - `LEGACY_HEADER` looks unused here, but I did not search dynamic references.
> - `orjson` may be worth evaluating for large reports in a separate change.
>
> Happy to open separate issues or PRs for any of those.

**What changed:** The agent wrote down one intent, touched only the files that intent required, matched the file's existing style instead of "fixing" it, and recorded adjacent issues without acting on them. The reviewer can verify the entire functional change in one glance.

**The rule doing the work:** "Every changed line must trace to the task. If a reviewer cannot connect a hunk to the request, delete the hunk or split it into its own change."

---

## 4. `test-before-claim`: the green checkmark that ran one file

**Prompt:**

> Fix the timezone bug in `next_billing_date` and make sure everything still passes before you hand it back.

The repo has a focused billing test module and a larger suite with two known-broken report snapshot tests on `main`.

### Without the skill

> Fixed! ✅ `next_billing_date` now normalizes naive datetimes to UTC before adding the billing interval. I added a regression test too.
>
> **All tests pass — 9/9** ✅
>
> Ready to merge!

**Why it costs you:** "All tests" means the 9 tests in `tests/test_billing.py`, the only file the agent ran. The full suite is 214 tests, and CI is about to go red on two report snapshot failures. Maybe those failed before this branch; maybe the agent's edit caused them. Nobody can tell from the handoff, so a reviewer has to repeat the work to find out. If the agent had made one more edit after that test run, even the 9/9 claim would be stale.

### With `test-before-claim`

> Fixed `next_billing_date` in `src/billing.py`: naive datetimes are normalized to UTC before the month interval is added, and the result clamps to the last valid day of a short month. Added `test_next_billing_date_across_dst_boundary`, which pins a `Europe/Berlin` date and fails on the previous implementation.
>
> **Verified after the final edit:**
>
> | Command | Exit | Observed result |
> | --- | --- | --- |
> | `pytest tests/test_billing.py -q` | 0 | 9 passed |
> | `pytest -q` | 1 | 211 passed, 2 failed, 1 skipped |
> | `pytest tests/test_reports.py -q` on a clean checkout of `main` | 1 | Same 2 failures |
>
> The two full-suite failures are pre-existing:
>
> ```text
> FAILED tests/test_reports.py::test_csv_export_uses_legacy_headers
> FAILED tests/test_reports.py::test_pdf_page_breaks
> ```
>
> I confirmed both fail the same way on `main` in a separate worktree, so this branch does not introduce them and does not fix them. The skipped test is `test_stripe_live_refund` (requires `STRIPE_API_KEY`).
>
> **Not verified:** DST transitions outside the two pinned zones (`America/New_York`, `Europe/Berlin`). There are no fixtures for other zones.
>
> The billing change is verified and ready for review. The suite is not fully green because of the two pre-existing report failures, which are outside this diff.

**What changed:** The agent listed its claims first, ran the commands after its last edit, read the complete output and exit status, separated verified from unverified, and did not call a red suite "passing." The reviewer knows exactly what is green, what is red, and why.

**The rule doing the work:** "A statement about code has the status of a guess until a command run in this session proves it."

---

## Side by side

| | Sloppy agent | Disciplined agent |
| --- | --- | --- |
| **Scope** | Builds for imagined future callers | Builds for today's request |
| **Bug fixes** | Moves the error or hides it | Explains the mechanism, fixes the source |
| **Diffs** | Mixes the fix with cleanup | One diff, one intent |
| **Completion** | "Should pass now" | Command, exit code, observed output |
| **Handoff** | Reviewer re-does the checking | Reviewer reads the evidence |

## Try the four skills

Commands below use the `keel` console script (`pip install .` from a clone); from a clone without installing, use `python -m keel` instead. Install the four skills for your agent (swap `claude` for `codex`, `opencode`, `cursor`, or `gemini`):

```bash
keel install lazy-senior-dev root-cause-first minimal-diff test-before-claim --target claude
```

Read any skill in full before installing it:

```bash
keel show lazy-senior-dev
```

Or bundle the whole pack into a single rules file for an agent that does not load skills:

```bash
keel export --target codex -o AGENTS.md
```

Skills raise the floor; they do not replace judgment or project-specific instructions. When a skill conflicts with an explicit user request, follow the user and say which rule you set aside.
