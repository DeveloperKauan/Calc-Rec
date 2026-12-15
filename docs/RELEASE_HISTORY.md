# Warm Terminal — UI edition

This package preserves the v0.10.0 research release and replaces the visual interface. See [design and validation notes](docs/WARM_TERMINAL.md). The original research documentation follows.

---

# Decision Systems Lab

**Quantitative finance · Evidence-grounded AI engineering · Product science · Execution research**

A reproducible research portfolio built around one question: how do we make a defensible decision under uncertainty? Release **0.10.0**, a working research prototype, not production software or investment advice.

## v0.10 — Decision Assurance

**[Current release, methods, validation and case study](docs/RELEASE_V010.md).** Unit-level fixed-calendar experiment audit, assignment reproduction, missing-data bounds, explicit refusal before maturity, and independent B3 data-readiness/cache validation. 502 computational tests; 16,048 independent audit checks; full desktop/mobile route regression plus 16 new targeted Chromium checks. No live experiment, official new historical data, real LLM or deployment. Start with `START_HERE.md`; earlier release sections are historical.

## v0.9 — Evidence Integrity & Decision Reliability

**[Previous release, methods and case study](docs/RELEASE_V09.md).** Exact-accounting replay of 283 historical NEFIN proxy months; archive-to-normalized-data verification and prospective ledger audit; paired regression of 140 financial queries against v0.8. 465 computational tests, 42 distinct browser checks, 1,812 independent numerical comparisons and three real loopback GET endpoints verified. The prospective engine and registration are unchanged; no new forecasts, official downloads, LLM run or deployment. Start with `START_HERE.md`. Older release sections below are historical.

## v0.8 — Research Integrity

**[Release report, methods and English case study](docs/RELEASE_V08.md).** A frozen 2027 prospective paper-research protocol, SQLite event registry, exact-byte archival of official NEFIN snapshots, version-aware CVM staging, and conservative financial query semantics. Preserves the 12 existing routes. No prospective returns or forecasts yet: history through November 2026 is required, and external DNS was unavailable. 305 computational tests and 46 distinct Chromium checks passed; two real loopback HTTP endpoints tested; actual browser HTTP origin was blocked. Start with `START_HERE.md`. All older release sections below are historical.

## v0.7 — Robust Decision Engine

**[Release, methodology, and reproducibility report](docs/RELEASE_V07.md)**. Preserves all 12 routes and the data collector. New risk-model validation, source-publication cutoffs, valuation probability ambiguity, planned-look experiment gates and minimax execution selection. Atlas has a conservative additional one-session signal lag, independently reproduced in Python. No new live data or production claims. 242 computational tests; 40 distinct Chromium checks; separate independent numerical validation. See the release for test assumptions and restrictions. Older release sections below are historical.

## v0.6 — Research and Risk Desks

See **[RELEASE_V06.md](docs/RELEASE_V06.md)** for detailed provenance, methods, results and limitations. Two new routes (`#desk`, `#risk`) provide deterministic FCFE scenario/reverse valuation, an explicit, local research journal with exportable revisions, and historical portfolio tail-risk analysis using 352 observed daily returns from an educational mirror (2022–2023, **not current risk**). Real-company assumptions are not generated. The standalone HTML uses no external JavaScript dependencies; live market queries require access to the provider and, outside the demo, an authorized token in the local service. The new local quote endpoint is rate-limited and preserves previously valid data.

```bash
python tools/build.py
node --test tests/*.test.js
python -m unittest discover -s tests -p 'test_*.py' -v
python tools/validate_desk.py
python tests/browser_test.py
```

142 JS + 78 Python tests, 30 browser checks (mock Storage contract, actual HTTP-origin persistence not tested), 363 independent NumPy/SciPy scalar comparisons. No live deployment or new production experiment. Before public redistribution, verify data-provider rights. Notes are local to the browser, not encrypted or synchronized; export backups. Prior release sections below are historical.

## v0.5 — Empirical Brazil Research

**[Release report and English case study](docs/RELEASE_V05.md).** The project now includes two reproducible empirical research routes: `#evidence` (official B3 annual index levels, secondary CDI and factor diagnostics) and `#nefin` (308 monthly observations derived from a public educational mirror of NEFIN daily factors through August 2026). Four volatility estimators are selected on a chronological validation partition; the chosen risk policy is compared against full market, 60/40 and cash. The model did not beat cash in the retrospective test. Separate daily factor evidence uses HAC inference and Holm adjustment.

