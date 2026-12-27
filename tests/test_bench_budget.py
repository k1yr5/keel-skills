"""Direct unit tests for the --budget parser used by scripts/bench_prompts.py."""

from __future__ import annotations

import argparse
import importlib.util
import sys
import unittest
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bench_prompts.py"


def _load_script_module():
    spec = importlib.util.spec_from_file_location("_keel_bench_prompts", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


bench_prompts = _load_script_module()


class ParseBudgetTests(unittest.TestCase):
    def test_accepts_plain_and_suffixed_budgets(self) -> None:
        cases = {
            "8000": 8000,
            "1": 1,
            " 8K ": 8000,
            "1.5k": 1500,
            "0.5k": 500,
            "2m": 2_000_000,
            "1.2M": 1_200_000,
            "8_000": 8000,
            "+4k": 4000,
            "1e3": 1000,
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(bench_prompts.parse_budget(raw), expected)

    def test_fractional_kilo_budget_rounds_to_nearest_token(self) -> None:
        # 0.001k is exactly one token; anything that rounds below one is rejected.
        self.assertEqual(bench_prompts.parse_budget("0.001k"), 1)
        self.assertEqual(bench_prompts.parse_budget("1.0004k"), 1000)

    def test_rejects_zero_negative_and_sub_token_budgets(self) -> None:
        for raw in ("0", "-5", "0.4", "0.0005k", "1e-9"):
            with self.subTest(raw=raw):
                with self.assertRaises(argparse.ArgumentTypeError) as ctx:
                    bench_prompts.parse_budget(raw)
                self.assertRegex(str(ctx.exception), "positive|at least 1 token")

    def test_rejects_non_finite_and_overflowing_budgets(self) -> None:
        for raw in ("nan", "inf", "-inf"):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(argparse.ArgumentTypeError, "positive number"):
                    bench_prompts.parse_budget(raw)
        with self.assertRaisesRegex(argparse.ArgumentTypeError, "too large"):
            bench_prompts.parse_budget("1e308k")

    def test_rejects_unparseable_values_with_the_original_text(self) -> None:
        for raw in ("", "   ", "k", "m", "8kb", "ten"):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(argparse.ArgumentTypeError, "invalid budget") as ctx:
                    bench_prompts.parse_budget(raw)
                self.assertIn(repr(raw), str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
