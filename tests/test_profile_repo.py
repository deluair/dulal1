"""Automated integrity, formatting, link, Mermaid, and hygiene tests for deluair/dulal1."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
README_PATH = REPO_ROOT / "README.md"
VERIFY_SCRIPT_PATH = REPO_ROOT / "scripts" / "verify.sh"

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
TEXT_SUFFIXES = {".md", ".py", ".sh", ".yml", ".yaml", ".json", ".toml", ".txt", ""}

SUPPORTED_MERMAID_TYPES = (
    "flowchart ",
    "graph ",
    "sequenceDiagram",
    "stateDiagram",
    "classDiagram",
    "erDiagram",
    "xychart-beta",
)

CANONICAL_URLS = (
    "https://deluair.com",
    "https://deluair.com/consultancy/",
    "https://deluair.com/m4a/",
    "https://bdpolicylab.com",
    "https://bdpolicylab.com/twin",
    "https://tradeweave.org",
    "https://finobservatory.org",
    "https://bdfacts.org",
    "https://github.com/deluair",
    "https://github.com/deluair/hidalgo",
    "https://github.com/deluair/opensam",
    "https://github.com/deluair/supply-chain-atlas",
    "https://github.com/deluair/bangla-llm-bench",
    "https://github.com/deluair/arec530-trade-policy-lab",
    "https://github.com/deluair/command-to-silicon",
    "https://github.com/deluair/bangladesh-1971-names",
    "https://linkedin.com/in/mddeluairhossen",
    "https://x.com/DeluairHossen",
    "https://scholar.google.com/citations?user=D2tL-aUAAAAJ",
)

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
        "econ-eval",
        "bd_gis",
        "bangladesh-rice-seasons",
        "bangladesh-brick-kilns",
        "bangladesh-water-ml",
        "bangladesh-1971-names",
    }
)


def strip_fenced_code_blocks(text: str) -> str:
    """Remove triple-backtick fenced blocks while keeping surrounding prose."""
    out_lines: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out_lines.append(line)
    return "\n".join(out_lines)


def extract_fenced_blocks(text: str, language: str) -> list[str]:
    """Return contents of fenced code blocks tagged with the given language."""
    blocks: list[str] = []
    in_fence = False
    capture = False
    current: list[str] = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("```"):
            if not in_fence:
                in_fence = True
                tag = stripped[3:].strip().lower()
                capture = tag == language.lower()
                current = []
            else:
                if capture:
                    blocks.append("\n".join(current))
                in_fence = False
                capture = False
                current = []
            continue
        if capture:
            current.append(line)
    return blocks


def github_heading_slug(heading: str) -> str:
    """Compute a GitHub-style anchor slug from a Markdown heading."""
    slug = heading.strip().lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"\s+", "-", slug)
    return slug


def iter_repo_text_files() -> list[Path]:
    """Collect all non-ignored UTF-8 repository text files for hygiene scanning."""
    files: list[Path] = []
    for root, dirnames, filenames in os.walk(REPO_ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            path = Path(root) / name
            if path.suffix.lower() in TEXT_SUFFIXES or name.startswith("."):
                try:
                    path.read_text(encoding="utf-8")
                except (UnicodeDecodeError, OSError):
                    continue
                files.append(path)
    return files


class TestProfileRepo(unittest.TestCase):
    """End-to-end checks for README quality, links, public safety, and local CI hygiene."""

    def setUp(self) -> None:
        self.readme_raw = README_PATH.read_bytes()
        self.readme_text = self.readme_raw.decode("utf-8")
        self.readme_prose = strip_fenced_code_blocks(self.readme_text)

    def test_readme_heading_structure(self) -> None:
        lines = self.readme_prose.splitlines()
        self.assertTrue(lines, "README.md must not be empty")
        self.assertEqual(
            lines[0],
            "# Md Deluair Hossen, Ph.D.",
            "README.md must open with the canonical H1 heading",
        )

        headings: list[tuple[int, str]] = []
        for line in lines:
            match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
            if match:
                headings.append((len(match.group(1)), match.group(2)))

        h1_count = sum(1 for level, _ in headings if level == 1)
        self.assertEqual(h1_count, 1, "README.md must have exactly one H1 heading")

        prev_level = 0
        for level, title in headings:
            if prev_level:
                self.assertLessEqual(
                    level - prev_level,
                    1,
                    f"Heading level skipped before '{title}' (H{prev_level} -> H{level})",
                )
            prev_level = level

        h2_titles = {title for level, title in headings if level == 2}
        required_sections = {
            "Flagship Platforms",
            "Selected Open-Source Repositories",
            "Architecture",
            "Verification",
            "Profiles",
            "Scope and Limitations",
        }
        missing = required_sections - h2_titles
        self.assertFalse(missing, f"Missing required H2 sections: {sorted(missing)}")

    def test_markdown_formatting_hygiene(self) -> None:
        self.assertNotIn(b"\r\n", self.readme_raw, "README.md must use LF line endings")
        self.assertTrue(
            self.readme_text.endswith("\n") and not self.readme_text.endswith("\n\n"),
            "README.md must end with a single trailing newline",
        )

        fence_count = sum(
            1 for line in self.readme_text.splitlines() if line.lstrip().startswith("```")
        )
        self.assertEqual(fence_count % 2, 0, "Unbalanced fenced code blocks in README.md")

        for lineno, line in enumerate(self.readme_text.splitlines(), start=1):
            self.assertEqual(
                line,
                line.rstrip(" \t"),
                f"Trailing whitespace on README.md line {lineno}",
            )

        banned_markers = (
            "TODO",
            "FIXME",
            "TBD",
            "Lorem ipsum",
            "Cite This",
            "OM" + "TT",
            "cutting-edge",
            "revolutionary",
            "game-changing",
            "groundbreaking",
            "in conclusion",
        )
        for marker in banned_markers:
            self.assertNotRegex(
                self.readme_text,
                rf"(?i)\b{re.escape(marker)}\b",
                f"Disallowed marker or cliché '{marker}' found in README.md",
            )

        self.assertNotIn(" -- ", self.readme_prose, "Use em-dash rather than ASCII ' -- '")

    def test_identity_and_vintage_accuracy(self) -> None:
        lower = self.readme_prose.lower()
        self.assertIn("international trade economist", lower)
        self.assertIn("bangladesh bank", lower)
        self.assertNotIn(
            "agricultural economist",
            lower,
            "Author self-identifies as an international trade economist, not agricultural economist",
        )

        stale_claims = ("5,022 products", "30 years", "238 countries")
        for stale in stale_claims:
            self.assertNotIn(
                stale,
                self.readme_prose,
                f"Stale pre-audit TradeWeave claim '{stale}' must not appear in README.md",
            )

    def test_silicon_empirical_benchmark_honesty(self) -> None:
        text = self.readme_prose
        for required_fact in ("62 matched kernels", "0.990x", "0.957x", "-O3 -mcpu=native"):
            self.assertIn(
                required_fact,
                text,
                f"Expected verified Dec 2026 silicon benchmark finding '{required_fact}' in README.md",
            )
        self.assertRegex(
            text,
            r"`0` clear wins surviving fair algorithmic C",
            "README.md must preserve the honest zero-clear-wins finding against fair C",
        )

    def test_public_profile_safety_allowlist(self) -> None:
        url_slugs = set(
            re.findall(r"https://github\.com/deluair/([A-Za-z0-9_.-]+)", self.readme_text)
        )
        prose_slugs = set(
            re.findall(r"(?<![A-Za-z0-9_.-])deluair/([A-Za-z0-9_.-]+)", self.readme_text)
        )
        referenced = url_slugs | prose_slugs
        self.assertTrue(referenced, "Expected public deluair/* repository references in README.md")

        unexpected = sorted(referenced - VERIFIED_PUBLIC_REPOS)
        self.assertFalse(
            unexpected,
            f"Unverified or non-allowlisted deluair/* repo(s) referenced in README.md: {unexpected}",
        )

        self.assertNotRegex(
            self.readme_text,
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            "Public README.md must not expose email addresses",
        )
        self.assertNotRegex(
            self.readme_text,
            r"(?<![A-Za-z0-9_])~/",
            "Public README.md must not contain local home-directory paths",
        )
        self.assertNotRegex(
            self.readme_text,
            r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
            "Public README.md must not contain IPv4 address literals",
        )

        disallowed_internal_terms = (
            "private monorepo",
            "private repo",
            "tail" + "scale",
            "ovh" + ".us",
            "systemd",
            "worktree",
        )
        for term in disallowed_internal_terms:
            self.assertNotRegex(
                self.readme_text,
                rf"(?i)\b{re.escape(term)}\b",
                f"Internal or private-infrastructure term '{term}' found in public README.md",
            )

    def test_mermaid_blocks_syntax(self) -> None:
        blocks = extract_fenced_blocks(self.readme_text, "mermaid")
        self.assertGreaterEqual(len(blocks), 1, "README.md must include a Mermaid diagram")

        node_def_re = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\[([^\]]+)\]")
        html_tag_re = re.compile(r"<\s*/?\s*(?:br|b|i|span|div|p|strong|em)\b", re.IGNORECASE)

        for idx, block in enumerate(blocks, start=1):
            non_empty = [ln.strip() for ln in block.splitlines() if ln.strip()]
            self.assertTrue(non_empty, f"Mermaid block #{idx} is empty")
            header = non_empty[0]
            self.assertTrue(
                any(header.startswith(prefix) for prefix in SUPPORTED_MERMAID_TYPES),
                f"Unsupported Mermaid diagram header '{header}' in block #{idx}",
            )
            self.assertIsNone(
                html_tag_re.search(block),
                f"HTML tag found in Mermaid block #{idx}",
            )
            for line in non_empty[1:]:
                self.assertEqual(
                    line.count('"') % 2,
                    0,
                    f"Unbalanced double quotes in Mermaid line: {line}",
                )
                for match in node_def_re.finditer(line):
                    inner = match.group(1)
                    if any(ch in inner for ch in "()/"):
                        self.assertTrue(
                            inner.startswith('"') and inner.endswith('"'),
                            f"Mermaid label with special characters must be quoted: {line}",
                        )

    def test_canonical_links_and_targets(self) -> None:
        links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", self.readme_prose)
        self.assertTrue(links, "README.md must contain Markdown links")

        targets = {target for _, target in links}
        for required_url in CANONICAL_URLS:
            self.assertIn(
                required_url,
                targets,
                f"Required canonical URL missing from README.md: {required_url}",
            )

        heading_slugs = {
            github_heading_slug(m.group(1))
            for m in re.finditer(r"^#{1,6}\s+(.+?)\s*$", self.readme_prose, re.MULTILINE)
        }

        current_section = "ROOT"
        seen_per_section: dict[str, set[tuple[str, str]]] = {}
        for line in self.readme_prose.splitlines():
            h2_match = re.match(r"^##\s+(.+?)\s*$", line)
            if h2_match:
                current_section = h2_match.group(1)
                continue
            for label, target in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", line):
                self.assertTrue(label.strip(), f"Empty link label for target {target}")
                self.assertFalse(
                    any(ch.isspace() for ch in target),
                    f"Whitespace in link target: {target!r}",
                )
                pair = (label.strip(), target)
                bucket = seen_per_section.setdefault(current_section, set())
                self.assertNotIn(
                    pair,
                    bucket,
                    f"Duplicate identical link entry in section '{current_section}': {pair}",
                )
                bucket.add(pair)

                if target.startswith("#"):
                    anchor = target[1:]
                    self.assertIn(
                        anchor,
                        heading_slugs,
                        f"Broken local heading anchor '{target}' in README.md",
                    )
                elif "://" in target:
                    parsed = urlparse(target)
                    self.assertEqual(
                        parsed.scheme,
                        "https",
                        f"External link must use HTTPS: {target}",
                    )
                    self.assertIn(".", parsed.netloc, f"Invalid host in URL: {target}")
                else:
                    rel_path = (REPO_ROOT / target.split("#", 1)[0]).resolve()
                    self.assertTrue(
                        rel_path.is_relative_to(REPO_ROOT),
                        f"Relative link escapes repository root: {target}",
                    )
                    self.assertTrue(
                        rel_path.exists(),
                        f"Broken relative link in README.md: {target}",
                    )

    def test_markdown_tables_well_formed(self) -> None:
        lines = self.readme_prose.splitlines()
        table_count = 0
        i = 0
        while i < len(lines):
            if lines[i].startswith("|") and lines[i].endswith("|"):
                table_lines: list[str] = []
                while i < len(lines) and lines[i].startswith("|") and lines[i].endswith("|"):
                    table_lines.append(lines[i])
                    i += 1
                table_count += 1
                self.assertGreaterEqual(
                    len(table_lines),
                    3,
                    f"Markdown table #{table_count} must have header, divider, and data rows",
                )
                self.assertRegex(
                    table_lines[1],
                    r"^\|(?:\s*:?-{3,}:?\s*\|)+$",
                    f"Malformed Markdown divider row in table #{table_count}: {table_lines[1]}",
                )
                col_counts = [len([c for c in row.strip("|").split("|")]) for row in table_lines]
                self.assertEqual(
                    len(set(col_counts)),
                    1,
                    f"Inconsistent column counts in table #{table_count}: {col_counts}",
                )
            else:
                i += 1
        self.assertGreaterEqual(table_count, 1, "README.md must include the Flagship Platforms table")

    def test_privacy_path_and_secret_hygiene(self) -> None:
        # Build regex patterns programmatically so this test file never embeds literal matches.
        patterns = {
            "personal gmail leak": re.compile(
                r"[A-Za-z0-9._%+-]+@" + "gmail" + r"\." + "com", re.IGNORECASE
            ),
            "macOS user path leak": re.compile(r"(?<![A-Za-z0-9_])/" + "Users" + r"/"),
            "Linux home path leak": re.compile(r"(?<![A-Za-z0-9_])/" + "home" + r"/"),
            "external volume path leak": re.compile(r"(?<![A-Za-z0-9_])/" + "Volumes" + r"/"),
            "Windows user path leak": re.compile(r"[A-Za-z]:\\" + "Users" + r"\\"),
            "mesh VPN keyword leak": re.compile(r"\b" + "tail" + r"scale\b", re.IGNORECASE),
            "VPS provider host leak": re.compile(r"\b" + "ovh" + r"\.us\b", re.IGNORECASE),
            "IPv4 address literal": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
            "GitHub classic token": re.compile("ghp" + r"_[A-Za-z0-9]{20,}"),
            "GitHub fine-grained token": re.compile("github_pat" + r"_[A-Za-z0-9_]{20,}"),
            "Google API key": re.compile("AI" + "za" + r"[0-9A-Za-z_-]{16,}"),
            "AWS access key": re.compile("AK" + "IA" + r"[0-9A-Z]{16}"),
            "API secret key": re.compile(r"\bsk" + r"-[A-Za-z0-9]{20,}"),
            "PEM key block": re.compile(
                "BEGIN " + r"(?:RSA |EC |OPENSSH )?PRIVATE " + "KEY"
            ),
        }

        for path in iter_repo_text_files():
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(REPO_ROOT)
            for label, regex in patterns.items():
                match = regex.search(text)
                self.assertIsNone(
                    match,
                    f"Detected {label} in {rel}: {match.group(0) if match else ''}",
                )

    def test_zero_billable_hosted_github_workflows(self) -> None:
        workflows_dir = REPO_ROOT / ".github" / "workflows"
        if not workflows_dir.exists():
            return

        hosted_runner_re = re.compile(
            r"runs-on\s*:\s*.*(?:ubuntu|macos|windows)-", re.IGNORECASE
        )
        auto_trigger_re = re.compile(
            r"^\s*(?:push|pull_request|schedule|merge_group)\s*:", re.MULTILINE
        )

        for wf in sorted(workflows_dir.glob("*.y*ml")):
            content = wf.read_text(encoding="utf-8")
            if hosted_runner_re.search(content):
                self.assertIsNone(
                    auto_trigger_re.search(content),
                    f"Workflow {wf.name} uses a billable hosted runner on an automatic trigger",
                )

    def test_verify_script_contract(self) -> None:
        self.assertTrue(VERIFY_SCRIPT_PATH.is_file(), "scripts/verify.sh must exist")
        self.assertTrue(
            os.access(VERIFY_SCRIPT_PATH, os.X_OK),
            "scripts/verify.sh must be executable",
        )
        content = VERIFY_SCRIPT_PATH.read_text(encoding="utf-8")
        self.assertTrue(
            content.startswith("#!/usr/bin/env bash\n"),
            "scripts/verify.sh must use '#!/usr/bin/env bash'",
        )
        self.assertIn("set -euo pipefail", content)
        allowlist_match = re.search(r"allowed\s*=\s*\{([^}]+)\}", content, re.DOTALL)
        self.assertIsNotNone(allowlist_match, "scripts/verify.sh must define the allowed repo set")
        assert allowlist_match is not None
        script_allowed = set(re.findall(r'"([A-Za-z0-9_.-]+)"', allowlist_match.group(1)))
        self.assertEqual(
            script_allowed,
            set(VERIFIED_PUBLIC_REPOS),
            "scripts/verify.sh allowlist must stay identical to VERIFIED_PUBLIC_REPOS",
        )
        proc = subprocess.run(
            ["bash", "-n", str(VERIFY_SCRIPT_PATH)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"bash -n failed: {proc.stderr}")

    def test_python_files_syntax_and_cleanliness(self) -> None:
        py_files = [p for p in iter_repo_text_files() if p.suffix == ".py"]
        self.assertTrue(py_files, "Expected at least one Python test file")
        for path in py_files:
            raw = path.read_bytes()
            text = raw.decode("utf-8")
            rel = path.relative_to(REPO_ROOT)
            self.assertNotIn(b"\r\n", raw, f"{rel} must use LF line endings")
            self.assertTrue(
                text.endswith("\n") and not text.endswith("\n\n"),
                f"{rel} must end with a single newline",
            )
            for lineno, line in enumerate(text.splitlines(), start=1):
                self.assertEqual(
                    line,
                    line.rstrip(" \t"),
                    f"Trailing whitespace in {rel}:{lineno}",
                )
            ast.parse(text, filename=str(rel))


if __name__ == "__main__":
    unittest.main()
