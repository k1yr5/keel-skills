---
name: dependency-skeptic
description: "Question every new dependency: check what it replaces, its maintenance, security, license, and total cost before adding it. Load before adding, upgrading, or removing packages."
when_to_use: "Before adding a library, build tool, plugin, or GitHub Action; before a broad dependency upgrade; or when reviewing a lockfile diff with new transitive packages."
tags: [dependencies, supply-chain, security, maintenance]
version: 1.0.0
---

# Dependency Skeptic

`pip install` feels like one line. It is actually a promise to ship, trust, and patch someone else's code on every platform you support, forever.

## The Rule

Every dependency is code you now maintain, ship, and trust. Add one only when it beats the simplest alternative on total cost: runtime size, transitive packages, security surface, license, maintenance, and upgrade burden. Saving ten lines today is not a reason; an unmaintained transitive tree is a reason to say no.

## Procedure

1. Define the exact need and constraints: runtime and platform, supported language versions, size budget, license policy, offline or browser requirements, and who will maintain the integration.
2. Check existing dependencies and the standard library first. Write down what you would otherwise use and why it falls short.
3. Evaluate each candidate on release recency, issue and security responsiveness, license compatibility, transitive dependency count, install and package size, known advisories, target-version support, and name provenance against typosquatting.
4. Compare against the simplest in-repo alternative: a small function or module with tests, or a smaller, narrower package. Prototype the risky part if the choice is close.
5. Prefer focused, maintained packages with permissive compatible licenses and few transitive dependencies. Reject unpinned git or URL sources, install-time scripts, and abandoned projects unless the risk is explicitly accepted and documented.
6. Add the dependency with a constrained version range and lockfile update, and record the rationale in the pull request or commit. For upgrades, read the changelog and breaking notes, upgrade one group at a time, and run the test suite on every supported runtime.
7. Remove packages that are no longer imported. Inspect the lockfile diff for unexpected transitive additions before committing.

## Anti-patterns

- Installing a package for something the standard library or six lines of local code already does.
- Choosing a framework for one endpoint or a date library for one format call.
- Ignoring transitive dependencies, install scripts, and resulting image or bundle size.
- Pulling from an unpinned branch, a random fork, or a package with a name one letter off a popular one.
- Introducing a license that conflicts with how the project is distributed.
- Running a bulk `upgrade all` inside a feature branch and calling the test failure unrelated.
- Shipping a development or test-only package as a runtime dependency.
- Leaving two HTTP clients, two date libraries, or two CLI frameworks in the same project by accident.

## Checklist

- [ ] The exact need and constraints are written down.
- [ ] Standard library and existing dependencies were checked first.
- [ ] Maintenance, license, security advisories, and target-version support were reviewed.
- [ ] Transitive dependency count and install or bundle size were considered.
- [ ] The simplest in-repo alternative was compared honestly.
- [ ] Version range is constrained and the lockfile change is intentional.
- [ ] Tests pass on supported runtimes after adding or upgrading.
- [ ] Rationale is recorded, and unused or duplicate packages are removed.

## Example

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