Open `index.html` without installation, or run `python tools/serve_market.py --open` for scheduled B3 and NEFIN collection. The online services preserve the frozen study and last validated cache; the user explicitly selects the collected dataset. Direct external data downloads failed in this execution environment. The data mirror was read through GitHub and the monthly aggregation reconciled; its raw contents have not been authenticated against the official download. See the release report for exact source IDs, methods, limitations, and licensing considerations.

```bash
python tools/build.py
node --test tests/*.test.js
python -m unittest discover -s tests -p 'test_*.py' -v
python tools/validate_nefin.py
python tests/browser_test.py
```

189 computational tests and 24 browser checks passed. 60 independent NumPy comparisons on the derived datasets passed. The historic v0.4 sections and reports below remain documentation of that earlier release. No new real-money trade, production experiment or live LLM was executed.

## v0.4 — Decision Systems Research Platform (historical baseline)

The primary changes are documented in **[docs/RELEASE_V04.md](docs/RELEASE_V04.md)** (Portuguese), including independently reproduced numerical results. The prior four labs remain; two new research studios are available at `#portfolio` and `#causal`. The release adds a private SQLite snapshot journal and conservative incremental adjusted-history extension, 14 sourced 2026Q3 facts, and a fixed-holdout execution-policy selection study.

```bash
python tools/serve_market.py --open
# For a private scheduled one-shot job (not concurrent with the service):
python tools/market_job.py --quotes-only
```

The `Dockerfile` and `compose.yaml` provide a persistent, loopback-bound deployment configuration; Docker itself was not available to build in this environment. The browser, numerical tests, journal and provider fixtures were exercised. No remote server or public repository was deployed.

### New reproducibility checks

```bash
python tools/make_quarters.py
python tools/build.py
node tools/portfolio_demo.js
python tools/validate_portfolio.py
node tools/advanced_demo.js
python tools/validate_causal.py
node --test tests/*.test.js
python -m unittest discover -s tests -p "test_*.py" -v
python tests/browser_test.py
```

The portfolio test uses a fixed 60/20/20 temporal partition, monthly rebalancing, a one-session signal lag, capped simplex projection, and a SciPy-independent numerical reference. The experiment studio uses fully interacted, centered ANCOVA with HC3, not the classical common-slope CUPED formula. The execution search uses disjoint deterministic seed ranges for selection, test and stress, with no post-test policy switching.

## v0.3 baseline — B3 Market Intelligence

Start with **[START_HERE.md](START_HERE.md)** (Portuguese). This release contains a dated, manually sourced closing snapshot, a 45-record partial catalog sample from a real brapi response observed through web access, and a market data service with optional authenticated endpoints. The seed is not a certified historical database. Automatic refresh was implemented and exercised against mocked provider responses; outbound network requests in the code execution environment failed. Do not claim the complete live feed has been verified.

```bash
# Python 3.11+ (stdlib only; no API key for the public catalog/demo)
python tools/serve_market.py --open
```

The local service refreshes the public catalog and configured quotes every 60 minutes during a weekday market window (plus startup and manual refresh) and attempts adjusted history every 24 hours. It persists a local cache, not a public data feed. The single-file browser also attempts the public catalog and demo quotes, subject to CORS/network limits. A dataset is promoted only after strict validation of adjusted prices, aligned dates, BCB SGS 11 cash and at least 500 observations. See configuration and source rights in [START_HERE.md](START_HERE.md).

## Run it (offline fallback)

Open `index.html` in a browser that allows local JavaScript. It is a self-contained file: no CDN, external font, model download or mandatory backend. Market connectivity is optional and externally sourced. The research routes are `#atlas`, `#portfolio`, `#veritas`, `#product`, `#causal` and `#execution`. The market terminal is `#market`. A mobile file preview may show only HTML or disable scripts; use a regular desktop browser, or serve the directory locally:

```bash
python -m http.server 8000 --bind 127.0.0.1
# then open http://127.0.0.1:8000
```

Do not publish confidential data in the served directory. All browser calculations and CSV imports are local. Clicking a citation opens the corresponding external public source. Browser results can be exported as JSON. The new `#market` route also has an optional online collector.

## What is implemented

