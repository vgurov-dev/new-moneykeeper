#!/usr/bin/env python3
"""Unit tests for scripts/ci/usage-by-agent.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "usage_by_agent_test", REPO / "scripts/ci/usage-by-agent.py"
)
assert _spec and _spec.loader
uba = importlib.util.module_from_spec(_spec)
sys.modules["usage_by_agent_test"] = uba
_spec.loader.exec_module(uba)

CSV = """Date,Kind,Cloud Agent ID,Model,Input (w/ Cache Write),Input (w/o Cache Write),Cache Read,Output Tokens,Total Tokens,Cost
2026-01-02T10:00:00Z,Included,bc-aaa,composer-2.5,0,1000000,9000000,100000,10100000,
2026-01-02T11:00:00Z,Included,bc-aaa,composer-2.5,0,0,1000000,0,1000000,
2026-01-03T09:00:00Z,Included,bc-bbb,grok-4.7-high-fast,0,1000000,4000000,0,5000000,
2026-01-03T09:30:00Z,Included,,grok-4.7,0,10,0,0,10,
"""


class UsageByAgentTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "usage.csv"
        self.path.write_text(CSV, encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_main(self, *args: str) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            code = uba.main([str(self.path), *args])
        return code, buf.getvalue()

    def test_columns_detected(self) -> None:
        cols = uba.find_columns(CSV.splitlines()[0].split(","))
        self.assertEqual(cols["agent"], "Cloud Agent ID")
        self.assertEqual(cols["input"], "Input (w/o Cache Write)")
        self.assertEqual(cols["cache_read"], "Cache Read")
        self.assertEqual(cols["output"], "Output Tokens")

    def test_group_by_agent_with_prices(self) -> None:
        code, out = self.run_main(
            "--price", "composer-2.5=0.5,0.2,2.5", "--price", "grok-4.7-high-fast=4,1,12"
        )
        self.assertEqual(code, 0)
        rows = {
            line.split("|")[1].strip(): line
            for line in out.splitlines()
            if line.startswith("| bc-")
        }
        # bc-aaa: 1M*0.5 + 10M*0.2 + 0.1M*2.5 = 2.75
        self.assertIn("2.75", rows["bc-aaa"])
        # bc-bbb: 1M*4 + 4M*1 = 8.00, sorted first
        self.assertIn("8.00", rows["bc-bbb"])
        self.assertLess(out.index("bc-bbb"), out.index("bc-aaa"))
        self.assertIn(uba.NO_AGENT, out)

    def test_longest_price_match_wins(self) -> None:
        prices = uba.parse_prices(["grok-4.7=2,0.5,6", "grok-4.7-high-fast=4,1,12"])
        self.assertEqual(uba.price_for("grok-4.7-high-fast", prices), (4.0, 1.0, 12.0))
        self.assertEqual(uba.price_for("grok-4.7", prices), (2.0, 0.5, 6.0))

    def test_group_by_model_without_prices(self) -> None:
        code, out = self.run_main("--by", "model")
        self.assertEqual(code, 0)
        self.assertIn("| composer-2.5 |", out)
        self.assertIn("**Total**", out)

    def test_bad_price_is_usage_error(self) -> None:
        code, _ = self.run_main("--price", "composer-2.5=1,2")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
