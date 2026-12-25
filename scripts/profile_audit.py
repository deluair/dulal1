#!/usr/bin/env python3
"""Zero-dependency verification and audit engine for deluair/dulal1."""

from __future__ import annotations

import argparse
import ast
import concurrent.futures
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

SKIP_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"})
WORKFLOW_SUFFIXES = frozenset({".yml", ".yaml"})

# Strict allowlist of verified public non-fork repositories under github.com/deluair.
# Any unlisted deluair/<slug> reference fails verification without embedding private names.
VERIFIED_PUBLIC_REPOS = frozenset(
    {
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
)

# Build regex patterns programmatically so source files never embed literal trigger matches.
HYGIENE_PATTERNS: dict[str, re.Pattern[str]] = {
    "personal gmail leak": re.compile(
        r"[A-Za-z0-9._%+-]+@" + "gmail" + r"\." + "com", re.IGNORECASE
    ),
    "macOS user path leak": re.compile(r"(?<![A-Za-z0-9_])/" + "Users" + r"/"),
    "Linux home path leak": re.compile(r"(?<![A-Za-z0-9_])/" + "home" + r"/"),
    "external volume path leak": re.compile(r"(?<![A-Za-z0-9_])/" + "Volumes" + r"/"),
    "Windows user path leak": re.compile(r"[A-Za-z]:\\" + "Users" + r"\\"),
    "local file URI leak": re.compile(r"\b" + "file" + r"://", re.IGNORECASE),
    "mesh VPN keyword leak": re.compile(r"\b" + "tail" + r"scale\b", re.IGNORECASE),
    "VPS provider host leak": re.compile(r"\b" + "ovh" + r"\.us\b", re.IGNORECASE),
    "IPv4 address literal": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "GitHub token": re.compile("gh[opsu]" + r"_[A-Za-z0-9]{20,}"),
    "GitHub fine-grained token": re.compile("github_pat" + r"_[A-Za-z0-9_]{20,}"),
    "Google API key": re.compile("AI" + "za" + r"[0-9A-Za-z_-]{16,}"),
    "AWS access key": re.compile("AK" + "IA" + r"[0-9A-Z]{16}"),
    "Slack token": re.compile("xox[baprs]" + r"-[A-Za-z0-9-]{10,}"),
    "API secret key": re.compile(r"\bsk" + r"-[A-Za-z0-9_-]{20,}"),
    "PEM key block": re.compile("BEGIN " + r"(?:RSA |EC |OPENSSH )?PRIVATE " + "KEY"),
}

_HOSTED_LABEL = r"(?:ubuntu|macos|windows)-[A-Za-z0-9._-]+"
_AUTO_TRIGGER = r"(?:push|pull_request|pull_request_target|schedule|merge_group)"

HOSTED_INLINE_RE = re.compile(
    rf"^\s*runs-on\s*:\s*(?!.*\bself-hosted\b).*['\"]?{_HOSTED_LABEL}",
    re.IGNORECASE | re.MULTILINE,
)
HOSTED_LIST_RE = re.compile(
    r"^\s*runs-on\s*:\s*\n((?:\s*-\s*[^\n]+(?:\n|$))+)",
    re.IGNORECASE | re.MULTILINE,
)
HOSTED_MATRIX_RUNS_ON_RE = re.compile(
    r"^\s*runs-on\s*:\s*['\"]?\$\{\{\s*matrix\.[A-Za-z0-9_-]+\s*\}\}['\"]?\s*$",
    re.IGNORECASE | re.MULTILINE,
)
HOSTED_LABEL_RE = re.compile(rf"\b{_HOSTED_LABEL}\b", re.IGNORECASE)
AUTO_BLOCK_RE = re.compile(rf"^\s*{_AUTO_TRIGGER}\s*:", re.MULTILINE)
AUTO_INLINE_RE = re.compile(
    rf"^\s*['\"]?on['\"]?\s*:\s*(?:\[[^\]]*\b{_AUTO_TRIGGER}\b[^\]]*\]|['\"]?{_AUTO_TRIGGER}['\"]?\b)",
    re.MULTILINE,
)
AUTO_LIST_RE = re.compile(
    r"^\s*['\"]?on['\"]?\s*:\s*\n((?:\s*-\s*[^\n]+(?:\n|$))+)",
    re.MULTILINE,
)
AUTO_LIST_ITEM_RE = re.compile(rf"^\s*-\s*['\"]?{_AUTO_TRIGGER}['\"]?\s*$", re.MULTILINE)

FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
RETRYABLE_HTTP = frozenset({429, 500, 502, 503, 504})


def _fence_state_step(
    line: str, fence_char: str | None, fence_len: int
) -> tuple[bool, str | None, int, str]:
    """Advance CommonMark fenced-code state for a single line.

    Returns (is_fence_line, new_fence_char, new_fence_len, info_string).
    """
    match = FENCE_OPEN_RE.match(line)
    if not match:
        return (False, fence_char, fence_len, "")
    marker, rest = match.group(1), match.group(2)
    ch, length = marker[0], len(marker)
    if fence_char is None:
        # Backtick info strings cannot contain backticks in CommonMark.
        if ch == "`" and "`" in rest:
            return (False, None, 0, "")
        return (True, ch, length, rest.strip())
    if ch == fence_char and length >= fence_len and not rest.strip():
        return (True, None, 0, "")
    return (False, fence_char, fence_len, "")


def has_balanced_fences(text: str) -> bool:
    """Return True iff every CommonMark fenced code block in text is properly closed."""
    fence_char: str | None = None
    fence_len = 0
    for line in text.splitlines():
        _, fence_char, fence_len, _ = _fence_state_step(line, fence_char, fence_len)
    return fence_char is None


def strip_fenced_code_blocks(text: str) -> str:
    """Remove CommonMark fenced code blocks while preserving surrounding prose."""
    out_lines: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.splitlines():
        is_fence, next_char, next_len, _ = _fence_state_step(line, fence_char, fence_len)
        if is_fence:
            fence_char, fence_len = next_char, next_len
            continue
        if fence_char is None:
            out_lines.append(line)
    return "\n".join(out_lines)


def extract_fenced_blocks(text: str, language: str) -> list[str]:
    """Return contents of CommonMark fenced code blocks tagged with the given language."""
    blocks: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    capture = False
    current: list[str] = []
    target_lang = language.strip().lower()

    for line in text.splitlines():
        is_fence, next_char, next_len, info = _fence_state_step(line, fence_char, fence_len)
        if is_fence:
            if fence_char is None:
                lang_token = info.split()[0].lower() if info else ""
                capture = lang_token == target_lang
                current = []
            else:
                if capture:
                    blocks.append("\n".join(current))
                capture = False
                current = []
            fence_char, fence_len = next_char, next_len
            continue
        if capture:
            current.append(line)
    return blocks


def github_heading_slug(heading: str) -> str:
    """Compute a normalized Markdown heading anchor slug."""
    plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
    plain = plain.replace("`", "")
    slug = plain.strip().lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"\s+", "-", slug)
    return slug


