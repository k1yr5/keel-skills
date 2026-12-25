---
name: accessibility-pass
description: Audit and fix an interface to meet WCAG 2.2 AA using semantic HTML, keyboard access, visible focus, and real labels before reaching for ARIA.
when_to_use: Building or reviewing any user-facing form, modal, menu, navigation, or interactive component, or running an accessibility pass before release.
tags: [accessibility, wcag, frontend, ui, html]
version: "0.1.0"
---

# Accessibility Pass

Accessibility is not a post-launch audit; it is the acceptance criteria for every interactive element.

## The Rule

Use the native HTML element that already has the behavior and accessibility built in; add ARIA only when no native element expresses the widget, never as a substitute for keyboard behavior. If it works with a mouse only, it is broken.

## Procedure

1. Start with structure: one `h1` per page, headings in order, landmarks (`header`, `nav`, `main`, `footer`), `button` for actions, `a href` for links, and `table` with `th` for data.
2. Name every control: a visible linked `label`, `alt` on images (empty if decorative), `aria-label` only when no visible text fits.
3. Make everything keyboard operable: reachable in DOM order, activated with Enter or Space, dismissed with Escape, no positive `tabindex`, no click handlers on `div`.
4. Keep focus visible and managed: no `outline: none` without a stronger `:focus-visible` ring (3:1 contrast); move focus into dialogs, trap it, restore it on close, and move it on route change.
5. Check contrast: 4.5:1 for body text, 3:1 for large text and UI boundaries. Color is never the only signal; pair errors with an icon and text.
6. Announce changes: `aria-live="polite"` for toasts, `role="alert"` for errors, `aria-expanded` and `aria-controls` on disclosures, `aria-current="page"` in navigation.
7. Respect users: `prefers-reduced-motion` for animation, no autoplaying media, no unextendable time limits, 24x24 CSS pixel targets (WCAG 2.2), and `lang` on every page.
8. Verify before claiming done: keyboard only, a screen reader (VoiceOver or NVDA), and axe or Lighthouse; automated tools catch only a third of issues.

## Anti-patterns

- A `div` with `onClick` and `role="button"` instead of a `<button>`; `tabindex="0"` on non-interactive cards.
- Placeholder text as the only label, or `title` attributes as the only description.
- `aria-label` duplicating or contradicting visible text, or `role="dialog"` with no focus management.
- Removing focus rings for looks, or hover-only menus that vanish on blur.
- `alt="image"` on decorative graphics, or missing `alt` on informative ones.

## Checklist

- [ ] Tab order follows reading order; every action is keyboard reachable with no traps.
- [ ] Every input has a visible, programmatic label and errors are announced in text.
- [ ] Focus is visible everywhere, including inside modals, and returns to the trigger.
- [ ] Text and UI contrast meet 4.5:1 and 3:1.
- [ ] Dialogs and menus handle Escape, outside click, and `aria-expanded`.
- [ ] Tested with keyboard, screen reader, and axe; usable at 200% zoom and 320px wide.

## Example

```html
<!-- Bad: mouse-only, unnamed, invisible focus -->
<div class="card" onclick="save()" style="outline:none">Save</div>

<!-- Good: native button, visible focus, announced status -->
<button type="button" class="btn">Save draft</button>
<p role="status" aria-live="polite"></p>

<style>
  .btn:focus-visible { outline: 3px solid #1a56db; outline-offset: 2px; }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
</style>
```
