import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "token_baseline", ROOT / "scripts/ci/token-baseline.py"
)
assert _spec and _spec.loader
tb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tb)


class TokenBaselineTests(unittest.TestCase):
    def test_rules_under_budget(self) -> None:
        used = tb.total_rule_tokens()
        self.assertLess(used, 7500)


if __name__ == "__main__":
    unittest.main()