def extract_deluair_slugs(text: str) -> set[str]:
    """Extract normalized deluair/* repository slugs from GitHub, Pages, raw, and shorthand refs."""
    patterns = (
        r"https?://(?:www\.)?github\.com/deluair/([A-Za-z0-9_.-]*[A-Za-z0-9_-])",
        r"https?://raw\.githubusercontent\.com/deluair/([A-Za-z0-9_.-]*[A-Za-z0-9_-])",
        r"https?://deluair\.github\.io/([A-Za-z0-9_.-]*[A-Za-z0-9_-])",
        r"(?<![A-Za-z0-9_.-])deluair/([A-Za-z0-9_.-]*[A-Za-z0-9_-])",
    )
    raw: set[str] = set()
    for pattern in patterns:
        raw |= set(re.findall(pattern, text, re.IGNORECASE))
    return {re.sub(r"\.git$", "", slug, flags=re.IGNORECASE) for slug in raw}


def find_unallowlisted_slugs(
    text: str, allowlist: frozenset[str] = VERIFIED_PUBLIC_REPOS
) -> list[str]:
    """Return sorted deluair/* slugs in text that are not in the public allowlist."""
    allowed_lower = {slug.lower() for slug in allowlist}
    return sorted(slug for slug in extract_deluair_slugs(text) if slug.lower() not in allowed_lower)


