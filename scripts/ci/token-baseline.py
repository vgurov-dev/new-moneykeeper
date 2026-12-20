#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUDGET_FILE = ROOT / "docs/process/token-budget.json"
RULES_GLOB = ROOT / ".cursor/rules"


def estimate_tokens(text: str) -> int:
    # Deterministic heuristic: ~4 chars per token for English prose/code mix
    text = re.sub(r"\s+", " ", text.strip())
    return max(1, len(text) // 4)


def rule_body(path: Path) -> str:
    raw = path.read_text(encoding="utf-8")
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            return parts[2]
    return raw


def total_rule_tokens() -> int:
    total = 0
    for p in sorted(RULES_GLOB.glob("*.mdc")):
        total += estimate_tokens(rule_body(p))
    return total


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    budget = json.loads(BUDGET_FILE.read_text(encoding="utf-8"))
    cap = int(budget.get("always_on_rules_max_tokens", 7500))
    used = total_rule_tokens()
    print(f"token-baseline: rules ~{used} tokens (cap {cap})")

    if args.check and used > cap:
        print("token-baseline: FAIL over budget", file=sys.stderr)
        return 1 if args.strict else 0
    if args.check:
        print("token-baseline: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
