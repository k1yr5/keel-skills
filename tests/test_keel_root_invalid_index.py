"""KEEL_ROOT must reject packs with a missing or malformed skills.json."""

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

class KeelRootInvalidIndexTests(unittest.TestCase):
    def test_missing_index_and_malformed_json_are_not_packs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            with mock.patch.dict(os.environ, {"KEEL_ROOT": str(root)}):
                with self.assertRaisesRegex(KeelError, "is not a keel-skills pack"):
                    find_pack_root()
                (root / "skills.json").write_text("{not json", encoding="utf-8")
                with self.assertRaisesRegex(KeelError, "is not a keel-skills pack"):
                    find_pack_root()

if __name__ == "__main__":
    unittest.main()