def has_billable_hosted_workflow(yaml_text: str) -> bool:
    """Return True if a GitHub Actions workflow runs hosted runners on an automatic trigger."""
    cleaned = "\n".join(re.sub(r"#.*$", "", line) for line in yaml_text.splitlines())

    has_hosted = bool(HOSTED_INLINE_RE.search(cleaned))
    if not has_hosted:
        for match in HOSTED_LIST_RE.finditer(cleaned):
            block = match.group(1)
            if not re.search(r"\bself-hosted\b", block, re.IGNORECASE) and HOSTED_LABEL_RE.search(
                block
            ):
                has_hosted = True
                break
    if not has_hosted and HOSTED_MATRIX_RUNS_ON_RE.search(cleaned):
        non_self_hosted = "\n".join(
            line
            for line in cleaned.splitlines()
            if not re.search(r"\bself-hosted\b", line, re.IGNORECASE)
        )
        if HOSTED_LABEL_RE.search(non_self_hosted):
            has_hosted = True

    has_auto = bool(AUTO_BLOCK_RE.search(cleaned) or AUTO_INLINE_RE.search(cleaned))
    if not has_auto:
        for match in AUTO_LIST_RE.finditer(cleaned):
            if AUTO_LIST_ITEM_RE.search(match.group(1)):
                has_auto = True
                break
    return has_hosted and has_auto


def scan_hygiene_violations(text: str) -> list[tuple[str, str]]:
    """Return all (label, matched_text) privacy, path, or secret violations in text."""
    hits: list[tuple[str, str]] = []
    for label, regex in HYGIENE_PATTERNS.items():
        match = regex.search(text)
        if match:
            hits.append((label, match.group(0)))
    return hits


def iter_repo_text_files(repo_root: Path) -> list[Path]:
    """Collect all non-symlink UTF-8 text files inside repo_root (skipping binary/cache files)."""
    resolved_root = repo_root.resolve()
    files: list[Path] = []
    for cur, dirnames, filenames in os.walk(resolved_root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            path = Path(cur) / name
            if path.is_symlink():
                continue
            try:
                raw = path.read_bytes()
            except OSError:
                continue
            if b"\x00" in raw:
                continue
            try:
                raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            files.append(path)
    return files


def extract_markdown_links(prose: str) -> list[tuple[str, str]]:
    """Extract (label, target) Markdown inline links, including empty targets."""
    return re.findall(r"\[([^\]]+)\]\(([^)]*)\)", prose)


def extract_external_urls(markdown_text: str) -> list[str]:
    """Extract sorted unique external HTTP(S) URLs outside fenced code blocks."""
    prose = strip_fenced_code_blocks(markdown_text)
    md_urls = re.findall(r"\]\((https?://[^)\s]+)\)", prose)
    auto_urls = re.findall(r"<(https?://[^>\s]+)>", prose)
    ref_urls = re.findall(r"^\s*\[[^\]]+\]:\s*(https?://\S+)", prose, re.MULTILINE)
    return sorted(set(md_urls + auto_urls + ref_urls))


def validate_markdown_target(
    target: str, repo_root: Path, heading_slugs: set[str]
) -> str | None:
    """Validate a single Markdown link target; return an error message or None if valid."""
    if not target:
        return "empty link target"
    if any(ch.isspace() for ch in target):
        return f"whitespace in link target: {target!r}"

    if target.startswith("#"):
        anchor = target[1:]
        if not anchor or anchor not in heading_slugs:
            return f"broken local heading anchor '{target}'"
        return None

    parsed = urlparse(target)
    if parsed.scheme:
        if parsed.scheme != "https":
            return f"disallowed URI scheme '{parsed.scheme}' (must be https): {target}"
        if "." not in parsed.netloc:
            return f"invalid host in URL: {target}"
        return None

    rel_part, _, fragment = target.partition("#")
    if not rel_part or rel_part in {".", "./"}:
        return f"empty or directory-only relative link: {target}"

    resolved_root = repo_root.resolve()
    rel_path = (resolved_root / rel_part).resolve()
    if not rel_path.is_relative_to(resolved_root):
        return f"relative link escapes repository root: {target}"
    if not rel_path.exists():
        return f"broken relative link: {target}"
    if not rel_path.is_file():
        return f"relative link must point to a file, not a directory: {target}"
    if fragment and rel_path == resolved_root / "README.md" and fragment not in heading_slugs:
        return f"broken README.md heading fragment '{target}'"
    return None


def probe_url(url: str, timeout: float = 12.0) -> tuple[str, int | None, str | None]:
    """Probe a single HTTPS URL with one retry on transient errors."""
    last_err: str | None = None
    last_code: int | None = None
    for attempt in range(2):
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; dulal1-link-check/1.0)"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                final_url = resp.geturl()
                if not final_url.startswith("https://"):
                    return (url, resp.status, f"downgraded redirect to non-HTTPS ({final_url})")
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


