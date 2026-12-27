"""A ``~`` in --dest must be expanded before computing the displayed path."""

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

from keel.installer import install_skills  # noqa: E402


class TildeDestDisplayTests(unittest.TestCase):
    def _patched_home(self, tmp: str) -> dict[str, str]:
        return {
            "HOME": tmp,
            "USERPROFILE": tmp,
            "HOMEDRIVE": os.path.splitdrive(tmp)[0],
            "HOMEPATH": os.path.splitdrive(tmp)[1],
        }

    def test_tilde_dest_reports_path_relative_to_destination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, self._patched_home(tmp)):
                probe = Path(os.path.expanduser("~/probe"))
                if probe != Path(tmp) / "probe":
                    self.skipTest("expanduser does not honor the patched home here")
                result = install_skills(
                    REPO_ROOT,
                    ["api-contract-guard"],
                    "claude",
                    dest_root="~/proj",
                )
            self.assertEqual(
                [item.display for item in result.files],
                [".claude/skills/api-contract-guard/SKILL.md"],
            )
            written = Path(tmp) / "proj" / ".claude" / "skills" / "api-contract-guard" / "SKILL.md"
            self.assertTrue(written.is_file())

    def test_tilde_dest_cursor_display_has_no_relative_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, self._patched_home(tmp)):
                probe = Path(os.path.expanduser("~/probe"))
                if probe != Path(tmp) / "probe":
                    self.skipTest("expanduser does not honor the patched home here")
                result = install_skills(
                    REPO_ROOT,
                    ["api-contract-guard"],
                    "cursor",
                    dest_root="~/proj",
                )
            self.assertEqual(
                [item.display for item in result.files],
                [".cursor/rules/api-contract-guard.mdc"],
            )


if __name__ == "__main__":
    unittest.main()
