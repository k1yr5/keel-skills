"""CommonMark empty headings made only of closing hashes are not sections."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import extract_sections, scan_headings  # noqa: E402

class EmptyClosingHashHeadingTests(unittest.TestCase):
    def test_heading_of_only_hashes_is_treated_as_empty(self) -> None:
        body = "## ###\nstray text\n## #\n## Real Section\n## C#\n"
        headings, _ = scan_headings(body, level=2)
        self.assertEqual(
            [(h.title, h.line_no) for h in headings],
            [("Real Section", 4), ("C#", 5)],
        )

    def test_extract_sections_skips_hash_only_pseudo_headings(self) -> None:
        body = "## ###\nNote\n## When to use\nDo it.\n## ### ###\nTail\n"
        sections, order, duplicates = extract_sections(body)
        self.assertEqual(order, ["When to use", "###"])
        self.assertEqual(sections["When to use"], "Do it.")
        self.assertEqual(duplicates, [])

if __name__ == "__main__":
    unittest.main()
