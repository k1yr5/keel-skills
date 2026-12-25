---
name: security-review
description: "Review code for exploitable flaws before shipping: trust boundaries, injection, authz, secrets, and unsafe defaults. Load when touching auth, input parsing, file/network I/O, HTML, or dependencies."
when_to_use: "When changing authentication or authorization, request parsing, SQL or shell commands, HTML or Markdown rendering, file paths and uploads, outbound requests, webhooks, CI config, secrets handling, or dependencies."
tags: [security, review, auth, owasp]
version: 1.0.0
---

# Security Review

Security bugs rarely look like bugs in the diff. They look like convenient shortcuts that work perfectly for honest input.

## The Rule

Trust nothing that crosses a boundary. Validate input on arrival, authorize every action on the server against the specific object, encode output for its sink, and keep secrets out of code, logs, prompts, and error messages. A security review names the exploit, not just the smell.

## Procedure

1. Map the entry points and assets in scope: routes, forms, uploads, webhooks, queue messages, CLI arguments, file parsers, rendered HTML, LLM outputs, and CI workflows.
2. Trace untrusted data from source to sink: SQL or raw queries, shells, templates, HTML and JavaScript, file paths, URLs and redirects, deserialization, `eval`, archive extraction, and tool calls made by an agent.
3. Check authentication and authorization on every handler and query: default deny, server-side enforcement, object ownership and tenant scoping, and no trust in client-supplied roles, prices, or IDs.
4. Check secrets and configuration: no credentials, tokens, or personal data in the diff, logs, prompts, or error bodies; secure defaults; certificate verification left on; least-privilege tokens.
5. Check platform controls: CSRF, CORS, cookie flags, security headers, upload size and type limits, path confinement, SSRF allowlists, rate limits, and dependency or lockfile changes.
6. Write each finding as location, exploit scenario, severity, smallest fix, and a regression test. Separate merge blockers from optional hardening.
7. Fix blockers, add tests that fail before the fix, and re-run them. Never trade security for convenience without an explicit, documented decision from the owner.

## Anti-patterns

- Building SQL, shell commands, LDAP filters, or HTML by concatenating input into strings.
- `shell=True`, `eval`, `pickle.loads`, or unsafe YAML load on untrusted data.
- Joining a user-supplied filename to an upload directory without resolving and confining the path.
- Checking roles only in the browser, or fetching objects by ID without checking ownership.
- Committing `.env` files, API keys, private keys, or tokens, or printing them in debug logs.
- Disabling TLS verification, opening CORS to `*` with credentials, or returning stack traces to clients.
- Rendering model or Markdown output as raw HTML without sanitization, or fetching user-provided URLs with no SSRF limits.

## Checklist

- [ ] I mapped every entry point in the change and the assets behind it.
- [ ] Untrusted data reaching SQL, shell, HTML, paths, URLs, or templates is parameterized, encoded, or allowlisted.
- [ ] Every object access checks authorization on the server, including tenant or owner scope.
- [ ] No secrets, tokens, or personal data appear in code, logs, prompts, or errors.
- [ ] File uploads and paths are size-limited, type-checked, and confined to an allowed root.
- [ ] New dependencies, workflows, and permissions were reviewed for supply-chain risk.
- [ ] Each finding includes an exploit scenario and a regression test.
- [ ] Blocking findings are fixed; no risky shortcut ships as a silent compromise.

## Example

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
