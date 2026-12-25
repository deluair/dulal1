# Md Deluair Hossen, Ph.D.

International trade economist, former central-bank regulator, strategist, and engineer. Post-doctoral research associate at the University of Tennessee, Knoxville; previously Deputy Director and Assistant Director (Financial Intelligence Unit) at Bangladesh Bank.

My work sits at the intersection of international trade, macro-financial risk, public policy, applied econometrics, and open-source software engineering. I build and operate primary-source analytical platforms and zero-dependency econometric engines.

## Flagship Platforms

All platform descriptions and coverage figures below were verified against their primary repositories and live endpoints on `2026-12-24`.

| Platform | Domain | Scope |
| --- | --- | --- |
| [BDPolicyLab](https://bdpolicylab.com) | Bangladesh policy | Independent AI-augmented policy think tank featuring a sourced Bangladesh national government digital twin (`/twin`), policy advisor, fiscal/budget diagnostics, and sector analyses (banking, energy, health, labor, climate). |
| [TradeWeave](https://tradeweave.org) | International trade | Bilateral trade analytics on CEPII BACI (`1996-2024`, 29-year HS96 core; 5,115 HS96 codes and 6,636 HS96-HS22 catalogue codes; 226 ECI reporters in 2024) with economic complexity (ECI/PCI), tariffs, commodities, maritime chokepoints, and a public SQL console and API. |
| [FinObservatory](https://finobservatory.org) | Financial economics | Open financial-risk observatory covering banking crises, sovereign debt and spreads, central banks, credit cycles, bank stress analytics, and Bangladesh banking supervision. |
| [Medicare for All Evidence](https://deluair.com/m4a/) | US health economics | Independent evidence base on US universal coverage and single payer: reconciled cost estimates, provider payment, private insurance, financing, and law grounded in primary sources. |
| [BDFacts](https://bdfacts.org) | Bangladesh open data | Free, Bangla, place-first public-good platform for Bangladesh's 64 districts and 8 divisions (no ads, no login, no paywall). |
| [deluair.com](https://deluair.com) | Personal hub | Portfolio hub, [résumé](https://deluair.com/resume), [blog](https://deluair.com/blog/), [Python coding practice](https://deluair.com/coding/), [Global Atlas](https://deluair.com/atlas), [Country Dossier](https://deluair.com/dossier), and [live service status](https://deluair.com/status). |

## Selected Open-Source Repositories

Non-fork public repositories authored under [github.com/deluair](https://github.com/deluair) (verified `2026-12-24`):

### Econometrics, Trade, and Systems Software

- [hidalgo](https://github.com/deluair/hidalgo) — Rust economic-complexity kernels (ECI, PCI, proximity, density) with PyO3 Python bindings, verified against TradeWeave rankings.
- [opensam](https://github.com/deluair/opensam) — Clean-room MIT-licensed US regional Input-Output and Social Accounting Matrix (SAM) engine on public federal accounts (BEA, BLS, Census, EPA) with gravity RPCs, multi-county MRIO, 90% uncertainty quantification, Web Studio, and MCP server.
- [command-to-silicon](https://github.com/deluair/command-to-silicon) — Entry point to 69 public `*-silicon` repositories (verified `2026-12-24`) implementing raw Apple Silicon ARM64+NEON machine-code econometric, trade, finance, health, and energy kernels with zero libc/libm imports, including [ppmlhdfe-silicon](https://github.com/deluair/ppmlhdfe-silicon) (structural gravity PPML-HDFE) and [reghdfe-silicon](https://github.com/deluair/reghdfe-silicon) (high-dimensional fixed effects).
- [supply-chain-atlas](https://github.com/deluair/supply-chain-atlas) — Product bill-of-materials value-chain tracing pairing measured UN Comtrade flows with evidence-graded component recipes.

### Benchmarks, Geospatial, and Teaching

- [bangla-llm-bench](https://github.com/deluair/bangla-llm-bench) — Paired English and Bengali LLM accuracy benchmark and per-token cost measurement.
- [econ-eval](https://github.com/deluair/econ-eval) — CI-backed, neutral-judge benchmark evaluating LLMs on economics, trade, and policy tasks.
- [bd_gis](https://github.com/deluair/bd_gis) — 40-year Google Earth Engine geospatial analysis of Sylhet haor wetlands (water classification, flood mapping, river erosion, and change detection).
- [bangladesh-rice-seasons](https://github.com/deluair/bangladesh-rice-seasons) — 20 m Sentinel-1 mapping of Aus, Aman, and Boro rice across Bangladesh (2017, 2022, 2023), aggregated to districts and upazilas and checked against BBS.
- [arec530-trade-policy-lab](https://github.com/deluair/arec530-trade-policy-lab) — Interactive trade-policy lab covering tariffs, quotas, TRQs, export subsidies, and the 2018 soybean tariff case.

## Architecture

```mermaid
flowchart LR
    DATA["Primary Public Data (CEPII BACI, WB, IMF, BB, BBS, CMS, FRED)"]
    PLATFORMS["Flagship Platforms (BDPolicyLab, TradeWeave, FinObservatory, M4A, BDFacts)"]
    KERNELS["Open-Source Engines (hidalgo, opensam, ARM64 Silicon Kernels, GIS, Evals)"]
    HUB["Personal Hub (deluair.com)"]
    PROFILE["Public Profile Index (deluair/dulal1)"]

    DATA --> PLATFORMS
    DATA --> KERNELS
    PLATFORMS --> HUB
    KERNELS --> HUB
    HUB --> PROFILE
    PLATFORMS --> PROFILE
    KERNELS --> PROFILE
```

## Verification

This repository uses zero external dependencies (Python 3 standard library and Bash) and zero hosted GitHub Actions workflows. All verification runs locally via `scripts/verify.sh`:

```bash
# Fast deterministic offline audit (syntax, style, tests, links, Mermaid, privacy/CI checks)
bash scripts/verify.sh

# Optional live HTTP reachability audit for external URLs in README.md
CHECK_LIVE_URLS=1 bash scripts/verify.sh
```

Repository layout:

- [README.md](README.md) — Public profile and portfolio index.
- [scripts/verify.sh](scripts/verify.sh) — Executable local verification gate.
- [tests/test_profile_repo.py](tests/test_profile_repo.py) — Automated `unittest` suite checking Markdown structure, Mermaid syntax, canonical and relative links, identity guardrails, privacy/path/secret hygiene, and zero billable hosted CI workflows.

## Profiles

- Website: [deluair.com](https://deluair.com)
- GitHub: [github.com/deluair](https://github.com/deluair)
- Google Scholar: [Publications](https://scholar.google.com/citations?user=D2tL-aUAAAAJ)
- LinkedIn: [linkedin.com/in/mddeluairhossen](https://linkedin.com/in/mddeluairhossen)
- X: [@DeluairHossen](https://x.com/DeluairHossen)

## Scope and Limitations

- **GitHub profile auto-rendering:** GitHub displays a profile README automatically on a user overview page only from a public repository matching the active username (`deluair/deluair`). Because `deluair/deluair` is a private personal monorepo, `deluair/dulal1` (retaining the legacy username slug) serves as a standalone public portfolio index rather than an auto-rendered overview banner.
- **Upstream freshness:** Platform data vintages, route counts, and repository totals evolve independently on their live hosts and upstream repositories. Figures stated here carry their `2026-12-24` verification date and defer to each platform's own manifest or data ledger.
- **Offline vs. live link checks:** Default verification runs offline for speed and determinism; verifying live HTTP responses requires setting `CHECK_LIVE_URLS=1`.
