"""find_pack_root must fail loudly when no keel pack can be located."""

from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from keel.catalog import KeelError, find_pack_root  # noqa: E402
from keel.cli import main  # noqa: E402


def _without_keel_root() -> dict[str, str]:
    return {key: value for key, value in os.environ.items() if key != "KEEL_ROOT"}


class FindPackRootMissingTests(unittest.TestCase):
    def test_plausible_but_empty_candidate_raises_locate_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # The directory exists but has no skills/ and skills.json, so no
            # candidate looks like a pack.
            with mock.patch.dict(os.environ, _without_keel_root(), clear=True):
                with mock.patch(
                    "keel.catalog._candidate_roots", return_value=[Path(tmp)]
                ):
                    with self.assertRaises(KeelError) as ctx:
                        find_pack_root()
        message = str(ctx.exception)
        self.assertIn("could not locate the keel-skills pack", message)
        self.assertIn("set KEEL_ROOT", message)

    def test_cli_list_without_root_reports_clean_error(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, _without_keel_root(), clear=True):
                with mock.patch(
                    "keel.catalog._candidate_roots", return_value=[Path(tmp)]
                ):
                    with redirect_stdout(out), redirect_stderr(err):
                        code = main(["list"])
        self.assertEqual(code, 1)
        self.assertEqual(out.getvalue(), "")
        self.assertTrue(
            err.getvalue().startswith(
                "keel: error: could not locate the keel-skills pack"
            ),
            err.getvalue(),
        )
        self.assertNotIn("Traceback", err.getvalue())


if __name__ == "__main__":
    unittest.main()
