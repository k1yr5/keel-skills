"""Windows device names are rejected by the scaffolder on every platform."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from keel.catalog import KeelError
from keel.scaffold import scaffold_skill

DEVICE_NAMES = ("con", "prn", "aux", "nul") + tuple(
    f"com{i}" for i in range(1, 10)
) + tuple(f"lpt{i}" for i in range(1, 10))

class ScaffoldReservedDeviceNamesTests(unittest.TestCase):
    def test_device_names_are_rejected_and_leave_no_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            for name in DEVICE_NAMES:
                with self.subTest(name=name):
                    with self.assertRaisesRegex(KeelError, r"is reserved"):
                        scaffold_skill(root, name)
            self.assertEqual(list((root / "skills").iterdir()), [])

    def test_similar_device_like_names_still_scaffold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            for name in ("console", "auxiliary", "null-check", "com10", "lpt0"):
                with self.subTest(name=name):
                    path, count = scaffold_skill(root, name)
                    self.assertEqual(path.parent.name, name)
                    self.assertEqual(count, len(list((root / "skills").iterdir())))

if __name__ == "__main__":
    unittest.main()
