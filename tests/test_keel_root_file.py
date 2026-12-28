"""KEEL_ROOT pointing at a regular file must be rejected as non-directory."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import KeelError, find_pack_root  # noqa: E402

class KeelRootFileTests(unittest.TestCase):
    def test_regular_file_keel_root_reports_not_a_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "pack-marker.txt"
            marker.write_text("not a pack\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"KEEL_ROOT": str(marker)}):
                with self.assertRaisesRegex(KeelError, r"KEEL_ROOT.*is not a directory"):
                    find_pack_root()

if __name__ == "__main__":
    unittest.main()
