# Md Deluair Hossen, Ph.D.

International trade economist, former central-bank regulator, quantitative systems architect, and strategist. Post-doctoral research associate at the University of Tennessee, Knoxville; previously Deputy Director (banking regulation and macro-prudential surveillance) and Assistant Director (Financial Intelligence Unit) at Bangladesh Bank (2013–2021).

My work sits at the intersection of international trade, macro-financial risk, public policy, applied econometrics, and open-source quantitative systems. I build and operate primary-source analytical platforms and zero-dependency econometric engines where every published figure traces back to official agency releases or reproducible open code.

## Flagship Platforms

All platform coverage figures and endpoints below were verified live against their primary sites on `2026-12-25`.

| Platform | Domain | Scope |
| --- | --- | --- |
| [BDPolicyLab](https://bdpolicylab.com) | Bangladesh policy | Independent policy research lab and national government digital twin (GovTwin, [`/twin`](https://bdpolicylab.com/twin)), fiscal and budget diagnostics, policy models, and sector analyses (banking, energy, health, labor, climate) traced to Bangladesh Bank, BBS, Ministry of Finance, NBR, EPB, and international primary releases. |
| [TradeWeave](https://tradeweave.org) | International trade | Global bilateral trade and complexity analytics on CEPII BACI (`1996–2024`, 29-year HS96 core; 5,115 HS96 codes and 6,636 HS96–HS22 catalogue codes; 226 ECI reporters in 2024), covering ECI/PCI, US effective tariffs, EU CBAM, maritime chokepoints, and gravity replication workbenches. |
| [FinObservatory](https://finobservatory.org) | Financial economics | Open banking, systemic-risk, and macro-financial observatory covering 4,891 historical crisis events (`1800–2025`), 4,199 scored insured US banks (`2026Q3`), 242 country profiles, 90 structured analyst tools, sovereign debt, credit cycles, cross-border banking, and Bangladesh banking supervision. |
| [BDFacts](https://bdfacts.org) | Bangladesh open data | Free, Bangla, place-first civic open-data portal covering all 64 districts and 8 divisions of Bangladesh—prices, public services, geography, and livelihoods with source and date attribution (no ads, login, or paywall). |
| [deluair.com](https://deluair.com) & [One-Man Consultancy](https://deluair.com/consultancy/) | Personal site & advisory | Independent quantitative advisory across trade, macro-financial risk, policy modeling, AI compute, energy, and health, alongside [résumé](https://deluair.com/resume), [blog](https://deluair.com/blog/), [Medicare for All Evidence](https://deluair.com/m4a/), [Global Atlas](https://deluair.com/atlas), [Country Dossier](https://deluair.com/dossier), [Python coding practice](https://deluair.com/coding/), and [service status](https://deluair.com/status). |

## Selected Open-Source Repositories

Non-fork public repositories authored under [github.com/deluair](https://github.com/deluair) (`82` non-fork public repositories verified `2026-12-25`):

### Core Quantitative, Trade, and Policy Engines

- [hidalgo](https://github.com/deluair/hidalgo) — Rust + PyO3 economic complexity engine (Balassa RCA, Hidalgo–Hausmann ECI/PCI eigenvector solver, product proximity, and density), verified against TradeWeave's published rankings.
- [opensam](https://github.com/deluair/opensam) — Clean-room MIT-licensed US regional Input-Output and Social Accounting Matrix (SAM) toolkit on public federal accounts (BEA, BLS, Census, EPA), with gravity RPCs, multi-county MRIO, 90% uncertainty quantification, Federal Reserve [SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm) (eff. `2026-04-17`) validation gates, Web Studio, and MCP server.
- [supply-chain-atlas](https://github.com/deluair/supply-chain-atlas) — Product bill-of-materials value-chain tracer pairing measured UN Comtrade bilateral flows with evidence-graded component recipes.
- [arec530-trade-policy-lab](https://github.com/deluair/arec530-trade-policy-lab) ([live app](https://deluair.github.io/arec530-trade-policy-lab/)) — Interactive partial-equilibrium trade-policy lab covering tariffs, quotas, TRQs, export subsidies, small/large-country welfare accounting, and the 2018 China–US soybean tariff case on UN Comtrade HS 1201.

### Apple Silicon ARM64+NEON Econometric & Quantitative Suite

- [command-to-silicon](https://github.com/deluair/command-to-silicon) — Entry point to `69` public `*-silicon` repositories (verified `2026-12-25`: `66` primary domain repositories plus `3` public founding precursors—`command-to-silicon`'s `3` core kernels, [reghdfe-silicon](https://github.com/deluair/reghdfe-silicon), and [bd-gis-silicon](https://github.com/deluair/bd-gis-silicon)—`71` kernels across econometrics, trade, quantitative finance, banking risk, health economics, energy markets, and geospatial cartography), alongside [ppmlhdfe-silicon](https://github.com/deluair/ppmlhdfe-silicon) (structural gravity PPML-HDFE), [hatalgebra-silicon](https://github.com/deluair/hatalgebra-silicon) (Dekle–Eaton–Kortum and Caliendo–Parro trade counterfactuals), and [covar-silicon](https://github.com/deluair/covar-silicon) (CoVaR, SRISK, and Eisenberg–Noe clearing). Each kernel emits a standalone signed ARM64+NEON Mach-O executable (~16–35 KiB, zero `libc`/`libm` calls) directly from Python's standard library and validates FP64 numerical parity against reference solvers.
- **Empirical benchmark verdict (`2026-12-25` Apple M5 Max census):** A complete homogeneous single-machine symmetric audit against strict IEEE-754 `clang -O3 -mcpu=native` NEON-C (`0` `-ffast-math` violations, `0` plain-C holdouts) found **hardware parity**: across the **`66/66` primary public suite**, median **`0.999x`**, geometric mean **`0.9926x`** (`0.9886x` matched inline-transcendental controls), IQR **`[0.976x, 1.026x]`** (`50` ties, `5` modest, `11` LLVM, and **`0/66` clear wins `>= 1.20x`**); across the complete **`70/70` All-Silicon Fleet** (`66` primary plus `4` founding precursors, including public `bd-gis-silicon` at `0.986x` vs same-algorithm C-NEON / `1.19x–3.97x` vs portable 1T C11), median **`0.999x`**, geometric mean **`0.9935x`**, IQR **`[0.979x, 1.026x]`**, **`579`** Apple Silicon non-zero-idiom `eor.16b -> movi.2d #0` register-renamer stalls removed across middle-panel and precursor audits, **`0/70` `-ffast-math`**, and **`0/70` clear wins (`>= 1.20x`)**. Against interpreted Python/Stata/GeoPandas stacks, bare native binaries eliminate substantial startup, wrapper, and allocation overhead; against fair `-O3 -mcpu=native` C, modern compiler auto-vectorization already saturates Apple Silicon pipelines, showing that durable performance gains come from algorithmic redesign and memory-layout discipline rather than hand-encoding assembly over an unchanged algorithm.

### Benchmarks, Geospatial, and Archival Research

- [bangla-llm-bench](https://github.com/deluair/bangla-llm-bench) — Paired English and Bengali LLM accuracy benchmark (`18` models, `1,135` items across MMLU, Belebele, MGSM, and Bangladesh competitive exams) and per-token cost measurement.
- [econ-eval](https://github.com/deluair/econ-eval) — Reproducible neutral-judge benchmark (`12` models, `1,200` completions) evaluating LLMs on applied economics, trade, policy writing, and quantitative coding tasks.
- [bd_gis](https://github.com/deluair/bd_gis) — National-, division-, and district-scope Google Earth Engine geospatial platform for Bangladesh (satellite records back to 1975; 50 root modules including 28 Earth Engine modules plus survey/census ground-truth validation across water, flooding, river morphology, land cover, air quality, climate, agriculture, coastal change, and Sylhet haor wetlands).
- [bangladesh-rice-seasons](https://github.com/deluair/bangladesh-rice-seasons) — 20 m Sentinel-1 mapping of Aus, Aman, and Boro rice across all 64 districts and 544 upazilas of Bangladesh (`2017, 2022, 2023`), benchmarked against BBS (signed FY 2025–26 final output: `41.106 MMT` total, `21.039 MMT` Boro).
- [bangladesh-brick-kilns](https://github.com/deluair/bangladesh-brick-kilns) & [bangladesh-water-ml](https://github.com/deluair/bangladesh-water-ml) — Open satellite computer-vision pipelines for annual Bangladesh brick-kiln censuses (Sentinel-2) and cross-border river / Sentinel-1 flood mapping.
- [bangladesh-1971-names](https://github.com/deluair/bangladesh-1971-names) — Self-hosted village-level 1971 casualty-archive toolkit extracted from BDFacts (Bangla offline-first intake, append-only SHA-256 hash chain, HMAC-sealed editorial records, anti-double-counting hierarchical bounds, NSUM Wilson 95% CIs, and Chapman/Sekar–Deming capture-recapture MSE).

## Architecture

```mermaid
flowchart LR
    DATA["Primary Public Data (CEPII BACI, WB, IMF, BB, BBS, BEA, FDIC, FRED)"]
    PLATFORMS["Public Platforms (BDPolicyLab, TradeWeave, FinObservatory, BDFacts)"]
    KERNELS["Open-Source Engines (hidalgo, opensam, Supply-Chain Atlas, ARM64 Silicon Suite, Evals, GIS, 1971 Archive)"]
    HUB["Personal Site & Advisory (deluair.com, Consultancy, M4A Evidence)"]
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

This repository uses zero external runtime dependencies (Python 3 standard library and Bash) and zero hosted GitHub Actions workflows. All verification runs locally via `scripts/verify.sh`:

```bash
# Fast deterministic offline audit (syntax, lint, tests, allowlist, Mermaid, privacy/CI checks)
bash scripts/verify.sh

# Full live HTTPS reachability audit for every external URL in README.md
CHECK_LIVE_URLS=1 bash scripts/verify.sh
```

Repository layout:

- [README.md](README.md) — Public profile, verified platform catalog, and empirical benchmark summary.
- [scripts/verify.sh](scripts/verify.sh) — Executable local verification gate coordinating syntax, lint, unit tests, offline hygiene, allowlist checks, and optional parallel live HTTPS link probing.
- [scripts/profile_audit.py](scripts/profile_audit.py) — Zero-dependency Python 3 standard-library audit engine shared by `verify.sh` and the test suite (CommonMark fence parsing, link/fragment validation, public-allowlist enforcement, privacy/secret scanning, and hosted-CI detection).
- [tests/test_profile_repo.py](tests/test_profile_repo.py) — Automated `unittest` suite validating Markdown structure, Mermaid syntax, canonical and relative links, public-repository allowlist safety, empirical honesty, privacy/path/secret hygiene, and zero billable hosted CI workflows.

## Profiles

- Website: [deluair.com](https://deluair.com)
- Advisory: [deluair.com/consultancy](https://deluair.com/consultancy/)
- GitHub: [github.com/deluair](https://github.com/deluair)
- Google Scholar: [Publications](https://scholar.google.com/citations?user=D2tL-aUAAAAJ)
- LinkedIn: [linkedin.com/in/mddeluairhossen](https://linkedin.com/in/mddeluairhossen)
- X: [@DeluairHossen](https://x.com/DeluairHossen)

## Scope and Limitations

- **GitHub profile auto-rendering:** GitHub displays a profile README automatically on a user overview page only from a public repository matching the active handle. Retaining the legacy `dulal1` slug, `deluair/dulal1` operates as a standalone, verification-gated public portfolio index.
- **Upstream freshness:** Platform data vintages, coverage counts, and repository totals evolve independently on their live hosts and upstream repositories. Figures stated here carry their `2026-12-25` verification date and defer to each platform's own manifest or data documentation.
- **Offline vs. live link checks:** Default verification runs offline for speed and determinism; verifying live HTTP responses requires setting `CHECK_LIVE_URLS=1`.
