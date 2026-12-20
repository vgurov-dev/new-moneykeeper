#!/usr/bin/env python3
"""Unit tests for scripts/ci/check-model-routing.py."""

from __future__ import annotations

import importlib.util
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "cmr_test", REPO / "scripts/ci/check-model-routing.py"
)
assert _spec and _spec.loader
cmr = importlib.util.module_from_spec(_spec)
sys.modules["cmr_test"] = cmr
_spec.loader.exec_module(cmr)

CFG = """presets:
  lean:
    agents:
      a-gate: "grok-4.7[reasoning_effort=high,fast=false]"
      a-dev: "composer-2.5[fast=false]"
default_preset: lean
"""


class ModelRoutingTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "docs/process").mkdir(parents=True)
        (self.root / ".cursor/agents").mkdir(parents=True)
        self.cfg(CFG)
        self.agent("a-gate", "grok-4.7[reasoning_effort=high,fast=false]")
        self.agent("a-dev", "composer-2.5[fast=false]")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def cfg(self, text: str) -> None:
        (self.root / "docs/process/model-routing.yaml").write_text(text, encoding="utf-8")

    def agent(self, name: str, model: str | None) -> Path:
        p = self.root / f".cursor/agents/{name}.md"
        line = f"model: {model}\n" if model else ""
        p.write_text(
            f"---\nname: {name}\ndescription: A role, kept as is.\n{line}---\n\nbody\n",
            encoding="utf-8",
        )
        return p

    def test_clean_tree(self) -> None:
        self.assertEqual(cmr.check(self.root), [])

    def test_bare_models_fail(self) -> None:
        self.agent("a-gate", "grok-4.7")
        self.agent("a-dev", "composer-2.5")
        errs = cmr.check(self.root)
        self.assertTrue(any("a-gate" in e and "fast=false" in e for e in errs), errs)
        self.assertTrue(any("a-dev" in e and "fast=false" in e for e in errs), errs)

    def test_apply_rewrites_only_model_line(self) -> None:
        p = self.agent("a-dev", "composer-2.5")
        before = p.read_text(encoding="utf-8")
        self.assertEqual(cmr.check(self.root, apply=True), [])
        after = p.read_text(encoding="utf-8")
        self.assertEqual(
            after, before.replace("model: composer-2.5\n", "model: composer-2.5[fast=false]\n")
        )
        self.agent("a-dev", None)
        self.assertEqual(cmr.check(self.root, apply=True), [])
        self.assertIn(
            "name: a-dev\nmodel: composer-2.5[fast=false]\n",
            (self.root / ".cursor/agents/a-dev.md").read_text(encoding="utf-8"),
        )

    def test_bare_preset_value_fails(self) -> None:
        self.cfg(CFG.replace('"composer-2.5[fast=false]"', "composer-2.5"))
        self.agent("a-dev", "composer-2.5")
        errs = cmr.check(self.root)
        self.assertTrue(any("preset lean" in e and "fast=false" in e for e in errs), errs)

    def test_unknown_agent_and_preset(self) -> None:
        self.agent("ghost", "inherit")
        self.assertTrue(any("ghost" in e for e in cmr.check(self.root)))
        with self.assertRaises(SystemExit):
            cmr.check(self.root, preset="missing")

    def test_model_errors(self) -> None:
        ok = (
            "inherit",
            "composer-2.5[fast=false]",
            "grok-4.7[reasoning_effort=high,fast=false]",
            "grok-4.7[fast=false]",
            "grok-4.6[effort=high,fast=false]",
            "claude-opus-5-5[fast=false]",
            "claude-opus-5-5[effort=high,fast=false]",
            "claude-opus-5[fast=false]",
            "claude-opus-4-7[fast=false]",
            "claude-fable-5-2[effort=low,fast=false]",
            "claude-sonnet-5-5",
            "claude-sonnet-5-5[reasoning_effort=high]",
            "claude-haiku-5-5",
            "claude-opus-4-8",
            "claude-fable-5-1",
            "deepseek-local",
        )
        for m in ok:
            self.assertEqual(cmr.model_errors(m), [], m)
        bad = {
            "grok-4.7": "fast=false",
            "composer-2.5": "fast=false",
            "composer-2.5-fast": "fast=false",
            "grok-4.7[reasoning_effort=high]": "fast=false",
            "composer-2.5[fast=true]": "fast must be false",
            "grok-4.7-high[fast=false]": "variant suffix",
            "grok-4.7[effort=high,fast=false]": "reasoning_effort",
            "grok-4.6[reasoning_effort=high,fast=false]": "takes effort",
            "composer-2.5[fats=false]": "unknown parameter",
            "gpt 5": "invalid model value",
            "claude-opus-5-5": "fast=false",
            "claude-opus-5": "fast=false",
            "claude-opus-4-7": "fast=false",
            "claude-fable-5-2[effort=high]": "fast=false",
            "claude-opus-5-5[fast=true]": "fast must be false",
            "claude-sonnet-5-5[fast=false]": "no fast parameter",
            "claude-haiku-4-5[fast=false]": "no fast parameter",
            "claude-opus-4-8[fast=false]": "no fast parameter",
            "claude-fable-5-1[fast=false]": "no fast parameter",
            "claude-opus-5-5[reasoning_effort=high,fast=false]": "names its level effort",
            "claude-sonnet-5-5[effort=high]": "names its level reasoning_effort",
        }
        for m, needle in bad.items():
            errs = cmr.model_errors(m)
            self.assertTrue(any(needle in e for e in errs), (m, errs))

    def test_repo_is_consistent(self) -> None:
        self.assertEqual(cmr.check(REPO), [])
        for p in sorted((REPO / ".cursor/agents").glob("*.md")):
            m = re.search(r"^model: (.+)$", p.read_text(encoding="utf-8"), re.MULTILINE)
            self.assertIsNotNone(m, p.name)
            self.assertEqual(cmr.model_errors(m.group(1).strip()), [], p.name)


if __name__ == "__main__":
    unittest.main()
