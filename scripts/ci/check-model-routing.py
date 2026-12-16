#!/usr/bin/env python3
"""check-model-routing: `model:` in each .cursor/agents/<role>.md matches the active preset in docs/process/model-routing.yaml.

  python3 scripts/ci/check-model-routing.py                  # exit 1 on drift or invalid model value
  python3 scripts/ci/check-model-routing.py --apply          # rewrite agent frontmatter from the preset
  python3 scripts/ci/check-model-routing.py --preset <name>  # check another preset

Cursor takes `inherit` or a model id with parameters in brackets:
  grok-4.7[reasoning_effort=high,fast=false]   composer-2.5[fast=false]
A bare grok-* / composer-* id runs the Fast variant (billed 2x), so `fast=false` is required for those
families, and for claude-opus-5-5, claude-opus-5, claude-opus-4-7, claude-fable-5-2 (other Claude models have no
fast parameter, so naming it there fails too). A typo in a key, or a variant suffix in the id (grok-4.7-high[fast=false]), is not recognized and the role
silently falls back to the parent model, so unknown keys and suffixes fail the check.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)

MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[a-z_]+=[a-z0-9]+(,[a-z_]+=[a-z0-9]+)*\])?$")
# Families whose bare id runs the Fast variant (billed 2x).
FAST_DEFAULT_FAMILIES = ("grok-", "composer-")
PARAM_KEYS = ("fast", "max", "reasoning_effort", "effort")
# Claude: the fast parameter exists only on the listed ids; the effort key name depends on the model.
CLAUDE_FAST_IDS = ("claude-opus-5-5", "claude-opus-5", "claude-opus-4-7", "claude-fable-5-2")
CLAUDE_NO_FAST_IDS = (
    "claude-sonnet-5-5",
    "claude-sonnet-5",
    "claude-sonnet-4-6",
    "claude-haiku-5-5",
    "claude-haiku-4-5",
    "claude-opus-4-8",
    "claude-opus-4-6",
    "claude-opus-4-5",
    "claude-fable-5-1",
    "claude-fable-5",
)
CLAUDE_EFFORT_KEY = {
    "claude-opus-5-5": "effort",
    "claude-opus-5": "effort",
    "claude-opus-4-7": "effort",
    "claude-fable-5-2": "effort",
    "claude-sonnet-5-5": "reasoning_effort",
    "claude-haiku-5-5": "reasoning_effort",
}
VARIANT_SUFFIX_RE = re.compile(r"-(?:fast|max|high|medium|low|xhigh|thinking)$")


def model_errors(model: object) -> list[str]:
    """Problems with a `model:` value: bare Fast-default id, mistyped parameter, variant suffix next to brackets."""
    if model == "inherit":
        return []
    if not isinstance(model, str) or not MODEL_RE.match(model):
        return [f"invalid model value {model!r}"]
    m = re.match(r"^([^\[]+)(?:\[(.*)\])?$", model)
    assert m
    base = m.group(1)
    params = dict(kv.split("=", 1) for kv in m.group(2).split(",")) if m.group(2) else {}
    errs: list[str] = []
    unknown = sorted(set(params) - set(PARAM_KEYS))
    if unknown:
        errs.append(
            f"{model!r}: unknown parameter {', '.join(unknown)} (allowed: {', '.join(PARAM_KEYS)}); a typo makes the role fall back to the parent model"
        )
    if params and VARIANT_SUFFIX_RE.search(base):
        errs.append(
            f"{model!r}: variant suffix in id {base!r} next to parameters; keep the base id and set variants by parameter"
        )
    if base.startswith("grok-4.7") and "effort" in params:
        errs.append(f"{model!r}: grok-4.7 takes reasoning_effort, not effort")
    if base.startswith("grok-4.6") and "reasoning_effort" in params:
        errs.append(f"{model!r}: grok-4.6 takes effort, not reasoning_effort")
    if base in CLAUDE_FAST_IDS:
        if "fast" not in params:
            errs.append(
                f"{model!r}: {base} has a Fast variant; without fast=false the role runs it; write {base}[fast=false]"
            )
        elif params["fast"] != "false":
            errs.append(f"{model!r}: fast must be false")
    if base in CLAUDE_NO_FAST_IDS and "fast" in params:
        errs.append(
            f"{model!r}: {base} has no fast parameter; an unknown key makes the role fall back to the parent model"
        )
    key = CLAUDE_EFFORT_KEY.get(base)
    wrong = sorted(({"effort", "reasoning_effort"} - {key}) & set(params)) if key else []
    if wrong:
        errs.append(f"{model!r}: {base} names its level {key}, not {wrong[0]}")
    if base.startswith(FAST_DEFAULT_FAMILIES):
        if "fast" not in params:
            errs.append(
                f"{model!r}: without fast=false the role runs the Fast variant (billed 2x); write {base}[fast=false]"
            )
        elif params["fast"] != "false":
            errs.append(f"{model!r}: fast must be false")
    return errs


def load_preset(routing: dict, name: str) -> dict[str, str]:
    presets = routing.get("presets", {})
    if name not in presets:
        raise SystemExit(f"unknown preset: {name}")
    agents = presets[name].get("agents", {})
    return {str(k): str(v) for k, v in agents.items()}


def read_agent(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    m = FRONTMATTER.match(text)
    if not m:
        raise ValueError(f"no frontmatter: {path}")
    meta = yaml.safe_load(m.group(1))
    body = text[m.end() :]
    return meta, body


def set_model(path: Path, model: str) -> None:
    """Replace (or insert after `name:`) the `model:` line in the frontmatter; the rest of the file stays byte-identical."""
    text = path.read_text(encoding="utf-8")
    m = FRONTMATTER.match(text)
    if not m:
        raise ValueError(f"no frontmatter: {path}")
    lines = m.group(1).split("\n")
    idx = next((i for i, ln in enumerate(lines) if ln.startswith("model:")), None)
    if idx is None:
        idx = next((i for i, ln in enumerate(lines) if ln.startswith("name:")), -1) + 1
        lines.insert(idx, f"model: {model}")
    else:
        lines[idx] = f"model: {model}"
    path.write_text(text[: m.start(1)] + "\n".join(lines) + text[m.end(1) :], encoding="utf-8")


def check(root: Path, preset: str | None = None, apply: bool = False) -> list[str]:
    routing = (
        yaml.safe_load((root / "docs/process/model-routing.yaml").read_text(encoding="utf-8")) or {}
    )
    errors: list[str] = []
    for pname, pdata in (routing.get("presets") or {}).items():
        for role, model in ((pdata or {}).get("agents") or {}).items():
            errors.extend(f"preset {pname}: {role}: {e}" for e in model_errors(model))
    name = preset or routing.get("default_preset", "cloud-pro-lean")
    expected = load_preset(routing, name)
    for path in sorted((root / ".cursor/agents").glob("*.md")):
        role = path.stem
        if role not in expected:
            errors.append(f"agent not in routing: {role}")
            continue
        meta, _ = read_agent(path)
        current = meta.get("model")
        want = expected[role]
        if current != want:
            if apply:
                set_model(path, want)
                print(f"updated {role} model -> {want}")
            else:
                errors.append(f"{role}: model {current!r} expected {want!r}")
        if not (apply and current != want):
            errors.extend(f"{role}: {e}" for e in model_errors(current))
    return list(dict.fromkeys(errors))


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--preset", default=None)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()

    errors = check(args.root, args.preset, args.apply)
    if errors:
        for e in errors:
            print(f"check-model-routing: {e}", file=sys.stderr)
        return 1
    routing = yaml.safe_load(
        (args.root / "docs/process/model-routing.yaml").read_text(encoding="utf-8")
    )
    print(
        f"check-model-routing: ok ({args.preset or routing.get('default_preset', 'cloud-pro-lean')})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
