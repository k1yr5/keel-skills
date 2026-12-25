---
name: license-audit
description: Audit direct and transitive dependencies, copied code, and assets for license compatibility, attribution duties, and copyleft obligations.
when_to_use: Adding a dependency or vendored snippet, preparing a release or SBOM, or checking whether a project can legally ship under its declared license.
tags: [licensing, compliance, dependencies, open-source, supply-chain]
version: "0.1.0"
---

# License Audit

A dependency is code you ship under someone else's terms. "It is on GitHub" is not a license; an unlicensed snippet is not free to use.

## The Rule

No dependency, vendored file, snippet, dataset, font, or icon enters the tree without an SPDX identifier that passes the allowlist. No license means all rights reserved: do not use it. Copyleft is a product and legal decision, never an accident.

## Procedure

1. Declare the project license in `LICENSE` and package metadata, and publish a policy: allowed (MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, 0BSD), conditional (MPL-2.0, LGPL-2.1 or LGPL-3.0 for dynamic linking only), denied (GPL-2.0, GPL-3.0, AGPL-3.0, SSPL, BUSL, unknown).
2. Inventory direct and transitive dependencies from the lockfile, not from memory. Generate an SBOM (CycloneDX or SPDX) and a full license report on every release.
3. Gate CI with the ecosystem tool (`pip-licenses`, `pnpm licenses list`, `cargo-deny`, `go-licenses`) and fail on any license outside the allowlist.
4. Read the actual `LICENSE` file for anything flagged or dual-licensed; record the option chosen. Check `NOTICE`, `COPYING`, and file headers.
5. Satisfy attribution: ship the license text and copyright line for every bundled MIT, BSD, or ISC component, and preserve `NOTICE` for Apache-2.0. Generate `THIRD_PARTY_NOTICES`; never hand-maintain it.
6. Audit non-code assets too: fonts, icons, images, test data, ML weights (their own licenses and restrictions), and snippets from Stack Overflow (CC BY-SA 4.0 requires attribution and share-alike).
7. Prefer dependencies that are small, maintained, and clearly licensed. If a package has no license, ask the author or pick an alternative.
8. Repeat at every upgrade and release; a transitive license can change in a patch bump.

## Anti-patterns

- Pasting GPL or Stack Overflow code into an MIT codebase without checking its license.
- Installing first and auditing later, once it is already in the lockfile.
- Treating `"license": "SEE LICENSE IN README"` or a missing license field as permissive.
- Bundling an Apache-2.0 library without its `NOTICE` file or copyright notices.
- Checking only direct dependencies and missing a copyleft package four levels deep.

## Checklist

- [ ] Project license is declared in `LICENSE` and package metadata.
- [ ] Allowlist, conditional, and denied license lists are written down.
- [ ] Full direct and transitive license report is generated from the lockfile.
- [ ] CI fails on denied or unknown licenses.
- [ ] Attribution files (`THIRD_PARTY_NOTICES`, `NOTICE`) are generated and shipped.
- [ ] Assets, datasets, models, and copied snippets have a recorded license.

## Example

```toml
# deny.toml: run `cargo deny check licenses` in CI
[licenses]
allow = ["MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC"]
deny = ["GPL-3.0-only", "AGPL-3.0-only", "SSPL-1.0"]
unlicensed = "deny"
```

```text
# THIRD_PARTY_NOTICES (generated)
left-pad 1.3.0 — MIT — Copyright (c) 2014 Azer Koçulu — licenses/left-pad.txt
requests 2.32.3 — Apache-2.0 — NOTICE in licenses/requests-NOTICE.txt
```
