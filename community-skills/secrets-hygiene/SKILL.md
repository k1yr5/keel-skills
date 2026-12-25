---
name: secrets-hygiene
description: Keep credentials out of source, logs, and diffs, and respond to a leak by rotating first instead of rewriting history and hoping.
when_to_use: Adding configuration, CI workflows, environment files, API clients, logging, or test fixtures, or responding to a suspected credential leak.
tags: [security, secrets, credentials, git, ci]
version: "0.1.0"
---

# Secrets Hygiene

A committed secret is a published secret; any credential exposed in a commit, log line, or build artifact is compromised.

## The Rule

Secrets live only in a secret manager or untracked env file, are read at runtime, and never appear in source, fixtures, logs, URLs, errors, or CI output. When one leaks, rotate first; cleaning git history is cleanup, not remediation.

## Procedure

1. Keep real values in `.env` (git-ignored) or the platform secret store. Commit `.env.example` with fake values and document each variable.
2. Read config through one typed settings module that fails fast on missing required variables and never prints values in `repr` or errors.
3. In CI, inject secrets from the secret store or OIDC, scope them to the jobs that need them, mask them in logs, never echo them under `set -x`.
4. Scan every change with a secret scanner (gitleaks, trufflehog) in pre-commit and CI; block merges on findings instead of allowlisting them.
5. Redact at the logging boundary: scrub `authorization`, `cookie`, `token`, `password`, `secret`, and `api_key` fields before emitting.
6. If a secret leaks: revoke and rotate it now, check provider audit logs, remove it from the tree, then purge history with `git filter-repo` and force-push.
7. Keep credentials least-privilege and short-lived: scoped tokens per service, separate keys per environment. The client is public: never ship secrets in frontend bundles, mobile apps, or `NEXT_PUBLIC_*` or `VITE_*` variables.

## Anti-patterns

- `API_KEY = "example-hardcoded-key"` in source, a fixture, a notebook, or a Dockerfile `ENV` layer.
- Pasting `.env` into a chat, issue, or PR to "debug the CI failure".
- Putting tokens in query strings (`?access_token=...`) where proxies log them.
- Rewriting history without rotating, because the repository is private.
- Logging whole request objects, including `Authorization` headers.

## Checklist

- [ ] No credential appears in the diff, fixtures, docs, or CI config.
- [ ] `.env` is ignored; `.env.example` lists every variable with fake values.
- [ ] Missing configuration fails at startup naming the variable, never the value.
- [ ] Logs and error responses are redacted for auth headers, tokens, and PII.
- [ ] Secret scanning runs in CI and blocks merges.
- [ ] Leak runbook is known: rotate, audit, clean, notify.

## Example

```python
import logging, os

log = logging.getLogger("payments")

# Bad: hardcoded fallback, secret written to logs
api_key = os.getenv("PAYMENTS_API_KEY", "example-key")
log.info("payments key=%s", api_key)

# Good: fail fast, never echo the value
def require(name: str) -> str:
    if not (value := os.environ.get(name, "").strip()):
        raise RuntimeError(f"missing environment variable: {name}")
    return value

api_key = require("PAYMENTS_API_KEY")

# Good: allowlist redaction before a record is emitted
SECRET_KEYS = {"authorization", "cookie", "token", "password", "secret", "api_key"}
safe = {k: "[REDACTED]" if k.lower() in SECRET_KEYS else v for k, v in event.items()}
log.info("payment.request", extra={"event": "payment.request", **safe})
```