| Lab | Decision | Evidence in this release |
|---|---|---|
| Atlas Quant | Can a risk-targeting policy control exposure versus equal weight? | Seeded synthetic market; chronological model selection and holdout; independent Python replication; exploratory minimum variance research; real-data normalization adapter. |
| Veritas AI | Is a numerical financial answer justified by evidence? | 27 curated public financial facts (13 annual, 14 quarterly) from five company releases, 34 annual regression questions plus 32 quarterly tests, typed calculations, refusal; optional local model intent routing, not exercised against a real model. |
| Product Science | Is a hypothetical product change safe and valuable enough to roll out? | Independent-proportion intervals, SRM, design-based sample planning, guardrail and economics gates, simulated coverage/power study, pseudonymous assignment reference SDK. |
| Execution Lab | Which market-taking schedule meets a completion constraint at acceptable cost? | Common-random-number Monte Carlo, three policies, paired cost uncertainty, 24-scenario stress grid; synthetic order books only. |

### Start from the evidence

- `docs/RELEASE_NOTES_PT.md`: what changed, measured results and limitations in Portuguese.
- `docs/CASE_STUDIES.md`: concise English research cases for interview preparation.
- `docs/METHODS.md`: formulas, data contracts and assumptions.
- `docs/COMPETITIVE_POSITIONING.md`: market references, testable differentiation and gaps.
- `docs/ROADMAP.md`: prioritized next stages, release gates and proposed Meu Provão experiment.
- `reports/`: full machine-readable results, QA output and actual interface screenshots.

## Reproduce the release

Requirements for the offline browser: none. For reproducible research and tests: Node 22+, Python 3.11–3.13, and the optional research dependencies. The build uses only the Python standard library. The installed environment used Node 22.16.0, Python 3.13, pandas 2.2.3, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0, statsmodels 0.14.6, openpyxl 3.1.5, Playwright 1.57.0. `xlrd` is declared for old XLS workbooks but was not installed or exercised against a live NEFIN workbook in this environment.

```bash
python -m venv .venv
# activate the virtual environment according to your OS
pip install -r requirements-research.txt
python tools/make_facts.py
python tools/build.py
node tools/run_demo.js
node --test tests/*.test.js
python tools/research.py data/atlas-synthetic-returns.csv --output reports/python-quant.json
python -m unittest discover -s tests -p test_research.py -v
python tools/validation_study.py
node tools/stress_execution.js
```

Optional browser QA (requires Playwright and an installed Chromium binary; set `CHROMIUM_PATH` on other systems):

```bash
pip install -r requirements-browser.txt
CHROMIUM_PATH=/usr/bin/chromium python tests/browser_test.py
```

The test uses Playwright `set_content` because navigation to file:// and external test URLs was blocked in the execution environment. It exercises the embedded HTML and hash routes, not an external deployment or Safari/iOS. The real mobile device experience has not been validated.

### Financial question-answering

```bash
python tools/veritas_cli.py 'Qual foi o lucro líquido da Petrobras em 2025?'
```

Optional local-model path, if Ollama is already installed and an appropriate model is downloaded: `python tools/veritas_cli.py 'your financial question' --ollama YOUR_LOCAL_MODEL`. The model proposes JSON intent; a person confirms entity, metric, operation and date. The engine validates the operation and calculates with curated facts. The provider does not supply financial values, cannot invoke arbitrary tools and is not a source of truth. The optional Ollama request is implemented but was not exercised with a running model. The engine's tool boundary and rule path were tested. No claims about generative-model quality or broad RAG performance are made.

### Data from official Brazilian sources

