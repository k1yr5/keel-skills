"""Small, dependency-free YAML frontmatter parser and token estimator.

The parser intentionally supports the frontmatter subset used by Keel skills:

* ``key: scalar`` (plain, single-quoted, or double-quoted)
* inline lists: ``tags: [a, b]``
* block lists::

    tags:
      - a
      - b

* literal/folded block scalars (``|``, ``>``, with optional ``-``/``+``)
* booleans, null, and integers as plain scalars

Anchors, aliases, tags, nested mappings, and flow mappings are rejected with a
clear error instead of being silently misparsed. That keeps the pack portable
and makes lint failures easy to understand.
"""

from __future__ import annotations

import json
import re
from typing import Any


class FrontmatterError(ValueError):
    """Raised when a document's YAML frontmatter cannot be parsed."""


_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s*(.*))?$")
_BLOCK_SCALAR_RE = re.compile(r"^([|>])([+-]?)\s*(?:#.*)?$")
_INT_RE = re.compile(r"^[+-]?(?:0|[1-9]\d*)$")
_FLOAT_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?$")


def estimate_tokens(text: str) -> int:
    """Return a deterministic, dependency-free token estimate.

    Uses ``ceil(characters / 4)``, the common English-prose approximation.
    It is a budgeting heuristic, not a tokenizer: real tokenizers vary by
    model, and code blocks tend to be slightly more expensive than prose.
    """

    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def _strip_inline_comment(text: str) -> str:
    """Remove a YAML comment that starts at whitespace outside quotes."""

    quote: str | None = None
    i = 0
    while i < len(text):
        ch = text[i]
        if quote == '"':
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                quote = None
        elif quote == "'":
            if ch == "'":
                if i + 1 < len(text) and text[i + 1] == "'":
                    i += 2
                    continue
                quote = None
        else:
            if ch in ("'", '"'):
                quote = ch
            elif ch == "#" and (i == 0 or text[i - 1].isspace()):
                return text[:i].rstrip()
        i += 1
    return text.rstrip()


def _split_flow_list(inner: str) -> list[str]:
    """Split ``a, "b, c", [d]`` on top-level commas."""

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
            if ch in ("'", '"'):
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
                parts.append("".join(buf).strip())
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
    elif parts:
        raise FrontmatterError("empty item in inline list")
    return parts


def _parse_scalar(token: str) -> Any:
    token = token.strip()
    if token == "":
        return ""
    if token.startswith('"'):
        if len(token) < 2 or not token.endswith('"'):
            raise FrontmatterError(f"unterminated double-quoted string: {token!r}")
        try:
            value = json.loads(token)
        except json.JSONDecodeError as exc:
            raise FrontmatterError(f"invalid double-quoted string: {token!r}") from exc
        if not isinstance(value, str):
            raise FrontmatterError(f"expected a string, got {type(value).__name__}")
        return value
    if token.startswith("'"):
        if len(token) < 2 or not token.endswith("'"):
            raise FrontmatterError(f"unterminated single-quoted string: {token!r}")
        return token[1:-1].replace("''", "'")
    if token.startswith("["):
        if not token.endswith("]"):
            raise FrontmatterError(f"unterminated inline list: {token!r}")
        inner = token[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part) for part in _split_flow_list(inner)]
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


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse leading ``---`` frontmatter and return ``(data, body)``.

    ``body`` is everything after the closing delimiter, with the newline that
    immediately follows the delimiter removed. Raises :class:`FrontmatterError`
    if delimiters are missing, the YAML subset is violated, or a key repeats.
    """

    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("missing frontmatter: line 1 must be '---'")

    end: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            end = idx
            break
    if end is None:
        raise FrontmatterError("unterminated frontmatter: closing '---' not found")

    fm_lines = lines[1:end]
    body = "\n".join(lines[end + 1 :])
    if text.endswith("\n") and body:
        body += "\n"
    elif not body and len(lines) > end + 1:
        body = "\n"

    data: dict[str, Any] = {}
    i = 0
    n = len(fm_lines)
    line_no_offset = 2  # first frontmatter line is file line 2

    while i < n:
        raw = fm_lines[i]
        file_line = i + line_no_offset
        stripped = raw.strip()
        if stripped == "" or stripped.startswith("#"):
            i += 1
            continue
        if raw[0].isspace():
            raise FrontmatterError(
                f"line {file_line}: unexpected indentation (no parent key)"
            )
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
            while i < n:
                nxt = fm_lines[i]
                if nxt.strip() == "":
                    block_lines.append("")
                    i += 1
                    continue
                if not nxt[0].isspace():
                    break
                block_lines.append(nxt)
                i += 1
            while block_lines and block_lines[-1] == "":
                block_lines.pop()
            indents = [len(ln) - len(ln.lstrip(" ")) for ln in block_lines if ln]
            indent = min(indents) if indents else 0
            dedented = [ln[indent:] if ln else "" for ln in block_lines]
            if style == "|":
                value = "\n".join(dedented)
            else:
                folded: list[str] = []
                for idx, ln in enumerate(dedented):
                    if idx == 0:
                        folded.append(ln)
                    elif ln == "" or dedented[idx - 1] == "":
                        folded.append("\n" + ln)
                    else:
                        folded.append(" " + ln)
                value = "".join(folded)
            if chomp != "-" and value:
                value += "\n"
            data[key] = value
            continue

        cleaned = _strip_inline_comment(rest) if rest else ""
        if cleaned == "":
            # Peek ahead for an indented block list; otherwise an empty scalar.
            j = i + 1
            while j < n and fm_lines[j].strip() == "":
                j += 1
            if j < n and fm_lines[j].lstrip().startswith("- ") and fm_lines[j][0].isspace():
                items: list[Any] = []
                base_indent = len(fm_lines[j]) - len(fm_lines[j].lstrip())
                i = j
                while i < n:
                    item_raw = fm_lines[i]
                    item_stripped = item_raw.strip()
                    if item_stripped == "" or item_stripped.startswith("#"):
                        i += 1
                        continue
                    indent = len(item_raw) - len(item_raw.lstrip())
                    if indent < base_indent or not item_stripped.startswith("- "):
                        break
                    if indent > base_indent:
                        raise FrontmatterError(
                            f"line {i + line_no_offset}: nested list items are not supported"
                        )
                    item_text = item_stripped[2:].strip()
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


__all__ = ["FrontmatterError", "estimate_tokens", "parse_frontmatter"]
