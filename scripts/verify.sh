#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/4] Checking shell and Python syntax..."
bash -n scripts/verify.sh
python3 -m py_compile tests/test_profile_repo.py
if command -v ruff >/dev/null 2>&1; then
  ruff check tests/
fi

echo "[2/4] Running automated test suite..."
python3 -m unittest discover -s tests -p "test_*.py" -v

echo "[3/4] Running privacy, path-leak, secret, and hosted-CI checks..."
python3 - <<'PY'
import os
import re
import sys
from pathlib import Path

root = Path.cwd()
skip_dirs = {".git", "__pycache__", ".pytest_cache"}
patterns = [
    ("personal email", re.compile(r"[A-Za-z0-9._%+-]+@" + "gmail" + r"\." + "com", re.I)),
    ("macOS path", re.compile(r"(?<![A-Za-z0-9_])/" + "Users" + r"/")),
    ("Linux home path", re.compile(r"(?<![A-Za-z0-9_])/" + "home" + r"/")),
    ("Windows user path", re.compile(r"[A-Za-z]:\\" + "Users" + r"\\")),
    ("secret token", re.compile(
        "(?:" + "ghp" + r"_[A-Za-z0-9]{20,}|"
        + "github_pat" + r"_[A-Za-z0-9_]{20,}|"
        + "AIza" + r"[0-9A-Za-z_-]{16,}|"
        + "AKIA" + r"[0-9A-Z]{16}|"
        + r"\bsk" + r"-[A-Za-z0-9]{20,}|"
        + "BEGIN " + r"(?:RSA |EC |OPENSSH )?PRIVATE KEY)"
    )),
]

errors = []
for cur, dirs, files in os.walk(root):
    dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
    for name in sorted(files):
        p = Path(cur) / name
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = p.relative_to(root)
        for label, rx in patterns:
            m = rx.search(text)
            if m:
                errors.append(f"{rel}: {label} ({m.group(0)})")

wf_dir = root / ".github" / "workflows"
if wf_dir.exists():
    hosted_rx = re.compile(r"runs-on\s*:\s*.*(?:ubuntu|macos|windows)-", re.I)
    auto_rx = re.compile(r"^\s*(?:push|pull_request|schedule)\s*:", re.M)
    for wf in sorted(wf_dir.glob("*.y*ml")):
        body = wf.read_text(encoding="utf-8")
        if hosted_rx.search(body) and auto_rx.search(body):
            errors.append(f".github/workflows/{wf.name}: billable automatic hosted runner")

if errors:
    print("FAIL: hygiene check found issues:", file=sys.stderr)
    for err in errors:
        print(f"  - {err}", file=sys.stderr)
    sys.exit(1)

print("PASS: zero privacy leaks, hardcoded paths, secrets, or billable hosted workflows.")
PY

if [[ "${CHECK_LIVE_URLS:-0}" == "1" ]]; then
  echo "[4/4] Probing external HTTPS links in README.md (CHECK_LIVE_URLS=1)..."
  python3 - <<'PY'
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

readme = Path("README.md").read_text(encoding="utf-8")
urls = sorted(set(re.findall(r"\]\((https://[^)]+)\)", readme)))
failures = []
for url in urls:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; dulal1-link-check/1.0)"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            status = resp.status
    except urllib.error.HTTPError as exc:
        status = exc.code
    except Exception as exc:  # noqa: BLE001
        failures.append(f"{url} -> ERROR ({exc})")
        continue
    if status >= 400:
        failures.append(f"{url} -> HTTP {status}")
    else:
        print(f"  {status} {url}")

if failures:
    print("FAIL: unreachable URLs:", file=sys.stderr)
    for item in failures:
        print(f"  - {item}", file=sys.stderr)
    sys.exit(1)
print(f"PASS: all {len(urls)} external HTTPS links reachable.")
PY
else
  echo "[4/4] Skipping live HTTP link check (set CHECK_LIVE_URLS=1 to enable)."
fi

echo "ALL CHECKS PASSED."
