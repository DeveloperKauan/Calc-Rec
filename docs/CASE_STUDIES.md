# v0.9 — Evidence integrity for quantitative allocation and financial QA

See `RELEASE_V09.md`, section 7, for the English portfolio case study and fully reproducible evidence. The exact-accounting 283-month historical replay reports economic underperformance of RMS24 against the 60/40 policy and cash; 1,812 calculations were independently reproduced. The paired 140-case development regression removed 41 unsupported answers with no loss on the 59 supported cases. No prospective returns, external authentication, blind LLM evaluation or production deployment are claimed.

---

# Research portfolio — case studies (English)

These narratives describe the actual 0.2 prototypes and experiments. They are **not** claims of personal work history, live trading performance, product growth, enterprise scale or deployed production systems. Review and reproduce the software before presenting it as your own portfolio work.

## 1 — Atlas Quant: risk control, not return prediction

**Problem.** A portfolio researcher must choose risk policies that survive costs and a change in market regime, instead of maximizing a historical Sharpe ratio.

**Decision.** Compare a volatility-targeted equal-weight sleeve with a static equal-weight benchmark. Select one of five forecasting specifications by QLIKE on a temporal validation interval; never select by holdout return. Restrict exposure to 0–100%, keep the residual in cash, charge a proportional turnover cost after mark-to-market drift, and use a paired circular-block bootstrap as a descriptive active-return interval.

**Implemented evidence.** A synthetic 1,500-day market fixture and 300-day holdout; a 12% target and 10 bps cost; selected model Rolling 20; realized volatility 12.51% vs 25.94% and drawdown −11.66% vs −24.55%. CAGR 16.84% vs 25.31%. The active-return interval spans zero, so do not claim superior returns or alpha. The more complex forecasters did not beat the simple baseline at selection. Independently reproduced in Python, with 14 summary metrics matching JavaScript to 1e−9. Added exploratory monthly long-only minimum variance using sample and Ledoit–Wolf covariance and optional HAC factor regression.

**Technical discussion.** Why QLIKE? How are weights lagged? Why use half the L1 drift-adjusted change for turnover? What happens to the claim after the analyst tunes parameters against the holdout? Which frictions and point-in-time issues are missing? Why are NEFIN published portfolio series not directly tradeable?

**Next evidence.** Pre-register real NEFIN factor and industry sleeve study, acquire permitted input and preserve hashes, inspect construction methodology and cash alignment; publish the result whether positive or negative.

## 2 — Veritas AI: verified numeric answers

**Problem.** Financial documents contain multiple periods, currencies and accounting definitions. A fluent but unsupported answer is a material product failure.

**Decision.** Separate question interpretation from evidence and arithmetic. Only execute a finite set of typed operations (lookup, consecutive-year relative change, Capex/operating cash flow). Require exactly one consistent source record per operand, refuse missing/ambiguous values and incompatible units, and attach provenance. Distinguish reported net income from net income excluding exclusive events; do not silently convert currencies. The optional local Ollama adapter proposes JSON intent and requires explicit human confirmation, never model-generated numbers.

**Implemented evidence.** 13 reported, rounded public facts from Petrobras and Vale releases. 34 hand-authored regression cases passed, including 16 required refusals. This is a regression set, not independent LLM accuracy. The offline engine uses rules; no LLM was run. A CVM staging adapter handles statement/period/version/scale checks on fixtures, with manual semantic review required before facts are added.

**Technical discussion.** What is a semantic mismatch versus a retrieval miss? How would you audit restatements? How would you design blind held-out questions for unseen companies? How can a model route a tool call without controlling numeric truth or arbitrary actions? How do precision, coverage and cost trade off?

**Next evidence.** Expand source coverage with licensed CVM files, add document-table lineage, create independently authored evaluation splits, run an actual local LLM, measure answer correctness, evidence precision, abstention calibration, latency and cost.

## 3 — Product Science: a decision memo instead of a p-value

**Problem.** Product managers can overinterpret a conversion increase without checking assignment quality, practical importance, safety, sample design and economic assumptions.

**Decision.** Define a single primary outcome, an adverse outcome, a minimum economically important effect, a planned baseline and alternative effect, a fixed horizon, and a hypothetical unit value. Use Newcombe's independent-proportion interval; block decisions on sample-ratio mismatch, unfinished horizon, unproven safety, uncertain practical effect or negative conservative economics. The reference SDK deterministically assigns pseudonymous units; it does not collect any production data.

