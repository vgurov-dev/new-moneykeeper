#!/usr/bin/env python3
"""Cursor usage per cloud agent from the dashboard Usage CSV.

Groups rows by the Cloud Agent ID column (or by model), sums tokens, computes the cache-read
share and, when prices are given, an estimate in dollars. Columns are matched by name,
case-insensitive: Date, Cloud Agent ID, Model, Input (w/o Cache Write | w/ Cache Write | Input),
Cache Read, Output (Tokens), Total Tokens. Rows without an agent go to the "(no agent)" group.

Usage:

    python3 scripts/ci/usage-by-agent.py usage.csv [--by agent|model] [--top N] \\
        [--price MODEL=IN,CACHE_READ,OUT ...]

--price MODEL=IN,CACHE_READ,OUT sets the price per 1M tokens; MODEL matches as a substring of
the model name (the longest match wins). Without a price the $ column is empty.
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass, field
from pathlib import Path

NO_AGENT = "(no agent)"


@dataclass
class Group:
    key: str
    rows: int = 0
    input: int = 0
    cache_read: int = 0
    output: int = 0
    total: int = 0
    usd: float = 0.0
    priced: bool = False
    models: set[str] = field(default_factory=set)
    first: str = ""
    last: str = ""

    @property
    def cache_share(self) -> float:
        return self.cache_read / self.total if self.total else 0.0


def _num(value: str | None) -> int:
    if not value:
        return 0
    cleaned = value.replace(",", "").replace(" ", "").strip()
    try:
        return int(float(cleaned))
    except ValueError:
        return 0


def find_columns(header: list[str]) -> dict[str, str | None]:
    low = {h.strip().lower(): h for h in header}

    def pick(*names: str) -> str | None:
        for n in names:
            if n in low:
                return low[n]
        return None

    def contains(part: str, exclude: str = "") -> str | None:
        for k, h in low.items():
            if part in k and (not exclude or exclude not in k):
                return h
        return None

    return {
        "date": pick("date"),
        "agent": pick("cloud agent id", "cloud agent", "agent id") or contains("agent"),
        "model": pick("model"),
        "input": pick("input (w/o cache write)", "input (w/ cache write)", "input", "input tokens"),
        "cache_read": pick("cache read", "cache read tokens"),
        "output": pick("output", "output tokens") or contains("output"),
        "total": pick("total tokens", "total"),
    }


def parse_prices(items: list[str]) -> dict[str, tuple[float, float, float]]:
    prices: dict[str, tuple[float, float, float]] = {}
    for item in items:
        name, _, rest = item.partition("=")
        parts = [p.strip() for p in rest.split(",")]
        if not name or len(parts) != 3:
            raise ValueError(f"--price expects MODEL=IN,CACHE_READ,OUT, got {item!r}")
        prices[name.strip()] = (float(parts[0]), float(parts[1]), float(parts[2]))
    return prices


def price_for(model: str, prices: dict[str, tuple[float, float, float]]):
    best = None
    for name, p in prices.items():
        if name in model and (best is None or len(name) > len(best[0])):
            best = (name, p)
    return best[1] if best else None


def aggregate(
    rows: list[dict[str, str]],
    cols: dict[str, str | None],
    by: str,
    prices: dict[str, tuple[float, float, float]],
) -> list[Group]:
    groups: dict[str, Group] = {}
    for row in rows:
        model = (row.get(cols["model"] or "", "") or "").strip()
        if by == "model":
            key = model or "(unknown)"
        else:
            key = (row.get(cols["agent"] or "", "") or "").strip() or NO_AGENT
        g = groups.setdefault(key, Group(key))
        inp = _num(row.get(cols["input"] or ""))
        cache = _num(row.get(cols["cache_read"] or ""))
        out = _num(row.get(cols["output"] or ""))
        total = _num(row.get(cols["total"] or "")) or inp + cache + out
        g.rows += 1
        g.input += inp
        g.cache_read += cache
        g.output += out
        g.total += total
        if model:
            g.models.add(model)
        date = (row.get(cols["date"] or "", "") or "").strip()
        if date:
            g.first = min(g.first, date) if g.first else date
            g.last = max(g.last, date)
        p = price_for(model, prices)
        if p:
            g.usd += (inp * p[0] + cache * p[1] + out * p[2]) / 1_000_000
            g.priced = True
    return sorted(groups.values(), key=lambda g: (g.usd, g.total), reverse=True)


def render(groups: list[Group], by: str, top: int) -> str:
    head = "Agent" if by == "agent" else "Model"
    lines = [
        f"| {head} | Models | Rows | Tokens, M | Cache read % | $ | Period |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    total = Group("Total")
    for g in groups[:top] if top else groups:
        lines.append(
            f"| {g.key} | {', '.join(sorted(g.models))} | {g.rows} | {g.total / 1e6:.1f} | "
            f"{g.cache_share * 100:.0f} | {f'{g.usd:.2f}' if g.priced else ''} | {g.first[:10]}…{g.last[:10]} |"
        )
    for g in groups:
        total.rows += g.rows
        total.total += g.total
        total.cache_read += g.cache_read
        total.usd += g.usd
        total.priced = total.priced or g.priced
    lines.append(
        f"| **Total** | | {total.rows} | {total.total / 1e6:.1f} | {total.cache_share * 100:.0f} | "
        f"{f'{total.usd:.2f}' if total.priced else ''} | |"
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", type=Path)
    ap.add_argument("--by", choices=("agent", "model"), default="agent")
    ap.add_argument("--price", action="append", default=[], metavar="MODEL=IN,CACHE_READ,OUT")
    ap.add_argument("--top", type=int, default=0, help="show only the first N groups")
    args = ap.parse_args(argv)
    try:
        prices = parse_prices(args.price)
    except ValueError as exc:
        print(f"usage-by-agent: {exc}", file=sys.stderr)
        return 2
    with args.csv.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = find_columns(reader.fieldnames or [])
        missing = [k for k in ("model", "cache_read") if not cols[k]]
        if args.by == "agent" and not cols["agent"]:
            missing.append("agent")
        if missing:
            print(f"usage-by-agent: columns not found: {', '.join(missing)}", file=sys.stderr)
            return 2
        rows = list(reader)
    print(render(aggregate(rows, cols, args.by, prices), args.by, args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
