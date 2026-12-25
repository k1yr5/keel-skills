---
name: error-handling-real
description: "Handle only errors you can act on, at the boundary that can act on them, with specific types and preserved causes. Load when writing I/O, parsing, network, CLI, or validation code."
when_to_use: "When writing or reviewing code that reads files, calls networks, parses input, validates user data, touches the filesystem, or runs as a CLI or service boundary."
tags: [errors, exceptions, reliability, boundaries]
version: 1.0.0
---

# Error Handling Real

Swallowing an exception does not fix the failure. It erases the evidence and leaves the caller to debug a wrong result instead of a clear error.

## The Rule

Catch only what you can handle and only where you can handle it. Every error is either recovered, translated with its original cause attached, or propagated. Never swallow it, never return a silent default on failure, and never log-and-rethrow the same exception at every layer.

## Procedure

1. At the boundary, list the realistic failure modes: invalid input, missing file, permission denied, timeout, malformed response, conflict, partial write, rate limit.
2. Decide each failure's fate before coding: prevent with validation, recover with bounded retry, translate to a caller-facing error, or let it propagate. If no one can act on it, propagate.
3. Validate inputs at trust boundaries. Error messages should name the offending value (redacted when sensitive), the expectation, and ideally the fix.
4. Catch the narrowest exception type that matches the failure. Never use a bare `except:` or wrap a large unrelated block in `except Exception`.
5. When translating, keep the cause: `raise ConfigError(...) from exc`. Add context fields instead of stringifying and discarding the traceback.
6. Log once, at the boundary that decides how to report the failure. Use a context manager or `finally` for cleanup so errors cannot skip it.
7. Write tests for the failure paths: bad input, missing resource, upstream error, and cleanup. An error branch with no test is usually an error branch that does not work.

## Anti-patterns

- `except Exception: pass` or a bare `except:` around parsing, network calls, or a whole function body.
- Catching a failure and returning `{}`, `[]`, `None`, or `False` so the caller silently continues with wrong data.
- `raise NewError(str(exc))` without `from exc`, which throws away the original traceback.
- Retrying every failure forever, including validation errors that will never succeed.
- Catching and logging in three layers, then catching again in the HTTP handler.
- Raising generic `Exception("error")` with no offending value, operation, or expected state.
- Leaking secrets, tokens, full request bodies, or credentials in error messages and logs.

## Checklist

- [ ] Each `except` names a specific exception type and wraps only the failing operation.
- [ ] Every caught error is recovered, translated with a cause, or propagated; none vanish.
- [ ] Error messages include actionable context and no secrets.
- [ ] Retries are limited to transient, idempotent failures and have a cap or deadline.
- [ ] Cleanup happens through context managers or `finally`.
- [ ] Failure paths have tests that assert the error type and useful message.
- [ ] No silent `None` or empty default replaces a failed operation.

## Example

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
