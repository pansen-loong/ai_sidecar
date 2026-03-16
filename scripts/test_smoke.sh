#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if command -v conda >/dev/null 2>&1; then
  echo "[smoke] running pytest in conda env: longzhou"
  conda run -n longzhou pytest -q
else
  echo "[smoke] conda not found, fallback to local python"
  python -m pytest -q
fi
