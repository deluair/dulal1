"""Automated integrity, formatting, link, Mermaid, benchmark, and hygiene tests for deluair/dulal1."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from profile_audit import (
    VERIFIED_PUBLIC_REPOS,
    extract_deluair_slugs,
    extract_external_urls,
    extract_fenced_blocks,
    extract_markdown_links,
    find_unallowlisted_slugs,
    github_heading_slug,
    has_balanced_fences,
    has_billable_hosted_workflow,
    iter_repo_text_files,
    scan_hygiene_violations,
    strip_fenced_code_blocks,
    validate_markdown_target,
)

README_PATH = REPO_ROOT / "README.md"
VERIFY_SCRIPT_PATH = SCRIPTS_DIR / "verify.sh"
AUDIT_SCRIPT_PATH = SCRIPTS_DIR / "profile_audit.py"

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
    "https://github.com/deluair/bd-gis-silicon",
    "https://github.com/deluair/bangladesh-1971-names",
    "https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm",
    "https://linkedin.com/in/mddeluairhossen",
    "https://x.com/DeluairHossen",
    "https://scholar.google.com/citations?user=D2tL-aUAAAAJ",
)


class TestProfileRepo(unittest.TestCase):
    """End-to-end checks for README quality, links, benchmarks, public safety, and local CI."""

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

        self.assertTrue(
            has_balanced_fences(self.readme_text),
            "Unbalanced fenced code blocks in README.md",
        )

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
        required_facts = (
            "66/66",
            "70/70",
            "0.999x",
            "0.9926x",
            "0.9935x",
            "[0.976x, 1.026x]",
            "[0.979x, 1.026x]",
            "579",
            "eor.16b -> movi.2d #0",
            "0/70` `-ffast-math",
            "-O3 -mcpu=native",
            "0.986x",
            "1.19x–3.97x",
        )
        for required_fact in required_facts:
            self.assertIn(
                required_fact,
                text,
                f"Expected verified Dec 25, 2026 Apple M5 Max census fact '{required_fact}' in README.md",
            )
        self.assertIn(
            "0/66` clear wins",
            text,
            "README.md must preserve the honest 0/66 clear-wins finding on the primary suite",
        )
        self.assertIn(
            "0/70` clear wins",
            text,
            "README.md must preserve the honest 0/70 clear-wins finding across the full fleet",
        )
        for stale_wave1 in ("62 matched kernels", "0.990x", "0.957x"):
            self.assertNotIn(
                stale_wave1,
                text,
                f"Superseded Wave-1 silicon benchmark figure '{stale_wave1}' must not remain in README.md",
            )

    def test_silicon_census_arithmetic_invariants(self) -> None:
        text = self.readme_prose

        pub_match = re.search(
            r"`(\d+)` public `\*-silicon` repositories \([^\n]*`(\d+)` primary domain repositories "
            r"plus `(\d+)` public founding precursors[^\n]*`(\d+)` core kernels[^\n]*`(\d+)` kernels",
            text,
        )
        self.assertIsNotNone(pub_match, "Expected explicit public *-silicon repository breakdown")
        assert pub_match is not None
        pub_total, primary_n, pub_pre, core_k, total_k = (int(g) for g in pub_match.groups())
        self.assertEqual(primary_n + pub_pre, pub_total)
        self.assertEqual(core_k + (pub_total - 1), total_k)

        suite_match = re.search(
            r"66/66` primary public suite\*\*, median \*\*`([0-9.]+)x`\*\*, geometric mean "
            r"\*\*`([0-9.]+)x`\*\*[^[]*\[([0-9.]+)x,\s*([0-9.]+)x\]`\*\* "
            r"\(`(\d+)` ties, `(\d+)` modest, `(\d+)` LLVM, and \*\*`(\d+)/(\d+)` clear wins",
            text,
        )
        self.assertIsNotNone(suite_match, "Expected N=66 suite statistics block in README.md")
        assert suite_match is not None
        med66, geo66, q1_66, q3_66 = (float(suite_match.group(i)) for i in range(1, 5))
        ties66, mod66, llvm66, clr66, denom66 = (int(suite_match.group(i)) for i in range(5, 10))
        self.assertEqual(denom66, primary_n)
        self.assertEqual(ties66 + mod66 + llvm66 + clr66, denom66)
        self.assertLessEqual(q1_66, med66)
        self.assertLessEqual(med66, q3_66)
        self.assertLessEqual(q1_66, geo66)
        self.assertLessEqual(geo66, q3_66)

        fleet_match = re.search(
            r"70/70` All-Silicon Fleet\*\* \(`(\d+)` primary plus `(\d+)` founding precursors[^)]*\), "
            r"median \*\*`([0-9.]+)x`\*\*, geometric mean \*\*`([0-9.]+)x`\*\*, "
            r"IQR \*\*`\[([0-9.]+)x,\s*([0-9.]+)x\]`\*\*",
            text,
        )
        self.assertIsNotNone(fleet_match, "Expected N=70 complete fleet statistics block in README.md")
        assert fleet_match is not None
        f_primary, f_pre = int(fleet_match.group(1)), int(fleet_match.group(2))
        med70, geo70, q1_70, q3_70 = (float(fleet_match.group(i)) for i in range(3, 7))
        self.assertEqual(f_primary + f_pre, 70)
        self.assertEqual(f_primary, primary_n)
        self.assertLessEqual(q1_70, med70)
        self.assertLessEqual(med70, q3_70)
        self.assertLessEqual(q1_70, geo70)
        self.assertLessEqual(geo70, q3_70)
        self.assertLess(q3_70 - q1_70, q3_66 - q1_66)

    def test_primary_source_vintages_and_regulatory_currency(self) -> None:
        text = self.readme_prose

        self.assertIn("2026-12-25", text)

        tw_span = re.search(r"`(\d{4})–(\d{4})`, (\d+)-year HS96 core", text)
        self.assertIsNotNone(tw_span, "Expected TradeWeave BACI HS96 year span")
        assert tw_span is not None
        start_yr, end_yr, years = (int(g) for g in tw_span.groups())
        self.assertEqual(end_yr - start_yr + 1, years)
        tw_codes = re.search(
            r"([\d,]+) HS96 codes and ([\d,]+) HS96–HS22 catalogue codes", text
        )
        self.assertIsNotNone(tw_codes, "Expected TradeWeave product catalogue counts")
        assert tw_codes is not None
        hs96_n = int(tw_codes.group(1).replace(",", ""))
        ext_n = int(tw_codes.group(2).replace(",", ""))
        self.assertLess(hs96_n, ext_n)

        for snippet in (
            "4,891 historical crisis events",
            "4,199 scored insured US banks (`2026Q3`)",
            "242 country profiles",
            "90 structured analyst tools",
        ):
            self.assertIn(snippet, text)

        rice_match = re.search(r"`([0-9.]+) MMT` total, `([0-9.]+) MMT` Boro", text)
        self.assertIsNotNone(rice_match, "Expected BBS FY 2025-26 rice benchmark in README.md")
        assert rice_match is not None
        total_mmt, boro_mmt = float(rice_match.group(1)), float(rice_match.group(2))
        self.assertGreater(total_mmt, boro_mmt)
        self.assertGreater(boro_mmt / total_mmt, 0.50)

        # Regulatory currency: Federal Reserve SR 26-2 (eff. 2026-04-17) superseded SR 11-7 & SR 21-8.
        self.assertIn("[SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm)", text)
        self.assertIn("2026-04-17", text)
        for superseded in ("SR 11-7", "SR 21-8"):
            self.assertNotIn(
                superseded,
                text,
                f"Superseded Federal Reserve guidance '{superseded}' must not appear in README.md",
            )

    def test_public_profile_safety_allowlist(self) -> None:
        referenced = extract_deluair_slugs(self.readme_text)
        self.assertTrue(referenced, "Expected public deluair/* repository references in README.md")

        unexpected = find_unallowlisted_slugs(self.readme_text)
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

    def test_repository_count_and_allowlist_invariants(self) -> None:
        referenced = extract_deluair_slugs(self.readme_text)
        unused_allowlist = sorted(VERIFIED_PUBLIC_REPOS - referenced)
        self.assertFalse(
            unused_allowlist,
            f"Unused entries in VERIFIED_PUBLIC_REPOS should be pruned or linked: {unused_allowlist}",
        )

        total_match = re.search(r"`(\d+)` non-fork public repositories", self.readme_prose)
        self.assertIsNotNone(total_match, "Expected verified non-fork public repository count")
        assert total_match is not None
        public_total = int(total_match.group(1))
        silicon_public = 69
        non_silicon_referenced = [r for r in referenced if not r.endswith("-silicon")]
        self.assertGreaterEqual(
            public_total,
            silicon_public + len(non_silicon_referenced),
            "Declared total public repos must be >= public silicon repos + referenced non-silicon repos",
        )

    def test_allowlist_extractor_edge_cases(self) -> None:
        sample = (
            "See https://github.com/deluair/hidalgo.git, "
            "https://github.com/deluair/opensam/blob/main/README.md#top, "
            "http://github.com/deluair/bd_gis?tab=readme, "
            "https://deluair.github.io/arec530-trade-policy-lab/, "
            "and shorthand deluair/dulal1. Ignore notdeluair/secret-repo."
        )
        extracted = extract_deluair_slugs(sample)
        self.assertEqual(
            extracted,
            {"hidalgo", "opensam", "bd_gis", "arec530-trade-policy-lab", "dulal1"},
        )
        self.assertEqual(extract_deluair_slugs(""), set())

    def test_allowlist_extractor_case_and_host_edge_cases(self) -> None:
        sample = (
            "Mixed-case Deluair/Hidden-Repo, "
            "https://www.github.com/deluair/Hidalgo.GIT, "
            "https://raw.githubusercontent.com/Deluair/Private-Data/main/README.md"
        )
        extracted = extract_deluair_slugs(sample)
        self.assertIn("Hidden-Repo", extracted)
        self.assertIn("Hidalgo", extracted)
        self.assertIn("Private-Data", extracted)
        self.assertEqual(
            find_unallowlisted_slugs(sample),
            ["Hidden-Repo", "Private-Data"],
        )

    def test_commonmark_fence_parser_edge_cases(self) -> None:
        nested = "Intro\n````markdown\n```python\nx = 1\n```\n````\nOutro"
        self.assertTrue(has_balanced_fences(nested))
        self.assertEqual(strip_fenced_code_blocks(nested), "Intro\nOutro")

        tilde_mermaid = "~~~mermaid\nflowchart LR\n  A --> B\n~~~"
        self.assertTrue(has_balanced_fences(tilde_mermaid))
        self.assertEqual(
            extract_fenced_blocks(tilde_mermaid, "mermaid"),
            ["flowchart LR\n  A --> B"],
        )

        # A closing fence with an info string does not close the block in CommonMark.
        unclosed_info = "```python\nx = 1\n```python\n"
        self.assertFalse(has_balanced_fences(unclosed_info))
        self.assertFalse(has_balanced_fences("~~~bash\necho hi\n"))

        # External URLs inside fenced code blocks must be ignored by extract_external_urls.
        md_with_code = (
            "Live [site](https://deluair.com)\n"
            "```bash\ncurl http://example.invalid/ignored\n```\n"
            "[ref]: https://tradeweave.org\n"
        )
        self.assertEqual(
            extract_external_urls(md_with_code),
            ["https://deluair.com", "https://tradeweave.org"],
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

    def test_mermaid_graph_connectivity_and_parser_edge_cases(self) -> None:
        blocks = extract_fenced_blocks(self.readme_text, "mermaid")
        self.assertEqual(len(blocks), 1)
        block = blocks[0]

        declared = set(re.findall(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\[", block, re.MULTILINE))
        edges = re.findall(
            r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:-->|---|-\.->|==>)\s*([A-Za-z_][A-Za-z0-9_]*)",
            block,
            re.MULTILINE,
        )
        self.assertTrue(declared, "Mermaid flowchart must declare nodes")
        self.assertTrue(edges, "Mermaid flowchart must declare edges")

        edge_nodes = {node for pair in edges for node in pair}
        self.assertEqual(
            edge_nodes,
            declared,
            f"Orphan or undeclared Mermaid nodes: declared={sorted(declared)}, edges={sorted(edge_nodes)}",
        )

        self.assertEqual(github_heading_slug("  Scope & Limitations (2026)! "), "scope-limitations-2026")
        self.assertEqual(github_heading_slug("`verify.sh` & [Docs](README.md)"), "verifysh-docs")
        self.assertEqual(strip_fenced_code_blocks("a\n```py\nx = 1\n```\nb"), "a\nb")
        self.assertEqual(extract_fenced_blocks("```MERMAID\nflowchart LR\n```", "mermaid"), ["flowchart LR"])
        self.assertEqual(extract_fenced_blocks("plain text only", "mermaid"), [])

    def test_canonical_links_and_targets(self) -> None:
        links = extract_markdown_links(self.readme_prose)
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
            for label, target in extract_markdown_links(line):
                self.assertTrue(label.strip(), f"Empty link label for target {target!r}")
                pair = (label.strip(), target)
                bucket = seen_per_section.setdefault(current_section, set())
                self.assertNotIn(
                    pair,
                    bucket,
                    f"Duplicate identical link entry in section '{current_section}': {pair}",
                )
                bucket.add(pair)

                error = validate_markdown_target(target, REPO_ROOT, heading_slugs)
                self.assertIsNone(error, f"Invalid link [{label}]({target}): {error}")

    def test_link_validator_rejects_empty_directory_scheme_and_bad_fragment(self) -> None:
        slugs = {"verification", "profiles"}
        invalid_targets = (
            "",
            ".",
            "./",
            "scripts/",
            "../outside.md",
            "http://deluair.com",
            "mailto:person@example.com",
            "javascript:void(0)",
            "#nonexistent",
            "README.md#nonexistent",
            "https://deluair.com with space",
        )
        for bad_target in invalid_targets:
            self.assertIsNotNone(
                validate_markdown_target(bad_target, REPO_ROOT, slugs),
                f"Expected link validator to reject {bad_target!r}",
            )

        valid_targets = (
            "README.md",
            "README.md#verification",
            "#profiles",
            "scripts/verify.sh",
            "scripts/profile_audit.py",
            "https://deluair.com",
        )
        for good_target in valid_targets:
            self.assertIsNone(
                validate_markdown_target(good_target, REPO_ROOT, slugs),
                f"Expected link validator to accept {good_target!r}",
            )

    def test_markdown_tables_well_formed(self) -> None:
        lines = self.readme_prose.splitlines()
        table_count = 0
        i = 0
        while i < len(lines):
            if len(lines[i]) >= 2 and lines[i].startswith("|") and lines[i].endswith("|"):
                table_lines: list[str] = []
                while i < len(lines) and len(lines[i]) >= 2 and lines[i].startswith("|") and lines[i].endswith("|"):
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
                col_counts = [
                    len(re.split(r"(?<!\\)\|", row[1:-1])) for row in table_lines
                ]
                self.assertEqual(
                    len(set(col_counts)),
                    1,
                    f"Inconsistent column counts in table #{table_count}: {col_counts}",
                )
            else:
                i += 1
        self.assertGreaterEqual(table_count, 1, "README.md must include the Flagship Platforms table")

    def test_privacy_path_and_secret_hygiene(self) -> None:
        for path in iter_repo_text_files(REPO_ROOT):
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(REPO_ROOT)
            violations = scan_hygiene_violations(text)
            self.assertFalse(
                violations,
                f"Detected hygiene violation(s) in {rel}: {violations}",
            )

    def test_secret_and_leak_scanner_edge_cases(self) -> None:
        synthetic_cases = {
            "personal gmail leak": "contact: alice@" + "gmail" + ".com",
            "macOS user path leak": "path=/" + "Users" + "/alice/project",
            "Linux home path leak": "path=/" + "home" + "/alice/project",
            "Windows user path leak": "C:\\" + "Users" + "\\alice\\repo",
            "local file URI leak": "link=" + "file" + ":///tmp/test.md",
            "IPv4 address literal": "host=10.20." + "30.40",
            "GitHub token": "gh" + "o_" + "A" * 24,
            "API secret key": "sk" + "-ant-" + "api03_" + "B" * 20,
            "Slack token": "xox" + "b-" + "1234567890-abcdef",
        }
        for expected_label, payload in synthetic_cases.items():
            labels = {label for label, _ in scan_hygiene_violations(payload)}
            self.assertIn(
                expected_label,
                labels,
                f"Scanner failed to catch synthetic '{expected_label}' payload",
            )
        self.assertEqual(
            scan_hygiene_violations("Clean public README with https://deluair.com and SR 26-2."),
            [],
        )

    def test_zero_billable_hosted_github_workflows(self) -> None:
        workflows_dir = REPO_ROOT / ".github" / "workflows"
        if not workflows_dir.exists():
            return

        for wf in sorted(workflows_dir.iterdir()):
            if wf.is_file() and wf.suffix.lower() in {".yml", ".yaml"}:
                content = wf.read_text(encoding="utf-8")
                self.assertFalse(
                    has_billable_hosted_workflow(content),
                    f"Workflow {wf.name} uses a billable hosted runner on an automatic trigger",
                )

    def test_hosted_ci_detector_edge_cases(self) -> None:
        billable_samples = [
            "on: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n",
            "on: [push, pull_request]\njobs:\n  test:\n    runs-on: macos-15\n",
            "on:\n  pull_request_target:\njobs:\n  test:\n    runs-on:\n      - windows-latest\n",
            "on:\n  schedule:\n    - cron: '0 0 * * *'\njobs:\n  test:\n    runs-on: ubuntu-24.04\n",
        ]
        for idx, sample in enumerate(billable_samples, start=1):
            self.assertTrue(
                has_billable_hosted_workflow(sample),
                f"Failed to detect billable hosted workflow sample #{idx}",
            )

        safe_samples = [
            "on: workflow_dispatch\njobs:\n  test:\n    runs-on: ubuntu-latest\n",
            "on: push\njobs:\n  test:\n    runs-on: [self-hosted, macOS]\n",
            "on: push\njobs:\n  test:\n    # runs-on: ubuntu-latest\n    runs-on: self-hosted\n",
        ]
        for idx, sample in enumerate(safe_samples, start=1):
            self.assertFalse(
                has_billable_hosted_workflow(sample),
                f"False positive on safe workflow sample #{idx}",
            )

    def test_hosted_ci_detector_sequence_and_matrix_edge_cases(self) -> None:
        # Block-sequence `on:` list (even without trailing newline) and matrix hosted runners.
        billable_edge_cases = [
            "on:\n  - push\n  - pull_request\njobs:\n  test:\n    runs-on: ubuntu-latest",
            "'on':\n  - push\njobs:\n  test:\n    runs-on: macos-15",
            (
                "on: push\njobs:\n  local:\n    runs-on: [self-hosted, linux]\n"
                "  matrix_job:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, macos-15]\n"
                "    runs-on: ${{ matrix.os }}\n"
            ),
        ]
        for idx, sample in enumerate(billable_edge_cases, start=1):
            self.assertTrue(
                has_billable_hosted_workflow(sample),
                f"Failed to detect billable sequence/matrix workflow edge case #{idx}",
            )

        # Self-hosted runner carrying an OS label (inline or list) must NOT false-positive.
        safe_edge_cases = [
            "on:\n  - push\njobs:\n  test:\n    runs-on: [self-hosted, linux, ubuntu-24.04]\n",
            "on:\n  - push\njobs:\n  test:\n    runs-on:\n      - self-hosted\n      - ubuntu-24.04",
        ]
        for idx, sample in enumerate(safe_edge_cases, start=1):
            self.assertFalse(
                has_billable_hosted_workflow(sample),
                f"False positive on self-hosted workflow edge case #{idx}",
            )

    def test_cli_profile_audit_subcommands_and_file_walker(self) -> None:
        self.assertTrue(AUDIT_SCRIPT_PATH.is_file(), "scripts/profile_audit.py must exist")
        self.assertTrue(
            os.access(AUDIT_SCRIPT_PATH, os.X_OK),
            "scripts/profile_audit.py must be executable",
        )
        for subcommand in ("syntax", "hygiene", "allowlist"):
            proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT_PATH), subcommand, "--root", str(REPO_ROOT)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"profile_audit.py {subcommand} failed: {proc.stdout}\n{proc.stderr}",
            )

        # Confirm iter_repo_text_files scans arbitrary UTF-8 extensions (e.g. .csv) and skips binary.
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            csv_file = tmp_root / "notes.csv"
            bin_file = tmp_root / "blob.bin"
            csv_file.write_text("col1,col2\n1,2\n", encoding="utf-8")
            bin_file.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00IHDR")
            discovered = {p.name for p in iter_repo_text_files(tmp_root)}
            self.assertEqual(discovered, {"notes.csv"})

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
        for subcommand in ("syntax", "hygiene", "allowlist", "live-urls"):
            self.assertIn(
                f"scripts/profile_audit.py {subcommand}",
                content,
                f"scripts/verify.sh must delegate '{subcommand}' to scripts/profile_audit.py",
            )
        proc = subprocess.run(
            ["bash", "-n", str(VERIFY_SCRIPT_PATH)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"bash -n failed: {proc.stderr}")

    def test_python_files_syntax_and_cleanliness(self) -> None:
        py_files = [p for p in iter_repo_text_files(REPO_ROOT) if p.suffix == ".py"]
        self.assertGreaterEqual(len(py_files), 2, "Expected scripts/profile_audit.py and tests")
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