def check_syntax(repo_root: Path) -> int:
    """AST-parse every Python file in repo_root."""
    py_files = [p for p in iter_repo_text_files(repo_root) if p.suffix == ".py"]
    if not py_files:
        print("FAIL: expected at least one Python file to syntax-check", file=sys.stderr)
        return 1
    for path in py_files:
        rel = path.relative_to(repo_root.resolve())
        ast.parse(path.read_text(encoding="utf-8"), filename=str(rel))
    return 0


def check_hygiene(repo_root: Path) -> int:
    """Run privacy, path-leak, secret, README-literal, and hosted-CI checks."""
    resolved_root = repo_root.resolve()
    errors: list[str] = []

    for path in iter_repo_text_files(resolved_root):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(resolved_root)
        for label, matched in scan_hygiene_violations(text):
            errors.append(f"{rel}: {label} ({matched})")

    readme = (resolved_root / "README.md").read_text(encoding="utf-8")
    if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", readme):
        errors.append("README.md: unexpected email address literal")
    if re.search(r"(?<![A-Za-z0-9_])~/", readme):
        errors.append("README.md: home-tilde path literal")
    if re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", readme):
        errors.append("README.md: IPv4 address literal")

    wf_dir = resolved_root / ".github" / "workflows"
    if wf_dir.exists():
        for wf in sorted(wf_dir.iterdir()):
            if (
                wf.is_file()
                and wf.suffix.lower() in WORKFLOW_SUFFIXES
                and has_billable_hosted_workflow(wf.read_text(encoding="utf-8"))
            ):
                errors.append(f".github/workflows/{wf.name}: billable automatic hosted runner")

    if errors:
        print("FAIL: hygiene check found issues:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("PASS: zero privacy leaks, hardcoded paths, emails, IPs, secrets, or billable hosted workflows.")
    return 0


def check_allowlist(repo_root: Path) -> int:
    """Verify every deluair/* reference in README.md is on the verified public allowlist."""
    readme = (repo_root.resolve() / "README.md").read_text(encoding="utf-8")
    slugs = extract_deluair_slugs(readme)
    unexpected = find_unallowlisted_slugs(readme)
    if unexpected:
        print(
            f"FAIL: unverified or non-allowlisted deluair/* slug(s) in README.md: {unexpected}",
            file=sys.stderr,
        )
        return 1
    print(f"PASS: all {len(slugs)} referenced deluair/* repositories are in the verified public allowlist.")
    return 0


def check_live_urls(repo_root: Path) -> int:
    """Probe every external HTTPS URL in README.md in parallel."""
    readme = (repo_root.resolve() / "README.md").read_text(encoding="utf-8")
    urls = extract_external_urls(readme)
    non_https = [u for u in urls if not u.startswith("https://")]
    if non_https:
        print(f"FAIL: non-HTTPS URLs found in README.md: {non_https}", file=sys.stderr)
        return 1

    failures: list[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for url, status, err in pool.map(probe_url, urls):
            if err or (status is not None and status >= 400):
                failures.append(f"{url} -> {err or f'HTTP {status}'}")
            else:
                print(f"  {status} {url}")

    if failures:
        print("FAIL: unreachable URLs:", file=sys.stderr)
        for item in failures:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print(f"PASS: all {len(urls)} external HTTPS links reachable.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit deluair/dulal1 repository integrity.")
    parser.add_argument(
        "command",
        choices=("syntax", "hygiene", "allowlist", "live-urls"),
        help="Verification check to execute.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory.",
    )
    args = parser.parse_args(argv)
    dispatch = {
        "syntax": check_syntax,
        "hygiene": check_hygiene,
        "allowlist": check_allowlist,
        "live-urls": check_live_urls,
    }
    return dispatch[args.command](args.root)


if __name__ == "__main__":
    raise SystemExit(main())
