---
name: no-unrequested-abstraction
description: "Resist premature abstraction: no interfaces, factories, layers, or generic frameworks until a second real use exists. Load when a design proposal adds indirection or 'reusable' machinery."
when_to_use: "When designing modules, adding extension points, reviewing a proposal with new interfaces or layers, or when you feel tempted to make code reusable before its second real caller exists."
tags: [abstraction, design, simplicity, yagni]
version: 1.0.0
---

# No Unrequested Abstraction

Duplication is a debt you can repay when you understand it. The wrong abstraction is a mortgage you pay on every future change.

## The Rule

Write the concrete version first. Introduce an abstraction only when at least two real callers need the same thing and change for the same reason, and only if it deletes more complexity than it adds. One implementation means no interface, and predicted reuse is not reuse.

## Procedure

1. Implement the request at the call site with concrete names and values. Do not design for hypothetical callers.
2. When a second real use appears, put both copies side by side. Extract only the part that is truly identical and changes for the same reason.
3. Before adding an interface, factory, base class, plugin hook, or new layer, name two current implementations or callers it serves. If you cannot, keep the concrete code.
4. Design the smallest shared shape: a plain function or data class first, an interface only when callers must vary an implementation at runtime. No unused parameters, options, or hooks.
5. Keep a layer only if it enforces a real boundary such as authentication, storage, or a third-party protocol. "Clean architecture" alone is not a justification.
6. Test behavior through the public surface. If tests must mock three internal collaborators to check one branch, the abstraction is in the way.
7. Record in the pull request what would justify generalizing next, so the next engineer does not have to guess.

## Anti-patterns

- A `BaseProcessor` with one subclass, or an interface whose only implementation mirrors every method one-to-one.
- A plugin system, event bus, or registry built for a single built-in format or handler.
- A configuration-driven rules engine replacing two ordinary `if` branches.
- A six-layer architecture for one CRUD endpoint with no second consumer.
- Dependency injection machinery used to pass one function or client into one caller.
- A generic `utils.py` grab bag whose functions share a folder, not a reason.

## Checklist

- [ ] Any new abstraction has at least two real, current callers or implementations.
- [ ] The extracted part is identical across them and changes for the same reason.
- [ ] No speculative parameters, hooks, options, or extension points were added.
- [ ] The public surface is smaller or easier to explain than before.
- [ ] Every layer has a named force it enforces, not a stylistic label.
- [ ] Tests exercise behavior through the public API without mocking internals.
- [ ] The concrete fallback was considered and rejected for a specific reason.

## Example

Task: "Let customers pay by card." Do not start with a payment framework.

```python
# first provider: concrete, readable, one file
class StripeGateway:
    def charge(self, amount_cents: int, token: str) -> ChargeId:
        response = self._client.charges.create(amount=amount_cents, source=token)
        return ChargeId(response.id)
```

When a second provider is actually integrated and callers select it from configuration, extract only the shared contract both providers already satisfy:

```python
class PaymentGateway(Protocol):
    def charge(self, amount_cents: int, token: str) -> ChargeId: ...

# two real implementations now exist
gateways: dict[str, PaymentGateway] = {"stripe": StripeGateway(...), "adyen": AdyenGateway(...)}
```

There is still no factory, no plugin registry, and no capability flags. Those wait for a third provider or a real caller that needs them.
