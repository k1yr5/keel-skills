"""Blank YAML scalar tokens normalize to the empty string."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.frontmatter import _parse_scalar  # noqa: E402

class EmptyScalarTests(unittest.TestCase):
    def test_empty_and_whitespace_tokens_return_empty_string(self) -> None:
        for token in ("", "   ", "\t \t"):
            with self.subTest(token=token):
                self.assertEqual(_parse_scalar(token), "")

if __name__ == "__main__":
    unittest.main()
