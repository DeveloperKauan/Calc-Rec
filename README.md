# Decision Systems Lab

[Open the terminal](https://decision-systems-lab.rayo-da-vila-5801.chatgpt.site) · [Equities and verification](docs/EQUITIES.md) · [Earlier release gates](docs/DELIVERY.md) · [Reproduction guide](START_HERE.md) · [CI](https://github.com/DeveloperKauan/Calc-Rec/actions/workflows/research-ci.yml)

A Brazilian equity research terminal for investigating what would change a decision. The UI is in Brazilian Portuguese. The research code runs independently of the UI. No brokerage connection or investment recommendations.

Press **/**, select **PETR4**, choose **Margem**, and compare with **VALE3**. Expand the source disclosure to inspect the annual accounts behind each observation. Export both series or start a thesis. Pin symbols for the next visit on this browser.

## Daily review · 0.13

Open [PETR4](https://decision-systems-lab.rayo-da-vila-5801.chatgpt.site/?acao=PETR4) and choose **Análise**. The terminal compares the 21-session price change with the median change of at least three other issuers in the same B3 segment. Each peer contributes one class, selected by the latest session’s financial turnover. Both endpoints must exist. The selection uses current information and unadjusted prices, so it is descriptive and sensitive to corporate actions. **Explorar** can isolate papers with a falling price and growing accumulated net income versus a positive prior-year base. Different reporting horizons can coexist. Read the dates and original documents before drawing conclusions.

Star a ticker to see **Desde a última consulta**. The top panel compares the most recent two distinct snapshots seen on this browser for each favorite, monitored security or active thesis. Reloading the same data preserves the comparison. New filings stay flagged until acknowledged. A single visit has only the latest daily change for context. No quote is interpolated for missed visits. Removing a ticker from all three lists drops its local observation history.

**Alertas e tese** records a reference close, ISIN, document version, optional threshold and review note on this browser. The **Revisar** list includes price conditions at the latest official close, changed documents, ISIN changes and due dates from saved thesis drafts. Saving resets the checkpoint. Reviews are evaluated when the interface renders, including after a new snapshot loads. There is no push delivery, account or background notification service. Personal CSV overlays never trigger a price rule. The analysis download includes sources and comparison inputs, excluding local notes. The comparison JSON remains available for the underlying statements.

## Brazilian equities

[Open ITUB4](https://decision-systems-lab.rayo-da-vila-5801.chatgpt.site/?acao=ITUB4) or search by ticker, company or CNPJ. The 15 December 2026 release indexed 481 codes, including 434 with trades in the historical window. Compare up to four symbols, inspect annual and trailing statements and export the evidence. A personal price CSV stays in the current tab. [Coverage, calculation rules, known gaps and checks](docs/EQUITIES.md).

## Four decisions

| Question | Evidence | Decision |
| --- | --- | --- |
| Did risk targeting work? | [249 test sessions](reports/observed.json), [calendar](reports/calendar.json), [close reconciliation](reports/reconciliation.json) | Annualized volatility fell from 34.66% to 14.31%. The interval for the mean return difference includes zero. |
| Should a small LLM answer financial questions? | [Per-question CPU results](reports/model.json) and [official filings](data/public.json) | The validated model answered one of twelve cases. Keep deterministic calculations and explicit abstention. |
| Can a CTA experiment support rollout? | [Power simulation](reports/power.json), [participant audit](src/experiment-audit.js) | Under the planning assumptions, 6,000 units give about 28% joint success. Reassess traffic before launch. |
| Should a passive buy replace an immediate order? | [57,515 AMZN events](reports/book.json) | Joining the queue filled just 1.28% on average under conservative assumptions. Marking residual inventory can hide this failure. |

Read [the four studies](docs/STUDIES.md) for estimands, alternatives, negative results and limitations. The original [methods](docs/METHODS.md) and [release history](docs/RELEASE_HISTORY.md) describe earlier experiments.

## Run

Use Python 3.13 and Node.js 22 or newer. The build uses the Python standard library.

```sh
python tools/build.py
# Open index.html offline, or run the private collector
python tools/serve_market.py --open
```

For a local regression run from a fresh checkout, generate the synthetic test inputs first.

```sh
python -m pip install -r requirements-research.txt -r requirements-browser.txt
python -m playwright install --with-deps chromium firefox webkit
node tools/experiment_audit_demo.js
node tools/run_demo.js
npm test
python -m unittest discover -s tests
python tests/browser_warm.py
python tests/browser_daily.py
```

## Deployment boundary

- **Public** — the only deployed artifact is the static HTML under `dist/`. Script hashes restrict execution. A scheduled GitHub job checks B3 and CVM every two hours. The app requests the compressed dataset on launch and every two hours. Official closing prices are D-1 or earlier. Supplemental quotes and the optional catalog use public brapi endpoints directly from the browser. Provider coverage, CORS, cache age and quotas can vary. Read each date.
- **Private** — a single-user Python service on loopback validates adjusted bars, compounds SGS 11 cash, journals accepted snapshots and serves local research. The browser never receives the provider token. Do not forward this port through an internet proxy. Private adjusted series stay outside Git.
- **Offline** — bundled disclosures, historical studies and explicit synthetic examples remain usable. The public Atlas simulator starts with synthetic data unless a validated collection or user file is selected. The archived empirical report is available separately inside Atlas.
- **Storage** — thesis drafts and pins live on the current browser origin. Export before clearing site data. No cross-device synchronization. Public hosting and data providers receive normal HTTP requests. No participant telemetry is enabled.

The previous calculator is preserved on [archive/calculator](https://github.com/DeveloperKauan/Calc-Rec/tree/archive/calculator). The new project retains the repository name requested by its owner.
