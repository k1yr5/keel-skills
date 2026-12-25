"""Plain-text table formatting for the CLI and bench script."""

from __future__ import annotations

from typing import Any, Iterable, Sequence


def format_table(
    headers: Sequence[str],
    rows: Iterable[Sequence[Any]],
    right: Iterable[int] = (),
) -> str:
    """Render an aligned ASCII table with a dashed header underline.

    ``right`` holds column indexes to right-align (conventionally numbers).
    Trailing whitespace is stripped from every line so output is copy-friendly.
    """

    right_set = set(right)
    body = [[str(cell) for cell in row] for row in rows]
    head = [str(cell) for cell in headers]
    if body and any(len(row) != len(head) for row in body):
        raise ValueError("every table row must have the same number of columns as headers")
    widths = [len(cell) for cell in head]
    for row in body:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))

    def render(cells: Sequence[str], header: bool = False) -> str:
        padded: list[str] = []
        for idx, cell in enumerate(cells):
            if idx in right_set and not header:
                padded.append(cell.rjust(widths[idx]))
            elif idx in right_set and header:
                padded.append(cell.rjust(widths[idx]))
            else:
                padded.append(cell.ljust(widths[idx]))
        return "  ".join(padded).rstrip()

    lines = [render(head, header=True), "  ".join("-" * width for width in widths)]
    lines.extend(render(row) for row in body)
    return "\n".join(lines)


__all__ = ["format_table"]
