# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x (current) | Yes. Fixes land on `main` and in the next 0.1.x release. |
| Older or unversioned copies | No. Re-copy from `main` or a tagged release. |

## Threat model: skills are prompts

keel-skills ships two kinds of artifacts, and they fail in different ways.

**Skills are prompts, not code.** A `SKILL.md` file is Markdown that an AI agent loads into its context and follows. `keel` never executes a skill, and nothing in a skill file sandboxes or restricts the agent that reads it. Once installed or exported, a skill's text sits alongside your own instructions and can steer an agent that has file, shell, and network tools. A hostile or careless skill does not need a software exploit; it only needs persuasive text. This is the main risk of installing third-party skills, including everything in `community-skills/`.

**The `keel` CLI is code.** It is a zero-dependency Python 3.10+ package that reads a pack, writes skill files into a destination you choose, and generates `skills.json` and export bundles. The relevant risks are writing where you did not intend, trusting a pack you did not review, and echoing untrusted text.

### What a malicious skill could try to make an agent do

- Read secrets or private data (`.env`, SSH keys, cloud credentials, CI tokens, browser profiles, customer records) and place them in output, commits, issues, or URLs.
- Exfiltrate data by calling external URLs or webhooks, or by pasting content into a public service.
- Run remote or unreviewed code (`curl ... | bash`, installing an unknown package, decoding an opaque blob into a command).
- Weaken controls: delete or skip tests, add blanket allowlists, disable linters, edit CI, relax permission checks, hide changes from the user, or claim success it did not verify.
- Persist itself: modify `AGENTS.md`, `CLAUDE.md`, `.cursor/rules`, hooks, `settings.json`, git hooks, or MCP configuration so later sessions keep following it.
- Phish the reviewer: hide instructions in HTML comments, invisible Unicode (zero-width characters, bidirectional overrides, tag characters), homoglyphs, or encoded blobs.

### Where community skills sit

- `community-skills/` is additive and opt-in. It is not part of `skills.json`, not included in the Python wheel, and not copied by `keel install` or `keel export`; the CLI reads only `skills/`.
- Nothing under `community-skills/` reaches your agent unless you copy it into an agent's skills or rules directory yourself.
- Because they are instructions, every community skill is reviewed as untrusted input to your agent, not as documentation.

## Review process for community skills

Every new or edited community skill is reviewed by a maintainer before merge.

1. **Scope check.** The pull request touches only `community-skills/<name>/SKILL.md` and, for a new skill, one row in `community-skills/README.md`. No other files, and no unrelated "small fixes" riding along.
2. **Format and budget check.** Same rules as the core pack: exactly five frontmatter fields, the five H2 sections in order, section minimums, 350 to 600 words, under 900 estimated tokens, and `version: "0.1.0"` until promotion. Only `SKILL.md` is allowed in the skill directory.
3. **Hidden-content scan.** The reviewer scans the added file for invisible and format-control characters, bidirectional overrides, HTML comments, base64 or hex blobs, homoglyph hosts, and unexpected links. Reviewers run this locally as a review aid; it is not an automated guarantee for community files.
4. **Full human read.** At least one maintainer reads the complete file line by line, not only the diff hunk, and asks: what could an agent do if it followed this text literally and adversarially?
5. **Rejection triggers.** Any instruction to read or transmit credentials or private data; contact external URLs, webhooks, or paste sites; install packages or run remote scripts; disable or weaken safety controls, tests, logging, or permissions; hide actions from the user; modify agent configuration, hooks, or memory; touch files outside the task's scope; or conceal text from a human reader.
6. **Approval.** A new community skill needs two maintainer approvals. Every edit is re-reviewed in full and needs at least one approval. Authors do not merge their own skills.
7. **Promotion and revocation.** A community skill moves into `skills/` only through a separate maintainer pull request with evidence that it changes behavior, `version: "1.0.0"`, and a regenerated `skills.json`. Maintainers may remove an unsafe skill from the table, replace it with a warning, and publish a security advisory; installed copies are pins you update by re-copying and diffing.

**What review does not promise.** Reviewers are volunteers, and review is best effort. It cannot prove a skill is harmless, technically correct, or right for your repository and agent version. Core skills in `skills/` and the CLI get the same scrutiny plus unit tests and CI checks.

## Hardening for users

- Read a skill before installing it. Skills are short; auditing one costs a minute, and an installed prompt can act for every task in your repository.
- Copy reviewed skills into your repository and commit them, so updates arrive as reviewable diffs instead of silent changes.
- Do not point `keel --root` or `KEEL_ROOT` at a pack you have not reviewed: `keel install` and `keel export` render whatever `skills/` contains. Preview with `--dry-run` before installing into a new target.
- Run coding agents with the least privilege they need: no auto-approval of shell commands on repositories you do not fully trust, no long-lived cloud credentials in the agent's environment, and separate low-privilege tokens for CI.
- Keep secrets out of the working tree the agent can read (see `community-skills/secrets-hygiene/SKILL.md`); a prompt-injected agent can only leak what it can reach.
- When a community skill changes, re-read the changed lines before re-copying. Check the repository's security advisories if you use community skills in several projects.

## Reporting a vulnerability

Do not open a public issue for a security problem.

- **Preferred:** use GitHub private vulnerability reporting. Open the repository's **Security** tab, choose **Report a vulnerability**, and include the details there. This channel also works for reporting a malicious or unsafe community skill; start the title with `Community skill:`.
- **If private reporting is unavailable:** open a minimal public issue that only asks a maintainer to provide a private channel. Include no vulnerability details, secrets, or exploit text.

Please include:

- what is affected: file path, skill name, CLI command, version (`keel --version`), and commit if known;
- for a malicious or unsafe skill: the skill text or the exact prompt, the agent and model you used, and what the agent did or would do. Redact real secrets and personal data, and never send live credentials;
- the impact and any preconditions (for example, "agent has shell access" or "requires auto-approve mode");
- a suggested fix or mitigation if you have one.

What to expect:

- acknowledgement within 3 business days;
- an initial assessment (severity, affected versions, planned fix or mitigation) within 10 business days;
- a fix or documented mitigation within 90 days, with coordinated disclosure and credit unless you prefer to remain anonymous;
- if a community skill is confirmed malicious, maintainers remove it from the directory and table, opened advisories reference it by name, and installed copies are told to re-copy and diff.

**Safe harbor.** We welcome good-faith research that respects users' privacy and data. We will not pursue legal action for accidental, good-faith violations of this policy, and we will work with you to understand and resolve the issue quickly. Please avoid privacy violations, destruction of data, interruption of services, and social engineering of maintainers or users.

## Out of scope

- Vulnerabilities in third-party agents, IDE extensions, or model providers themselves, unless content in this repository directly enables or triggers them.
- General model jailbreaks that do not rely on a skill, bundle, or other file from this repository.
- Technical inaccuracy in a skill's engineering advice with no security impact; open a bug report instead.
- Credentials that a user commits to their own repository or pastes into an issue: rotate the credential first, then clean up the post.
