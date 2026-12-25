---
name: regex-safety
description: Write regular expressions that cannot be catastrophically backtracked, always escape user input, and never parse HTML, JSON, or URLs with regex.
when_to_use: Writing or reviewing a regular expression, validating user input with patterns, or tempted to extract data from HTML, JSON, URLs, CSV, or logs with regex.
tags: [regex, security, parsing, redos, validation]
version: "0.1.0"
---

# Regex Safety

A regex is a small program running on untrusted input.

## The Rule

Never regex-parse a structured format. HTML, XML, JSON, YAML, URLs, email headers, CSV, and source code each have a parser, so use it. On any pattern touching user input, guarantee linear-time matching and escape literals with `re.escape`; exponential backtracking is a denial-of-service bug.

## Procedure

1. Ask first whether a parser is the right tool. HTML: `DOMParser`, `BeautifulSoup`, or `lxml.html`. JSON: `json` or `JSON.parse`. URLs: `urllib.parse` or `URL`. CSV: `csv` or `csv-parse`. Dates: `datetime.strptime`. Emails: a loose check plus a verification message.
2. If regex is still right, anchor it with `^...$` or `fullmatch` so the engine cannot retry from every position.
3. Eliminate nested quantifiers and overlapping alternations like `(a+)+`, `(a|aa)+`, or `(\w+\s?)+`, replacing them with a character class (`[a-z0-9]+`), a negated class (`"[^"]*"`), or a linear scan.
4. Keep the engine linear: RE2, Go `regexp`, Rust `regex`, or `google-re2` for untrusted input. Python `re` and JavaScript `RegExp` backtrack; in Python use `regex` with `timeout=` or remove the ambiguity.
5. Escape literal user input with `re.escape` or a small `escapeRegExp` helper, or build the pattern from a whitelist. Never interpolate raw input.
6. Set flags explicitly (`re.ASCII`, `u` or `v`, `DOTALL` only when intended) and cap input length, for example 4 KB per field.
7. Test malicious inputs too: 40 repeated characters with a failing suffix, empty string, a 10 KB line. Add them as regression tests and run a ReDoS linter (`recheck`, `safe-regex`).

## Anti-patterns

- `<(.*?)>` or `re.sub(r"<[^>]+>", "", html)` to strip tags: it breaks on comments, attributes, and `<script>` content. Sanitize with DOMPurify, or parse and read text nodes.
- `(a+)+$`, `([a-zA-Z]+)*$`, or `(.*,)*` applied to user input or request paths.
- Building patterns with f-strings or `new RegExp(userInput)`; interpolating raw input without escaping.
- Using `.` expecting it to match newlines, then wondering why the parse breaks.
- Validating email with a 200-character RFC 5322 regex; check for `@` and length limits, then send a confirmation message.

## Checklist

- [ ] A real parser handles every structured format; regex only matches simple flat tokens.
- [ ] No nested quantifiers or ambiguous alternations; worst case is linear.
- [ ] All interpolated literals pass through `re.escape` or a whitelist.
- [ ] Input length is bounded before matching.
- [ ] Pattern is anchored and flags are explicit.
- [ ] Adversarial inputs are in the test suite.

## Example

```python
import re
from bs4 import BeautifulSoup

BAD = re.compile(r"^(a+)+$")    # backtracking bomb on "aaaa...!"
GOOD = re.compile(r"^a+$")      # anchored, linear
TOKEN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

def is_token(value: str) -> bool:
    return TOKEN.fullmatch(value) is not None

# Bad: regex HTML stripping breaks on comments, attributes, <script> text
text = re.sub(r"<[^>]+>", "", user_html)
# Good: parse, then read text
text = BeautifulSoup(user_html, "html.parser").get_text(" ", strip=True)
```
