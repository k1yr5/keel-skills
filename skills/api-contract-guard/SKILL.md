---
name: api-contract-guard
description: "Treat public functions, HTTP routes, CLI flags, schemas, and wire formats as contracts: extend compatibly and never silently break callers. Load before changing any interface."
when_to_use: "Before changing an exported function signature, API response or status code, CLI flag or output, event schema, config key, file format, or shared database column."
tags: [api, compatibility, versioning, contracts]
version: 1.0.0
---

# API Contract Guard

Someone built code against the interface you are about to change. They will not read your pull request before their build breaks.

## The Rule

A public contract may change only in ways existing callers survive. Extend additively by default. Anything that removes, renames, retypes, makes required, or changes the meaning of existing behavior needs an explicit version boundary, a caller inventory, and a deprecation path.

A contract is anything outside your module can depend on: exported names, HTTP routes and status codes, request and response shapes, CLI flags and output, event payloads, config keys, environment variables, file formats, and database columns read by other code.

## Procedure

1. Name the contract surface being changed and the version or release it belongs to.
2. Search for every consumer you can find in the repository: callers, tests, examples, docs, scripts, fixtures, generated clients, and downstream services named in code or config.
3. Classify the change: additive (new optional field, new route, new flag), behavioral (same shape, different semantics), or breaking (removed, renamed, retyped, newly required, newly rejected).
4. For additive changes, keep old behavior as the default and make the new path opt-in. Do not tighten validation in the same release that introduces a field.
5. For behavioral or breaking changes, choose a boundary: new version, new route or flag, or expand/contract rollout. Keep the old path working through a published deprecation window.
6. Update the schema, contract tests, docs, examples, and changelog in the same change. Update all in-repo callers rather than leaving them to break later.
7. Verify both paths: an old payload or invocation still works, and the new one works too. If you cannot keep compatibility, stop and make the break explicit instead of shipping it quietly.

## Anti-patterns

- Renaming a JSON field or column in place because the new name is cleaner.
- Changing a default value, sort order, rounding rule, or status code without calling it out as a behavior change.
- Adding a required function argument or request field without a default or a version bump.
- Hardening validation so requests that succeeded yesterday now fail with a 400.
- Repurposing a status code, error code, enum value, or CLI exit code to mean something new.
- Removing a CLI flag, config key, or endpoint because repository search found no callers.
- Marking something "internal" after external clients already depend on it.

## Checklist

- [ ] The contract surface and its version are identified.
- [ ] All in-repo callers, tests, docs, and examples were searched and updated.
- [ ] The change is classified as additive, behavioral, or breaking.
- [ ] Existing callers still work through the old shape or have a deprecation path.
- [ ] Breaking changes ship behind a new version, route, flag, or expand/contract rollout.
- [ ] Schema, contract tests, and docs change in the same pull request.
- [ ] Both the old path and the new path are tested where compatibility is promised.

## Example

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
