# 45-Second Demo Script

**Title:** Four skills. One command. No slop.
**Runtime:** 45.0 seconds
**Format:** 1920×1080, 30 or 60 fps, 16:9 (use `assets/banner.svg` and `assets/social-preview.svg` for the end card and thumbnail)
**Tone:** Dry, confident, a little amused. Show real output; do not oversell.

---

## Before you record

1. **Pack check.** From the repository root, run `python -m keel lint`. It should end with `0 errors`. If it does not, stop and fix the pack before recording.
2. **Console script.** The recorded commands use `keel`. Run `pip install .` once from the repository root (Python 3.10+) so `keel` is on your PATH, or substitute `python -m keel` in every terminal take; both are the same CLI.
3. **Demo repo.** Use a small service with an `/invoices` endpoint, a `listInvoices` function, and an existing `toCsv` helper. The prompt for both runs is: *"Add a CSV export button to the invoices page."*
4. **Record two real agent runs with the same model and prompt:**
   - **Without keel:** in a clean checkout with no keel skills installed, run the prompt. Save the diff and final summary. Note how many tests the agent actually ran.
   - **With keel:** run `python -m keel install lazy-senior-dev root-cause-first minimal-diff test-before-claim --target claude` in the demo repo, start a fresh session, run the same prompt. Save the diff and the agent's final message. Run the tests the agent cites so the terminal footage is real.
   - Do not stage a fake result. If the "with keel" run is 14 lines instead of 6, show 14 and change the caption. The numbers below (412 insertions, 9 files) come from the illustrative showcase and the current install dry run; use **your recording's real numbers** on the caption cards.
5. **Terminal setup.** 1920×1080, dark theme (background `#0B1118`, text `#E6EDF3`, teal `#5EEAD4`, red-orange `#FF6B57`), 22 pt Cascadia Code or JetBrains Mono, 110 columns, notifications off, secrets and personal paths out of frame. Clear scrollback.
6. **Pre-type commands** in a scratch buffer or use a macro so text lands cleanly; do not speed-type on camera.
7. **Assets.** Load `assets/social-preview.svg` as the thumbnail, `assets/banner.svg` for the 0:38 end card, and keep `assets/logo.svg` for a corner bug if desired.

---

## Shot list and voiceover

| Time | Duration | Visual | On-screen text | Voiceover |
| --- | --- | --- | --- | --- |
| **0:00–0:05** | 5s | Cold open on a dark terminal. The "without keel" branch scrolls its diff stat, then cuts hard to black. | `412 insertions` · `9 files` · `for a 4-line fix` | "Your agent just wrote 412 lines for a four-line fix. And called it tested." |
| **0:05–0:12** | 7s | Clean terminal, repo root. Type and run the install command. Let the four `wrote` lines and the summary land. Cut to a tight shot of the summary line. | `4 core skills` · `3,613 est. tokens` · `no hooks, no daemon` | "Four core skills. One command. No dependencies, no hooks, no daemon." |
| **0:12–0:18** | 6s | Split screen. Left panel labeled **WITHOUT KEEL**: a fast scroll through the huge diff, then the agent's "Done! I also added..." message. Stamp in the corner: `1 new dependency`. | `"All tests pass" — 1 of 9 test files` | "Same prompt. Same model. Without keel: a new subsystem and a victory lap." |
| **0:18–0:27** | 9s | Push in on the **WITH KEEL** side of the split: the small diff, then the agent's final message with its verification section. Cut to the terminal running the cited test file and showing `9 passed`. Hold 1.5s on the passing test line. | `root cause` → `minimal fix` → `test ran` · `receipts, not adjectives` | "With keel: a root cause, a minimal fix, and a test that actually ran. Every claim comes with a command and its output." |
| **0:27–0:34** | 7s | Terminal, clean. Run `keel lint`; zoom on the final summary line (`0 errors`, `skills.json in sync`). Quick cut to `keel stats`, highlighting the token columns. | `linted` · `measured` · `indexed` | "Every skill passes the same linter and stays inside a token budget. Measure the cost before you install." |
| **0:34–0:38** | 4s | Four-frame montage, one beat each: `--target claude`, `--target codex`, `--target cursor`, `keel export --target gemini` (pre-recorded, no waiting). Finish on a clean strip of the five agent names. | `Claude Code · Codex · Cursor · OpenCode · Gemini CLI` | "Claude Code, Codex, Cursor, OpenCode, Gemini CLI." |
| **0:38–0:45** | 7s | End card using `assets/banner.svg`: mark, `keel-skills` wordmark, tagline. Below it, the one-line install command. Small footer: `MIT · Python stdlib · no hooks, no daemons`. Fade to black on the last beat. | **keel-skills** — *Skills that stop your agent from writing slop.* | "Twenty-plus guardrails. Plain Markdown. Python stdlib. keel-skills. Skills that stop your agent from writing slop." |