**Implemented evidence.** A synthetic 50,000-unit experiment yields +3.5 pp conversion (95% CI +2.74 to +4.26 pp) and a conditional R$26,000 net rollout estimate under stated assumptions. SRM, small-sample and harmful scenarios block rollout. Across 20,000 independent Bernoulli replicates with planning assumptions, nominal 95% interval coverage was 95.05% under a null and the planned probability of exceeding the 1.5 pp minimum by the lower bound was 80.08% under the alternative. No real product impact is claimed.

**Technical discussion.** Explain the difference between testing a zero null and proving a minimum useful effect. Why is a fixed horizon required? What if units cluster, assignment is unstable, or treatment changes exposure? Why are a click and a WhatsApp join different metrics? What would establish a value-per-conversion assumption?

**Next evidence.** Conduct actual user discovery and obtain authorization to instrument a privacy-preserving community-CTA test; use a genuine baseline and preregister the protocol. Determine feasibility before proposing sample size or launch timing.

## 4 — Execution Lab: cost versus completion

**Problem.** A low mean execution cost can hide underfilled parent orders or poor tail risk. Trading policies must be compared on the same simulated market paths, with explicit liquidity and latency assumptions.

**Decision.** Compare aggressive immediate, TWAP and participation-proxy schedules against common synthetic price, spread and depth paths. Model order latency, depth consumption, partial fills, fees and decaying own impact. Mark the unexecuted residual to terminal mid for implementation shortfall without fabricating fills. Report completion, fill, mean, P95 and paired Monte Carlo uncertainty.

**Implemented evidence.** Under default 160 paths, TWAP averaged 2.90 bps and filled every parent; participation proxy averaged 3.80 bps with lower P95, immediate averaged 5.49 bps and had 98.75% completion. A 24-configuration stress grid reveals that mean cost can be deceptively low for incomplete orders. This is synthetic market-taking simulation, not exchange replay or trading results.

**Technical discussion.** Why compare common random numbers? How is signed shortfall computed for a sell? Why does a marked residual not mean completion? How would one model queue position, cancellation, adverse selection and exchange timestamps? Why can the simulator not replace HftBacktest or ABIDES?

**Next evidence.** Integrate an existing matching engine only after auditing its contracts and ownership; replay a legally usable L2/L3 sample with explicit timestamp/queue assumptions; add calibration, latency and policy validation on withheld days.

## v0.4 — additional portfolio evidence (English)

### Constrained Portfolio Studio
Built a capped-simplex optimizer, monthly portfolio accounting, chronological selection and a separate held-out evaluation. Cross-checked all four policies against an independent SciPy implementation and 36 generated PSD optimization problems. The selected minimum-variance policy reduced annualized volatility from 25.96% to 23.07% in the synthetic test while annualized return fell from 25.12% to 14.85%; the result illustrates a risk/return trade-off rather than fabricated alpha. The demonstration is not a Brazilian market backtest.

### Experiment Studio
Implemented fully interacted ANCOVA with HC3 covariance and mandatory assignment/horizon diagnostics. Cross-checked treatment coefficient and robust standard error against statsmodels. Demonstrated a 50.9% variance reduction on a deliberately correlated synthetic pre-period metric; a separate 600-replicate simulation illustrates finite-sample behavior under one specified DGP. No real Meu Provão impact is claimed.

### Evidence registry and operations
Added 14 quarterly financial facts from official 2026Q3 Petrobras and Vale releases. Kept currency, period, reporting definition, and source explicit; annual figures cannot stand in for a quarter. Implemented content-addressed local market snapshots and conservative overlap-based historical accumulation. External long-history ingestion remains unverified due to network access restrictions; the integration tests use controlled fixtures.

### Execution policy selection
Compared seven market-taking policies on identical selection paths, then froze the selected policy for a distinct held-out seed range and separate liquidity stress. A nominal one-sided Wilson lower bound controls simulated completion eligibility. The default demonstration selects a higher mean cost/lower tail risk trade-off over TWAP. The model is not calibrated to B3 order-book data.


## Empirical Brazil research (v0.5)

See the English case study in [RELEASE_V05.md](RELEASE_V05.md#10-portfolio-case-study-english). This is the current Atlas evidence case. It supersedes any claim that all research uses synthetic inputs, but the daily Atlas and Portfolio Studio demonstrations remain synthetic unless authorized history is imported.


## v0.6 — Equity research and portfolio risk

See [RELEASE_V06.md](RELEASE_V06.md#english-portfolio-case-study) for the new empirical risk and valuation case study, including independent validation and explicit limitations.


## v0.10 — Decision Assurance

The current English case study, assumptions, controlled synthetic evidence and reproducibility instructions are in [RELEASE_V010.md](RELEASE_V010.md). No real user conversion lift or deployed data-readiness certification is claimed.
