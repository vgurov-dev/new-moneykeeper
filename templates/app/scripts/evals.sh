#!/usr/bin/env bash
set -euo pipefail
echo "evals.sh: manual LLM eval harness (not part of T0 check.sh)"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "${ROOT}/evals/reports"
echo "Place golden files under evals/<feature>/*.jsonl and write reports to evals/reports/"
