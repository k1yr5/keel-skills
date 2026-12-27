"""Small, dependency-free YAML frontmatter parser and token estimator.

The parser intentionally supports the frontmatter subset used by Keel skills:

* ``key: scalar`` (plain, single-quoted, or double-quoted)
* inline lists: ``tags: [a, b]``
* block lists (items indented under the key, or at column 0 as YAML's
  indentless sequences)::

    tags:
      - a
      - b

* literal/folded block scalars (``|``, ``>``, with optional ``-``/``+``)
* booleans, null, and integers as plain scalars

Anchors, aliases, tags, nested mappings, flow mappings, tab indentation, and
over-deep inline lists are rejected with a clear error instead of being
silently misparsed. That keeps the pack portable and makes lint failures easy
to understand.
"""

from __future__ import annotations

import re
from typing import Any


class FrontmatterError(ValueError):
    """Raised when a document's YAML frontmatter cannot be parsed."""


_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s*(.*))?\Z")
_BLOCK_SCALAR_RE = re.compile(r"^([|>])([+-]?)\s*(?:#.*)?\Z")
_INT_RE = re.compile(r"^[+-]?(?:0|[1-9][0-9]*)\Z")
_FLOAT_RE = re.compile(r"^[+-]?(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
_LINE_SPLIT_RE = re.compile(r"\r\n|\r|\n")

MAX_INLINE_LIST_DEPTH = 32

# YAML double-quoted escapes (YAML 1.1/1.2), which differ from JSON's: \xNN,
# \e, \ , \N, \_, \L, \P and \UXXXXXXXX are valid here, while JSON-only rules
# such as lone surrogate escapes are not.
_YAML_DOUBLE_ESCAPES: dict[str, str] = {
    "0": "\x00",
    "a": "\x07",
    "b": "\x08",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\x0b",
    "f": "\x0c",
    "r": "\r",
    "e": "\x1b",
    " ": " ",
    '"': '"',
    "/": "/",
    "\\": "\\",
    "N": "\x85",
    "_": "\xa0",
    "L": "\u2028",
    "P": "\u2029",
}


def estimate_tokens(text: str) -> int:
    """Return a deterministic, dependency-free token estimate.

    Uses ``ceil(characters / 4)``, the common English-prose approximation.
    It is a budgeting heuristic, not a tokenizer: real tokenizers vary by
    model, and code blocks tend to be slightly more expensive than prose.
    """

    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def canonical_skill_text(text: str) -> str:
    """Return the canonical text used for tokens, indexes, and rendering.

    Strips a leading UTF-8 BOM, normalizes CRLF/CR to LF, and collapses
    trailing newlines to exactly one when the text ended with a newline (text
    without a trailing newline is left without one). Lint, the index, stats,
    and installs all use this representation so token totals always agree.
    """

    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    had_trailing_newline = text.endswith("\n")
    stripped = text.rstrip("\n")
    if not stripped:
        return ""
    return stripped + "\n" if had_trailing_newline else stripped


def _strip_inline_comment(text: str) -> str:
    """Remove a YAML comment that starts at whitespace outside quotes.

    Quotes only open a quoted scalar at the start of a value or flow item.
    An apostrophe inside a plain scalar (``Don't``) is an ordinary character
    and must not hide a trailing ``# comment``.
    """

    quote: str | None = None
    last_sig: str | None = None
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if quote == '"':
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                quote = None
                last_sig = '"'
        elif quote == "'":
            if ch == "'":
                if i + 1 < n and text[i + 1] == "'":
                    i += 2
                    continue
                quote = None
                last_sig = "'"
        else:
            if ch in "[{":
                last_sig = ch
            elif ch in "]}":
                last_sig = ch
            elif ch in ("'", '"'):
                if last_sig is None or last_sig in "[,":
                    quote = ch
                else:
                    last_sig = ch
            elif ch == "#" and (i == 0 or text[i - 1].isspace()):
                return text[:i].rstrip()
            elif not ch.isspace():
                last_sig = ch
        i += 1
    return text.rstrip()


def _at_flow_item_start(buf: list[str]) -> bool:
    """True when the next non-space character would start a flow item."""

    for char in reversed(buf):
        if char in " \t":
            continue
        return char in "[,"
    return True


def _split_flow_list(inner: str) -> list[str]:
    """Split ``a, "b, c", [d]`` on top-level commas.

    Empty items such as ``[a, , b]`` raise :class:`FrontmatterError`; a single
    trailing comma such as ``[a, b,]`` is accepted.
    """

    parts: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    depth = 0
    i = 0
    while i < len(inner):
        ch = inner[i]
        if quote == '"':
            buf.append(ch)
            if ch == "\\" and i + 1 < len(inner):
                buf.append(inner[i + 1])
                i += 2
                continue
            if ch == '"':
                quote = None
        elif quote == "'":
            buf.append(ch)
            if ch == "'":
                if i + 1 < len(inner) and inner[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                quote = None
        else:
            if ch in ("'", '"') and _at_flow_item_start(buf):
                quote = ch
                buf.append(ch)
            elif ch in "[{":
                depth += 1
                buf.append(ch)
            elif ch in "]}":
                depth -= 1
                if depth < 0:
                    raise FrontmatterError("unbalanced brackets in inline list")
                buf.append(ch)
            elif ch == "," and depth == 0:
                item = "".join(buf).strip()
                if not item:
                    raise FrontmatterError("empty item in inline list")
                parts.append(item)
                buf = []
            else:
                buf.append(ch)
        i += 1
    if quote is not None:
        raise FrontmatterError("unterminated quote in inline list")
    if depth != 0:
        raise FrontmatterError("unbalanced brackets in inline list")
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    # An empty tail after at least one item is a single trailing comma, which
    # YAML flow sequences allow. Empty items in the middle already raised.
    return parts


def _unescape_double_quoted(body: str, token: str) -> str:
    """Decode the body of a YAML double-quoted scalar.

    Escapes follow YAML rather than JSON: ``\\x60``, ``\\e``, ``\\ ``,
    ``\\N``, ``\\_``, ``\\L``, ``\\P``, ``\\U0001F600`` and raw tabs are
    accepted, unknown escapes are rejected, and every escape has to resolve to
    a Unicode scalar value (no lone surrogates).
    """

    out: list[str] = []
    index = 0
    length = len(body)
    while index < length:
        ch = body[index]
        if ch != "\\":
            code = ord(ch)
            if ch == '"':
                raise FrontmatterError(f"invalid double-quoted string: {token!r}")
            if (code < 0x20 and ch != "\t") or code == 0x7F:
                raise FrontmatterError(
                    f"control character in double-quoted string: {token!r}"
                )
            out.append(ch)
            index += 1
            continue
        index += 1
        if index >= length:
            raise FrontmatterError(f"dangling escape in double-quoted string: {token!r}")
        esc = body[index]
        if esc in _YAML_DOUBLE_ESCAPES:
            out.append(_YAML_DOUBLE_ESCAPES[esc])
            index += 1
            continue
        width = {"x": 2, "u": 4, "U": 8}.get(esc)
        if width is None:
            raise FrontmatterError(
                f"invalid escape \\{esc} in double-quoted string: {token!r}"
            )
        digits = body[index + 1 : index + 1 + width]
        if len(digits) != width or any(c not in "0123456789abcdefABCDEF" for c in digits):
            raise FrontmatterError(
                f"invalid escape \\{esc}{digits} in double-quoted string: {token!r}"
            )
        code = int(digits, 16)
        if code > 0x10FFFF or 0xD800 <= code <= 0xDFFF:
            raise FrontmatterError(
                f"escape \\{esc}{digits} is not a Unicode scalar value: {token!r}"
            )
        out.append(chr(code))
        index += 1 + width
    return "".join(out)


def _parse_scalar(token: str, depth: int = 0) -> Any:
    token = token.strip()
    if token == "":
        return ""
    if token.startswith('"'):
        if len(token) < 2 or not token.endswith('"'):
            raise FrontmatterError(f"unterminated double-quoted string: {token!r}")
        return _unescape_double_quoted(token[1:-1], token)
    if token.startswith("'"):
        if len(token) < 2 or not token.endswith("'"):
            raise FrontmatterError(f"unterminated single-quoted string: {token!r}")
        inner = token[1:-1]
        out: list[str] = []
        i = 0
        while i < len(inner):
            if inner[i] == "'":
                if i + 1 < len(inner) and inner[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                raise FrontmatterError(
                    f"invalid single-quoted string: {token!r}"
                )
            out.append(inner[i])
            i += 1
        return "".join(out)
    if token.startswith("["):
        if not token.endswith("]"):
            raise FrontmatterError(f"unterminated inline list: {token!r}")
        if depth >= MAX_INLINE_LIST_DEPTH:
            raise FrontmatterError(
                f"inline list nesting exceeds {MAX_INLINE_LIST_DEPTH} levels"
            )
        inner = token[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part, depth + 1) for part in _split_flow_list(inner)]
    if token.startswith("{"):
        raise FrontmatterError("flow mappings are not supported in frontmatter")
    if token[0] in "&*!|>%@`":
        raise FrontmatterError(f"unsupported YAML syntax: {token!r}")

    lowered = token.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered in ("null", "~"):
        return None
    if _INT_RE.match(token):
        return int(token)
    if _FLOAT_RE.match(token):
        return float(token)
    return token


def _fold_lines(lines: list[str]) -> str:
    """Fold block lines using YAML's folded-scalar rules.

    A single break between two plain lines becomes a space. Each empty line
    becomes a newline (so one blank line between paragraphs gives one newline,
    not two). Lines indented deeper than the block's base indent are "more
    indented": the breaks around them stay newlines, and an empty line next to
    one adds a newline on top of the break that is no longer folded away.
    """

    def more_indented(line: str) -> bool:
        return line[:1] in (" ", "\t")

    out: list[str] = []
    prev: str | None = None
    gap = 0  # empty lines seen since the previous non-empty line
    for line in lines:
        if line == "":
            gap += 1
            continue
        if prev is None:
            if gap:
                out.append("\n" * gap)
        elif gap == 0:
            out.append("\n" if more_indented(prev) or more_indented(line) else " ")
        else:
            out.append("\n" * (gap + (1 if more_indented(prev) or more_indented(line) else 0)))
        out.append(line)
        prev = line
        gap = 0
    if gap:
        out.append("\n" * gap)
    return "".join(out)


def _split_lines(text: str) -> tuple[list[str], bool]:
    """Split on YAML newlines only, preserving Unicode line separators.

    Returns ``(lines, ended_with_newline)``. A trailing newline does not
    produce an extra empty element in ``lines``.
    """

    ended_with_newline = text.endswith(("\n", "\r"))
    lines = _LINE_SPLIT_RE.split(text)
    if ended_with_newline and lines and lines[-1] == "":
        lines.pop()
    return lines, ended_with_newline


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse leading ``---`` frontmatter and return ``(data, body)``.

    ``body`` is everything after the closing delimiter, with the newline that
    immediately follows the delimiter removed. Raises :class:`FrontmatterError`
    if delimiters are missing, the YAML subset is violated, indentation uses
    tabs, or a key repeats.
    """

    if text.startswith("\ufeff"):
        text = text[1:]
    lines, ended_with_newline = _split_lines(text)
    if not lines or lines[0].rstrip(" \t") != "---":
        raise FrontmatterError(
            "missing frontmatter: line 1 must be '---' at column 0"
        )

    end: int | None = None
    for idx in range(1, len(lines)):
        # Document markers only count at column 0, so an indented ``---``
        # inside a block scalar stays part of that scalar.
        if lines[idx].rstrip(" \t") in ("---", "..."):
            end = idx
            break
    if end is None:
        raise FrontmatterError("unterminated frontmatter: closing '---' not found")

    fm_lines = lines[1:end]
    body_lines = lines[end + 1 :]
    body = "\n".join(body_lines)
    if ended_with_newline and body_lines:
        body += "\n"

    data: dict[str, Any] = {}
    i = 0
    n = len(fm_lines)
    line_no_offset = 2  # first frontmatter line is file line 2

    while i < n:
        raw = fm_lines[i]
        file_line = i + line_no_offset
        stripped = raw.strip()
        if stripped == "":
            i += 1
            continue
        # YAML forbids tabs as indentation, but tabs are ordinary content once
        # a block scalar's indentation is past (see the block scalar loop).
        if raw[0].isspace():
            prefix = raw[: len(raw) - len(raw.lstrip(" \t"))]
            if "\t" in prefix:
                raise FrontmatterError(
                    f"line {file_line}: tabs cannot be used for indentation"
                )
            if stripped.startswith("#"):
                i += 1
                continue
            raise FrontmatterError(
                f"line {file_line}: unexpected indentation (no parent key)"
            )
        if stripped.startswith("#"):
            i += 1
            continue
        match = _KEY_RE.match(raw.rstrip())
        if not match:
            raise FrontmatterError(
                f"line {file_line}: expected 'key: value', got {raw!r}"
            )
        key = match.group(1)
        if key in data:
            raise FrontmatterError(f"line {file_line}: duplicate key {key!r}")
        rest = (match.group(2) or "").strip()

        # Literal / folded block scalar.
        block_match = _BLOCK_SCALAR_RE.match(rest)
        if block_match:
            style, chomp = block_match.group(1), block_match.group(2)
            i += 1
            block_lines: list[str] = []
            # YAML fixes the block's indentation from its first non-empty line
            # (or the explicit indicator, which this subset does not take).
            # A later line indented less than that ends the scalar; it is never
            # part of the content and must not lower the shared indent.
            indent: int | None = None
            while i < n:
                nxt = fm_lines[i]
                if nxt.strip() == "":
                    # A whitespace-only line indented deeper than the block's
                    # content indent is content too: YAML keeps the extra
                    # spaces beyond that indent. A shorter or equal-indent
                    # line is just an empty line.
                    if indent is not None and len(nxt) > indent:
                        block_lines.append(nxt)
                    else:
                        block_lines.append("")
                    i += 1
                    continue
                leading = len(nxt) - len(nxt.lstrip(" "))
                if indent is None:
                    indent = leading
                if leading < indent or indent == 0:
                    break
                block_lines.append(nxt)
                i += 1
            non_empty = [ln for ln in block_lines if ln.strip() != ""]
            dedent = indent if indent is not None else 0
            dedented: list[str] = []
            for ln in block_lines:
                if ln.strip() == "":
                    dedented.append(ln[dedent:] if len(ln) > dedent else "")
                else:
                    dedented.append(ln[dedent:])
            if not non_empty:
                value = "\n" * len(dedented) if chomp == "+" else ""
            else:
                base = "\n".join(dedented) if style == "|" else _fold_lines(dedented)
                if chomp == "-":
                    value = base.rstrip("\n")
                elif chomp == "+":
                    value = base + "\n"
                else:
                    value = base.rstrip("\n") + "\n"
            data[key] = value
            continue

        cleaned = _strip_inline_comment(rest) if rest else ""
        if cleaned == "":
            # Peek ahead for a block list, skipping blank lines and comments
            # that sit between ``key:`` and the first item. Items may be
            # indented or start at column 0: YAML allows an "indentless"
            # sequence directly under its key, and tools such as PyYAML emit
            # that form by default.
            j = i + 1
            while j < n and (
                fm_lines[j].strip() == "" or fm_lines[j].strip().startswith("#")
            ):
                j += 1
            if j < n and fm_lines[j].lstrip(" ").startswith("- "):
                items: list[Any] = []
                base_indent = len(fm_lines[j]) - len(fm_lines[j].lstrip(" "))
                i = j
                while i < n:
                    item_raw = fm_lines[i]
                    item_stripped = item_raw.strip()
                    if item_stripped == "":
                        i += 1
                        continue
                    if item_stripped.startswith("#"):
                        prefix = item_raw[: len(item_raw) - len(item_raw.lstrip(" \t"))]
                        if "\t" in prefix:
                            raise FrontmatterError(
                                f"line {i + line_no_offset}: tabs cannot be used for indentation"
                            )
                        i += 1
                        continue
                    indent = len(item_raw) - len(item_raw.lstrip(" "))
                    if indent < base_indent or not item_raw[indent:].startswith("- "):
                        break
                    if indent > base_indent:
                        raise FrontmatterError(
                            f"line {i + line_no_offset}: nested list items are not supported"
                        )
                    item_text = item_raw[indent + 2 :].strip()
                    if item_text == "":
                        raise FrontmatterError(
                            f"line {i + line_no_offset}: empty list item"
                        )
                    items.append(_parse_scalar(_strip_inline_comment(item_text)))
                    i += 1
                data[key] = items
                continue
            data[key] = ""
            i += 1
            continue

        data[key] = _parse_scalar(cleaned)
        i += 1

    return data, body


__all__ = [
    "FrontmatterError",
    "MAX_INLINE_LIST_DEPTH",
    "canonical_skill_text",
    "estimate_tokens",
    "parse_frontmatter",
]