NEFIN: [portfolio catalog](https://nefin.com.br/data/portfolios/) · [industry portfolio workbook](https://nefin.com.br/nefindata/portfolios/7_portfolios_sorted_by_industry.xls). BCB: [daily Selic series, SGS 11](https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic). Use the original files only with appropriate rights. NEFIN portfolios are research proxies, not investable instruments; the archive may contain revisions.

```bash
python tools/prepare_nefin.py /path/to/industry.xls --inspect
# use the exact worksheet, header offset, date/asset labels shown by --inspect:
python tools/prepare_nefin.py /path/to/industry.xls --sheet 'EXACT_SHEET' --header 0 \
  --date-cols Year Month Day --assets 'EXACT_ASSET_1' 'EXACT_ASSET_2' \
  --cash-file /path/to/sgs11.json --cash-date data --cash-value valor \
  --cash-date-format '%d/%m/%Y' --cash-unit percent --output data/atlas-import.csv
python tools/research.py data/atlas-import.csv --output reports/atlas-import-research.json
```

The names above are illustrative, not asserted NEFIN workbook schema. An explicit mapping avoids silently guessing worksheet content. The adapter expects decimal-fraction market returns and converts cash from a caller-specified unit. It fails for missing aligned dates, duplicate dates, invalid returns and inconsistent columns. It creates a SHA-256 provenance manifest. Upload the output CSV to Atlas, or use the Python CLI. Optional factor attribution: provide `--factors /path/to/factor-returns.csv`, with `date` and named daily fractional factor return columns, covering the entire holdout. The Python script aligns without dropping missing observations and uses HAC(5) errors.

CVM: [DFP catalog](https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp) · [2025 archive](https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip).

```bash
python tools/prepare_cvm.py /path/to/dfp_cia_aberta_2025.zip --inspect
# choose a consolidated statement member, CVM company code and account code after reviewing schema
python tools/prepare_cvm.py /path/to/dfp_cia_aberta_2025.zip \
  --member dfp_cia_aberta_DRE_con_2025.csv --company-code 9512 \
  --account 3.01 --year 2025 --output data/staged-cvm-account.json
```

The example company/account should be independently checked before using the result. Staged records preserve reported scale, currency, version, dates, statement scope, source archive hash and account description. The tool rejects ambiguous reference dates or duplicate latest accounts. Staged accounts must be reviewed for equivalence to Veritas metrics before a curator adds them to `data/facts.json`. DFP revisions are not point-in-time history. No raw NEFIN/CVM files were fetched or redistributed; their download failed due to the environment's external network restrictions. Both adapters were tested on synthetic fixtures, not on the original files. Do not claim successful live ingestion yet.

## Verification — v0.2 baseline

- 44 Node tests passed: research engines and reference assignment SDK.
- 8 Python tests passed: cross-language parity, optimizers, HAC regression, ingestion fixtures and intent boundary.
- 10 browser route/viewport checks passed (five routes at 1440px and 390px), including interaction, no uncaught JavaScript errors and no horizontal page overflow.
- 34/34 hand-authored Veritas regression questions passed (18 answerable and 16 unsupported). Not a blind benchmark.
- 14 Atlas summary metrics matched between JavaScript and Python within 1e-9 on the bundled fixture.
- Statistical coverage and power checks: 20,000 simulated experiments per scenario; not real product observations.
- Execution stress study: 24 configurations × 200 common market paths, three policies per path.

## Architecture

```mermaid
flowchart LR
  A[Public facts / synthetic fixtures / local CSV] --> B[Validated contracts]
  B --> C[Deterministic JS engines]
  C --> D[Single-file responsive browser UI]
  C --> E[JSON reports]
  A --> F[Python independent research + adapters]
  F --> E
  G[Optional local LLM] --> H[Human-confirmed typed intent]
  H --> C
```

`src/engine.js` contains pure kernels and shared validation; `src/ui.js` renders the browser; `src/style.css` and `src/index.template.html` form the UI; `tools/build.py` embeds source and data in `index.html`. The research layer is deliberately separate so claims can be independently replicated. `src/experiment-sdk.js` is a reference deterministic assignment function, not an analytics SDK or deployment. The repository remains a prototype and is not a fully production-hardened service.

## Boundaries and integrity

No live orders, investment recommendations, real user impact, actual transaction costs, production deployment, private employer data, private company code or unauthorized scraping. The v0.3 collector uses documented API endpoints; rights to the resulting data must be checked before redistribution. No public repository or domain was created. No real experiment was run on Meu Provão. The financial corpus uses rounded values and a limited definition mapping; do not generalize the regression set into LLM accuracy. All bundled Atlas/Execution performance and Product Science outcomes are synthetic. Atlas can consume a separately validated market dataset when the collector succeeds. Repeated holdout exploration makes it exploratory, not an untouched confirmation. See the roadmap before representing this as professional production experience.

Data sources are attributed in `data/facts.json` and `docs/COMPETITIVE_POSITIONING.md`. Source code is intended for the user's portfolio; no license for third-party raw data is granted. Project names are working names, not trademark-cleared brands.
