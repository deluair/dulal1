#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/5] Checking shell syntax, Python syntax, and lint..."
bash -n scripts/verify.sh
python3 -B - <<'PY'
import ast
import os
from pathlib import Path

root = Path.cwd()
skip_dirs = {".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
checked = 0
for cur, dirs, files in os.walk(root):
    dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
    for name in sorted(files):
        if name.endswith(".py"):
            p = Path(cur) / name
            ast.parse(p.read_text(encoding="utf-8"), filename=str(p.relative_to(root)))
            checked += 1
if checked == 0:
    raise SystemExit("FAIL: expected at least one Python file to syntax-check")
PY
if command -v ruff >/dev/null 2>&1; then
  ruff check --no-cache tests/
fi

echo "[2/5] Running automated test suite..."
python3 -B -m unittest discover -s tests -p "test_*.py" -v

echo "[3/5] Running privacy, path-leak, secret, and hosted-CI checks..."
python3 -B - <<'PY'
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
    ("local file URI", re.compile(r"\b" + "file" + r"://", re.I)),
    ("mesh VPN keyword", re.compile(r"\b" + "tail" + r"scale\b", re.I)),
    ("VPS provider host", re.compile(r"\b" + "ovh" + r"\.us\b", re.I)),
    ("IPv4 address literal", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("secret token", re.compile(
        "(?:" + "gh[opsu]" + r"_[A-Za-z0-9]{20,}|"
        + "github_pat" + r"_[A-Za-z0-9_]{20,}|"
        + "AI" + "za" + r"[0-9A-Za-z_-]{16,}|"
        + "AK" + "IA" + r"[0-9A-Z]{16}|"
        + "xox[baprs]" + r"-[A-Za-z0-9-]{10,}|"
        + r"\bsk" + r"-[A-Za-z0-9_-]{20,}|"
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
    hosted_inline_rx = re.compile(r"^\s*runs-on\s*:\s*.*(?:ubuntu|macos|windows)-", re.I | re.M)
    hosted_list_rx = re.compile(
        r"^\s*runs-on\s*:\s*\n(?:\s*-\s*[^\n]+\n)*?\s*-\s*['\"]?(?:ubuntu|macos|windows)-",
        re.I | re.M,
    )
    auto_block_rx = re.compile(
        r"^\s*(?:push|pull_request|pull_request_target|schedule|merge_group)\s*:", re.M
    )
    auto_inline_rx = re.compile(
        r"^\s*on\s*:\s*(?:\[[^\]]*\b(?:push|pull_request|pull_request_target|schedule|merge_group)\b[^\]]*\]|"
        r"(?:push|pull_request|pull_request_target|schedule|merge_group)\b)",
        re.M,
    )
    for wf in sorted(wf_dir.glob("*.y*ml")):
        raw_body = wf.read_text(encoding="utf-8")
        cleaned = "\n".join(re.sub(r"#.*$", "", ln) for ln in raw_body.splitlines())
        has_hosted = bool(hosted_inline_rx.search(cleaned) or hosted_list_rx.search(cleaned))
        has_auto = bool(auto_block_rx.search(cleaned) or auto_inline_rx.search(cleaned))
        if has_hosted and has_auto:
            errors.append(f".github/workflows/{wf.name}: billable automatic hosted runner")

if errors:
    print("FAIL: hygiene check found issues:", file=sys.stderr)
    for err in errors:
        print(f"  - {err}", file=sys.stderr)
    sys.exit(1)

print("PASS: zero privacy leaks, hardcoded paths, emails, IPs, secrets, or billable hosted workflows.")
PY

echo "[4/5] Verifying public-repository allowlist in README.md..."
python3 -B - <<'PY'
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
    "bd-gis-silicon",
    "econ-eval",
    "bd_gis",
    "bangladesh-rice-seasons",
    "bangladesh-brick-kilns",
    "bangladesh-water-ml",
    "bangladesh-1971-names",
}

readme = Path("README.md").read_text(encoding="utf-8")
raw_slugs = set(re.findall(r"https?://github\.com/deluair/([A-Za-z0-9_.-]*[A-Za-z0-9_-])", readme, re.I))
raw_slugs |= set(re.findall(r"https?://deluair\.github\.io/([A-Za-z0-9_.-]*[A-Za-z0-9_-])", readme, re.I))
raw_slugs |= set(re.findall(r"(?<![A-Za-z0-9_.-])deluair/([A-Za-z0-9_.-]*[A-Za-z0-9_-])", readme))
slugs = {s.removesuffix(".git") for s in raw_slugs}

unexpected = sorted(slugs - allowed)
if unexpected:
    print(f"FAIL: unverified or non-allowlisted deluair/* slug(s) in README.md: {unexpected}", file=sys.stderr)
    sys.exit(1)

print(f"PASS: all {len(slugs)} referenced deluair/* repositories are in the verified public allowlist.")
PY

if [[ "${CHECK_LIVE_URLS:-0}" == "1" ]]; then
  echo "[5/5] Probing external HTTPS links in README.md (CHECK_LIVE_URLS=1)..."
  python3 -B - <<'PY'
import concurrent.futures
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

readme = Path("README.md").read_text(encoding="utf-8")
md_urls = re.findall(r"\]\((https?://[^)\s]+)\)", readme)
auto_urls = re.findall(r"<(https?://[^>\s]+)>", readme)
urls = sorted(set(md_urls + auto_urls))
non_https = [u for u in urls if not u.startswith("https://")]
if non_https:
    print(f"FAIL: non-HTTPS URLs found in README.md: {non_https}", file=sys.stderr)
    sys.exit(1)

RETRYABLE_HTTP = {429, 500, 502, 503, 504}

def probe(url: str) -> tuple[str, int | None, str | None]:
    last_err = None
    last_code = None
    for attempt in range(2):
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
            last_code = exc.code
            last_err = f"HTTP {exc.code}"
            if exc.code in RETRYABLE_HTTP and attempt == 0:
                time.sleep(0.5)
                continue
            return (url, exc.code, last_err)
        except Exception as exc:  # noqa: BLE001
            last_err = str(exc)
            if attempt == 0:
                time.sleep(0.5)
    return (url, last_code, f"ERROR ({last_err})")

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
