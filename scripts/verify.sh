#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/5] Checking shell syntax, Python syntax, and lint..."
bash -n scripts/verify.sh
python3 -B -c "import ast, pathlib; ast.parse(pathlib.Path('tests/test_profile_repo.py').read_text(encoding='utf-8'))"
if command -v ruff >/dev/null 2>&1; then
  ruff check --no-cache tests/
fi

echo "[2/5] Running automated test suite..."
python3 -B -m unittest discover -s tests -p "test_*.py" -v

echo "[3/5] Running privacy, path-leak, secret, and hosted-CI checks..."
python3 - <<'PY'
import os
import re
import sys
from pathlib import Path

root = Path.cwd()
skip_dirs = {".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
patterns = [
    ("personal email", re.compile(r"[A-Za-z0-9._%+-]+@" + "gmail" + r"\." + "com", re.I)),
    ("macOS path", re.compile(r"(?<![A-Za-z0-9_])/" + "Users" + r"/")),
    ("Linux home path", re.compile(r"(?<![A-Za-z0-9_])/" + "home" + r"/")),
    ("external volume path", re.compile(r"(?<![A-Za-z0-9_])/" + "Volumes" + r"/")),
    ("Windows user path", re.compile(r"[A-Za-z]:\\" + "Users" + r"\\")),
    ("mesh VPN keyword", re.compile(r"\b" + "tail" + r"scale\b", re.I)),
    ("VPS provider host", re.compile(r"\b" + "ovh" + r"\.us\b", re.I)),
    ("IPv4 address literal", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("secret token", re.compile(
        "(?:" + "ghp" + r"_[A-Za-z0-9]{20,}|"
        + "github_pat" + r"_[A-Za-z0-9_]{20,}|"
        + "AI" + "za" + r"[0-9A-Za-z_-]{16,}|"
        + "AK" + "IA" + r"[0-9A-Z]{16}|"
        + r"\bsk" + r"-[A-Za-z0-9]{20,}|"
        + "BEGIN " + r"(?:RSA |EC |OPENSSH )?PRIVATE " + "KEY)"
    )),
]

errors = []
for cur, dirs, files in os.walk(root):
    dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
    for name in sorted(files):
        p = Path(cur) / name
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = p.relative_to(root)
        for label, rx in patterns:
            m = rx.search(text)
            if m:
                errors.append(f"{rel}: {label} ({m.group(0)})")

readme = (root / "README.md").read_text(encoding="utf-8")
if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", readme):
    errors.append("README.md: unexpected email address literal")
if re.search(r"(?<![A-Za-z0-9_])~/", readme):
    errors.append("README.md: home-tilde path literal")
if re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", readme):
    errors.append("README.md: IPv4 address literal")

wf_dir = root / ".github" / "workflows"
if wf_dir.exists():
    hosted_rx = re.compile(r"runs-on\s*:\s*.*(?:ubuntu|macos|windows)-", re.I)
    auto_rx = re.compile(r"^\s*(?:push|pull_request|schedule|merge_group)\s*:", re.M)
    for wf in sorted(wf_dir.glob("*.y*ml")):
        body = wf.read_text(encoding="utf-8")
        if hosted_rx.search(body) and auto_rx.search(body):
            errors.append(f".github/workflows/{wf.name}: billable automatic hosted runner")

if errors:
    print("FAIL: hygiene check found issues:", file=sys.stderr)
    for err in errors:
        print(f"  - {err}", file=sys.stderr)
    sys.exit(1)

print("PASS: zero privacy leaks, hardcoded paths, emails, IPs, secrets, or billable hosted workflows.")
PY

echo "[4/5] Verifying public-repository allowlist in README.md..."
python3 - <<'PY'
import re
import sys
from pathlib import Path

allowed = {
    "dulal1",
    "hidalgo",
    "opensam",
    "supply-chain-atlas",
    "bangla-llm-bench",
    "arec530-trade-policy-lab",
    "command-to-silicon",
    "ppmlhdfe-silicon",
    "reghdfe-silicon",
    "hatalgebra-silicon",
    "covar-silicon",
    "econ-eval",
    "bd_gis",
    "bangladesh-rice-seasons",
    "bangladesh-brick-kilns",
    "bangladesh-water-ml",
    "bangladesh-1971-names",
}

readme = Path("README.md").read_text(encoding="utf-8")
slugs = set(re.findall(r"https://github\.com/deluair/([A-Za-z0-9_.-]+)", readme))
slugs |= set(re.findall(r"(?<![A-Za-z0-9_.-])deluair/([A-Za-z0-9_.-]+)", readme))

unexpected = sorted(slugs - allowed)
if unexpected:
    print(f"FAIL: unverified or non-allowlisted deluair/* slug(s) in README.md: {unexpected}", file=sys.stderr)
    sys.exit(1)

print(f"PASS: all {len(slugs)} referenced deluair/* repositories are in the verified public allowlist.")
PY

if [[ "${CHECK_LIVE_URLS:-0}" == "1" ]]; then
  echo "[5/5] Probing external HTTPS links in README.md (CHECK_LIVE_URLS=1)..."
  python3 - <<'PY'
import concurrent.futures
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

readme = Path("README.md").read_text(encoding="utf-8")
urls = sorted(set(re.findall(r"\]\((https://[^)]+)\)", readme)))

def probe(url: str) -> tuple[str, int | None, str | None]:
    last_err = None
    for _ in range(2):
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; dulal1-link-check/1.0)"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                final_url = resp.geturl()
                if url.startswith("https://github.com/") and "/login" in final_url:
                    return (url, resp.status, f"redirected to login ({final_url})")
                return (url, resp.status, None)
        except urllib.error.HTTPError as exc:
            return (url, exc.code, f"HTTP {exc.code}")
        except Exception as exc:  # noqa: BLE001
            last_err = str(exc)
    return (url, None, f"ERROR ({last_err})")

failures = []
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    for url, status, err in pool.map(probe, urls):
        if err or (status is not None and status >= 400):
            failures.append(f"{url} -> {err or f'HTTP {status}'}")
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
  echo "[5/5] Skipping live HTTP link check (set CHECK_LIVE_URLS=1 to enable)."
fi

echo "ALL CHECKS PASSED."
