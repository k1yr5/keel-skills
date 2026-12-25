---
name: i18n-ready
description: Write UI strings and formatting that survive translation into any language, plural rules, text expansion, and right-to-left layouts.
when_to_use: Adding user-facing text, validation messages, dates, numbers, currencies, or layout code that may be translated or shown in other locales.
tags: [i18n, l10n, frontend, ux, localization]
version: "0.1.0"
---

# i18n Ready

Concatenated English grammar cannot be translated without a rewrite.

## The Rule

Every user-visible string is a whole message with named placeholders in a locale catalog, rendered through an ICU MessageFormat library. Never build a sentence by concatenating fragments, hardcode English in components, or format dates, numbers, currency, or lists by hand.

## Procedure

1. Extract every user-facing string (labels, buttons, errors, aria-labels, alt text) into catalogs keyed by meaning, like `checkout.total`, not `text_1`.
2. Write whole sentences with named placeholders, like `{count, plural, one {# item} other {# items}}`, never `count + " item" + (count === 1 ? "" : "s")`.
3. Use ICU `select` and `selectordinal` for gender and ordinals, and let the library pick the plural category (`zero`, `one`, `two`, `few`, `many`, `other`) instead of `n === 1`.
4. Format dates, numbers, currency, and relative time with `Intl.DateTimeFormat`, `Intl.NumberFormat`, or `Babel` and `ICU` on the backend, always with an explicit locale. Store timestamps in UTC; convert at render.
5. Never do text logic with `.length`, `.toUpperCase()`, slicing, or raw sorting: use `Intl.Segmenter`, `toLocaleUpperCase(locale)`, and `Intl.Collator` (think Turkish `i`, German `ß`, emoji).
6. Leave room for expansion: translation runs 30% longer and can exceed 100%. Avoid fixed-height buttons, truncation, and text in images.
7. Design for right-to-left: logical CSS properties (`margin-inline-start`, `padding-inline-end`), `dir="auto"` on user content, mirrored icons, and `<html lang>` set to the locale.
8. Add a pseudo-localization build (`[!!! Ţéşţ !!!]`), a missing-key check in CI, and `eslint-plugin-i18next` or `@formatjs` rules so raw strings fail review.

## Anti-patterns

- `` `${count} item${count === 1 ? "" : "s"}` `` or `t("hello") + " " + name`, which hardcodes English grammar.
- `<span>{t("price")}: </span><span>{price}</span>` with a concatenated currency symbol.
- `new Date().toLocaleDateString()` with no locale, or hand-rolled `MM/DD/YYYY` formatting.
- `if (name.length > 20) name = name.slice(0, 20)` splits graphemes and assumes character width.
- `placeholder="Enter your name"` and `aria-label="Close"` left hardcoded while visible text is translated.

## Checklist

- [ ] No user-visible literal string remains in components, errors, or templates.
- [ ] Every message is a full sentence with named, typed placeholders.
- [ ] Plurals, gender, and ordinals use ICU syntax, not conditionals.
- [ ] Dates, numbers, currency, and lists go through locale-aware formatters.
- [ ] Layout uses logical properties and tolerates 30 to 100% text expansion.
- [ ] Missing-key and pseudo-locale checks run in CI.

## Example

```json
{
  "cart.items": "{count, plural, =0 {Your cart is empty} one {# item, {amount}} other {# items, {amount}}}"
}
```

```tsx
// Bad: English grammar and hand-rolled formatting in code
<p>{count} item{count === 1 ? "" : "s"} — {price.toFixed(2)}$</p>

// Good: one ICU plural message, locale-aware currency
const amount = new Intl.NumberFormat(locale, { style: "currency", currency }).format(price);
<p>{t("cart.items", { count, amount })}</p>
```
