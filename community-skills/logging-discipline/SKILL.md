---
name: logging-discipline
description: Emit structured, redacted, actionable logs with stable event names and correlation IDs, and keep noise out of production.
when_to_use: Adding logging to a service, library, job, or CLI, configuring a log pipeline, or debugging an incident with unreadable or leaky logs.
tags: [logging, observability, security, backend, debugging]
version: "0.1.0"
---

# Logging Discipline

Logs are read at 3 a.m. Each line should say what happened, to which entity, and what to do.

## The Rule

Log structured events at boundaries, never concatenated strings, never a secret, token, or personal record. Log each failure once where it is handled, with context and correlation IDs; if a line would not change what on-call does, delete it.

## Procedure

1. Configure logging once at the entry point: JSON in production, text in development, ISO 8601 UTC timestamps, level from an environment variable, output to stdout, never files.
2. Log at boundaries, not everywhere: request outcomes, dependency calls with duration and status, state transitions, auth events, caught exceptions.
3. Pick levels by action: `ERROR` needs a human, `WARN` is degraded but handled, `INFO` is a state change, `DEBUG` is off in production. Expected 404s and validation failures are not `ERROR`.
4. Attach context as fields, not interpolation: `request_id`, `trace_id`, `user_id`, `route`, `status`, `error_type`. Propagate validated correlation IDs into logs, downstream calls, and jobs, and use one event name (`order.payment_failed`) on every path so alerts match.
5. Redact before emitting: passwords, tokens, cookies, `Authorization` headers, API keys, card numbers, request bodies, emails. Allowlist safe fields rather than blocklisting secrets.
6. Never log inside tight loops, health checks, or cache hits; aggregate counts and durations.
7. Never catch, log, and re-raise the same exception, duplicating the stack at each layer. Log once at the handler, or let boundary middleware log it and return a generic error.

## Anti-patterns

- `print()`, `console.log()`, or `fmt.Println()` in library code instead of an injected logger.
- `logger.error(f"Failed: {e}")` with no stack trace, operation name, or entity ID.
- Dumping the request object, `locals()`, or an SDK error that echoes auth headers.
- Per-attempt `ERROR` lines in retry loops that page on-call for a handled case.
- Silent `except Exception: pass` or `catch {}` that leaves no trace.

## Checklist

- [ ] Logging is configured once at the entry point; libraries take an injected logger.
- [ ] Events are structured objects with stable names and correlation IDs.
- [ ] Levels match actionability; expected 4xx responses are not `ERROR`.
- [ ] Secrets, tokens, and sensitive PII are redacted by allowlist.
- [ ] Exceptions are logged once with type and stack, never re-logged per layer.
- [ ] No per-item logging in hot loops or health-check noise.

## Example

```python
import logging, uuid

log = logging.getLogger("orders")

async def charge(order, gateway, request_id=None):
    rid = request_id or str(uuid.uuid4())
    try:
        receipt = await gateway.charge(order.id, order.amount, idempotency_key=order.id)
    except TimeoutError as exc:
        log.warning("order.charge_retryable", extra={"event": "order.charge_retryable",
                    "request_id": rid, "order_id": order.id, "error": type(exc).__name__})
        raise
    log.info("order.charged", extra={"event": "order.charged", "request_id": rid,
             "order_id": order.id, "gateway_ref": receipt.id})
    return True
```
