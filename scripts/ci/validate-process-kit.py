#!/usr/bin/env python3
"""Validate Layer 1 paths and Cursor frontmatter."""

from __future__ import annotations

import argparse
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/process/process-kit-manifest.md"
PATH_LINE = re.compile(r"^-\s+`([^`]+)`")
FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def manifest_paths() -> list[str]:
    text = MANIFEST.read_text(encoding="utf-8")
    paths: list[str] = []
    for line in text.splitlines():
        m = PATH_LINE.match(line.strip())
        if m:
            p = m.group(1)
            if p.endswith("/"):
                continue
            paths.append(p)
    return paths


def load_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = FRONTMATTER.match(text)
    if not m:
        raise ValueError(f"missing frontmatter: {path}")
    data = yaml.safe_load(m.group(1))
    if not isinstance(data, dict):
        raise TypeError(f"frontmatter not a mapping: {path}")
    return data


def skill_refs_in_docs() -> list[tuple[Path, str]]:
    refs: list[tuple[Path, str]] = []
    for p in ROOT.rglob("*.md"):
        if "node_modules" in p.parts:
            continue
        for m in re.finditer(
            r"\.cursor/skills/([a-z0-9-]+)", p.read_text(encoding="utf-8", errors="ignore")
        ):
            refs.append((p, m.group(1)))
    return refs


def validate(*, llm_required: bool = False) -> list[str]:
    errors: list[str] = []
    if not MANIFEST.is_file():
        return ["missing manifest"]

    for rel in manifest_paths():
        full = ROOT / rel
        if rel.startswith("templates/app/"):
            if rel == "templates/app/" and not full.is_dir():
                errors.append(f"missing directory: {rel}")
            continue
        if not full.exists():
            if rel.startswith(".cursor/skills/") and "llm-" in rel and not llm_required:
                continue
            errors.append(f"missing: {rel}")

    agents = ROOT / ".cursor/agents"
    for md in sorted(agents.glob("*.md")):
        try:
            meta = load_frontmatter(md)
        except (ValueError, yaml.YAMLError) as e:
            errors.append(str(e))
            continue
        if meta.get("name") != md.stem:
            errors.append(f"agent name mismatch: {md}")
        if "description" not in meta:
            errors.append(f"agent missing description: {md}")

    skills_root = ROOT / ".cursor/skills"
    for skill_md in sorted(skills_root.glob("*/SKILL.md")):
        try:
            meta = load_frontmatter(skill_md)
        except (ValueError, yaml.YAMLError) as e:
            errors.append(str(e))
            continue
        folder = skill_md.parent.name
        if meta.get("name") != folder:
            errors.append(f"skill name must match folder: {skill_md}")

    rules = ROOT / ".cursor/rules"
    for mdc in sorted(rules.glob("*.mdc")):
        try:
            load_frontmatter(mdc)
        except (ValueError, yaml.YAMLError) as e:
            errors.append(str(e))

    for doc, skill_name in skill_refs_in_docs():
        skill_dir = skills_root / skill_name
        if not skill_dir.is_dir():
            errors.append(f"unresolved skill ref {skill_name} in {doc.relative_to(ROOT)}")

    app_pyproject = ROOT / "templates/app/pyproject.toml"
    if not app_pyproject.is_file():
        errors.append("missing templates/app/pyproject.toml")

    return errors


class ManifestTests(unittest.TestCase):
    def test_manifest_non_empty(self) -> None:
        self.assertGreater(len(manifest_paths()), 20)

    def test_frontmatter_agent(self) -> None:
        p = ROOT / ".cursor/agents/pipeline-orchestrator.md"
        meta = load_frontmatter(p)
        self.assertEqual(meta["name"], "pipeline-orchestrator")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-self-tests", action="store_true")
    args = parser.parse_args()
    if args.run_self_tests:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ManifestTests)
        return 0 if unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful() else 1

    errors = validate()
    if errors:
        for e in errors:
            print(f"validate-process-kit: {e}", file=sys.stderr)
        return 1
    print("validate-process-kit: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