**Timing check:** 5 + 7 + 6 + 9 + 7 + 4 + 7 = **45 seconds**. Word count is 101 words, about 135 words per minute, which leaves room to breathe.

---

## Voiceover script (clean read)

> Your agent just wrote 412 lines for a four-line fix. And called it tested.
>
> Four core skills. One command. No dependencies, no hooks, no daemon.
>
> Same prompt. Same model. Without keel: a new subsystem and a victory lap. With keel: a root cause, a minimal fix, and a test that actually ran. Every claim comes with a command and its output.
>
> Every skill passes the same linter and stays inside a token budget. Measure the cost before you install.
>
> Claude Code, Codex, Cursor, OpenCode, Gemini CLI.
>
> Twenty-plus guardrails. Plain Markdown. Python stdlib. keel-skills. Skills that stop your agent from writing slop.

*Remember: if your recorded diff is a different size, or the "with keel" run spans more than a small change, say the real numbers in the VO and match the captions.*

---

## Exact terminal commands and expected output

### 0:05 — install the four core skills

```bash
keel install lazy-senior-dev root-cause-first minimal-diff test-before-claim --target claude
```

Expected output (token counts are estimated by keel and may change as skills are edited):

```text
wrote .claude/skills/lazy-senior-dev/SKILL.md (842 est. tokens)
wrote .claude/skills/root-cause-first/SKILL.md (947 est. tokens)
wrote .claude/skills/minimal-diff/SKILL.md (907 est. tokens)
wrote .claude/skills/test-before-claim/SKILL.md (917 est. tokens)
Installed 4 skill(s) for target claude -> .claude/skills (3613 est. tokens)
```

### 0:19 — run the test the agent cited

Use the exact test command from your "with keel" agent's final message. The sample footage should show something like:

```bash
pytest tests/test_invoices.py -q
```

```text
9 passed in 0.31s
```

Do not show a test run that did not actually happen, and do not show `All tests pass` unless the full suite ran and passed.

### 0:27 — prove the pack's own discipline

```bash
keel lint
```

Expected final line (highlight this, not the full skill table; your token count may differ, but `0 errors` and `skills.json in sync` must be real):

```text
Lint passed: 20 skill(s), 0 errors, 0 warning(s), 20832 est. tokens; skills.json in sync
```

```bash
keel stats
```

Expected first lines (highlight the `Canonical` / `Body` columns):

```text
Keel stats: 20 skills | estimator: ceil(chars / 4), approximate

Skill token cost
Skill                       Canonical   Body  Desc chars  Version
...
```

### 0:34 — target montage

Pre-record these in separate takes, then cut one per beat. Use the `claude` install from 0:05 as the first beat (or pre-record a dry run for it), then:

```bash
keel install all --target codex --dest ~/demo --dry-run
keel install all --target cursor --dest ~/demo --dry-run
keel export --target gemini -o gemini-export-demo.md
```

Show only the target names and file destinations on screen. If you run the `gemini` export, delete `gemini-export-demo.md` afterward so it does not end up in a commit.

### 0:38 — end card

Use `assets/banner.svg` as the hero, or `assets/social-preview.svg` scaled to fit. Keep the command readable in a separate text layer:

```bash
keel install lazy-senior-dev root-cause-first minimal-diff test-before-claim --target claude
```

End-card copy:

> **keel-skills**
> Skills that stop your agent from writing slop.
> `keel install lazy-senior-dev root-cause-first minimal-diff test-before-claim --target claude`
> MIT · Python stdlib · no hooks, no daemons

---

## Production notes

- **Audio:** record VO close and dry; normalize to about −16 LUFS. Music: minimal pulse or soft tick at −24 dB under VO, rising only during the 0:18–0:27 hold and the final card. Cut music on the cold open cut at 0:05.
- **Cuts:** cut on the VO pauses at 0:05, 0:12, 0:18, 0:27, 0:34, and 0:38. The only held shot is the passing test line at ~0:25; give it 1.5 seconds so viewers can read it.
- **Text size:** captions must stay readable when the video is viewed at 640 px wide. Limit on-screen cards to six words per line; do not put terminal output behind the VO at small sizes.
- **No fake terminal windows.** Record the actual CLI. If a command is slow in your environment, pre-record and cut; do not type over a frozen frame.
- **Claims:** do not add benchmark numbers, star counts, or "works with every agent." Say "Claude Code, Codex, Cursor, OpenCode, Gemini CLI" and leave it there.
- **Captions:** ship an `.srt` matching the VO script verbatim. Use sentence case captions, max two lines, 37 characters per line.
- **Thumbnail:** place `assets/social-preview.svg` (1280×640) centered on a 1280×720 dark canvas and export a PNG, or let the video platform crop the 1280×640 SVG to 16:9. If you prefer a frame grab, use the split-screen moment around 0:20 with the caption "Same prompt. Same model."
- **If you need a shorter cut:** drop the 0:34 montage and shorten the linter VO to "Every skill is linted and measured." The result is 41 seconds; keep the end card at 7 seconds so the tagline lands.
