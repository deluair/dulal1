#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/5] Checking shell syntax, Python syntax, and lint..."
bash -n scripts/verify.sh
python3 -B scripts/profile_audit.py syntax
if command -v ruff >/dev/null 2>&1; then
  ruff check --no-cache scripts/ tests/
fi

echo "[2/5] Running automated test suite..."
python3 -B -m unittest discover -s tests -p "test_*.py" -v

echo "[3/5] Running privacy, path-leak, secret, and hosted-CI checks..."
python3 -B scripts/profile_audit.py hygiene

echo "[4/5] Verifying public-repository allowlist in README.md..."
python3 -B scripts/profile_audit.py allowlist

if [[ "${CHECK_LIVE_URLS:-0}" == "1" ]]; then
  echo "[5/5] Probing external HTTPS links in README.md (CHECK_LIVE_URLS=1)..."
  python3 -B scripts/profile_audit.py live-urls
else
  echo "[5/5] Skipping live HTTP link check (set CHECK_LIVE_URLS=1 to enable)."
fi

echo "ALL CHECKS PASSED."
