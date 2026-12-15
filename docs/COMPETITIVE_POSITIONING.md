# Competitive positioning — what is different and what must be proven

This is a targeted comparison of publicly documented capabilities and research references, not a comprehensive 2026 product teardown, customer study or proof of superiority. The product names are provisional. Links were reviewed where relevant during planning/execution; some are foundational readings carried from the prior blueprint.

| Lab | Market reference | Hypothesis for a narrower, useful wedge | Current evidence | Missing before any superiority claim |
|---|---|---|---|---|
| Atlas | QuantConnect research/backtesting; Portfolio Visualizer | Brazilian research-proxy risk decisions with transparent temporal selection, negative results, cost sensitivity and independent replication | Offline QLIKE selection/holdout; JS/Python parity, synthetic scenarios | NEFIN original data, fixed independent protocol, real robustness/benchmark comparison, usability study |
| Veritas | Financial research assistants such as AlphaSense/Fiscal.ai; FinanceBench | Small auditable numeric question-answering layer for Brazilian financial statements; explicit units, definitions and conflict/refusal | 13 public facts; deterministic tool boundary; 34 authored regressions | Full document lineage, blind held-out real questions, actual LLM, latency/cost, comparison against strong RAG baseline |
| Product Science | Statsig, GrowthBook, Amplitude | Decision memo for small product teams, combining business-relevant effect, safety, sample design and conditional rollout economics | SRM/IC/gates, coverage/power simulation, assignment reference SDK | Real team discovery, sufficient traffic, privacy-compliant instrumentation, actual decision outcome, multiple metric/sequential design |
| Execution Lab | HftBacktest, ABIDES | Transparent teaching/research lab for execution tradeoffs and completion constraints, with controlled common-path stress tests | 3 market-taking policies; 24 scenario configurations | Legally usable replay data, queue and order book calibration, existing FIFO integration, out-of-sample performance on real feeds |

**Positioning rule:** advanced capabilities already exist in competitors. Do not market generic volatility targeting, citation links, A/B statistics or market replay as novel inventions. The differentiation is a focused workflow and a measurable evidence contract. Test the workflow with intended users and compare task completion, correctness, reproducibility and total cost, not the number of features.

## Public data and primary references

- NEFIN, University of São Paulo. [Portfolios](https://nefin.com.br/data/portfolios/) and [Risk Factors](https://nefin.com.br/data/risk-factors/). The catalog describes daily published portfolio returns, including seven industry portfolios; original workbook unavailable in this environment. The research uses synthetic data unless the user supplies authorized inputs. No redistribution rights inferred.
- Banco Central do Brasil. [SGS series 11 — daily Selic](https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic). Confirm units and alignment before conversion.
- CVM. [DFP dataset](https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp). Includes standardized statements and revisions; see catalog license and metadata. Staged ingestion not run on original archive.
- Agência Petrobras. [2025 results](https://agencia.petrobras.com.br/w/negocio/lucro-l%C3%ADquido-da-petrobras-alcan%C3%A7a-r-110-bilh%C3%B5es-em-2025) (06 March 2026) and [2024 results](https://agencia.petrobras.com.br/pt/w/negocio/petrobras-lucra-r-36-6-bilhoes-em-2024). Curated rounded numerical facts, not copied article text.
- Vale. [2025 annual report release](https://vale.com/w/vale-releases-2025-annual-report-highlighting-progress-in-safety-sustainability-and-value-creation?assetEntryId=11985529). Curated three reported values; no full report ingestion.

## Research and competitive references

- Moreira and Muir (2017). [Volatility-Managed Portfolios](https://www.nber.org/papers/w22208). Motivates studying risk scaling; does not imply this implementation reproduces the paper or finds alpha.
- Ledoit and Wolf (2004). *A well-conditioned estimator for large-dimensional covariance matrices*. [scikit-learn LedoitWolf implementation](https://scikit-learn.org/stable/modules/generated/sklearn.covariance.LedoitWolf.html). Portfolio shrinkage reference.
- Bailey et al. [The Probability of Backtest Overfitting](https://escholarship.org/uc/item/4w1110bb). Temporal selection alone does not eliminate repeated-research overfitting.
- QuantConnect. [Research Guide](https://www.quantconnect.com/docs/v2/cloud-platform/backtesting/research-guide). Explicitly discusses overfitting and walk-forward optimization. Do not claim competitors lack research hygiene.
- Islam et al. (2023). [FinanceBench](https://arxiv.org/abs/2311.11944). Financial QA evaluation with evidence, not used as a benchmark in this release. Respect its data license before reuse.
- Chen et al. (2021). [FinQA](https://aclanthology.org/2021.emnlp-main.300/). Numerical reasoning with financial data. Not run in this release.
- Newcombe (1998). *Interval estimation for the difference between independent proportions: comparison of eleven methods*. Statistics in Medicine 17, 873–890. Hybrid score intervals.
- Kohavi, Tang, Xu (2020). [Trustworthy Online Controlled Experiments](https://doi.org/10.1017/9781108653985). Experiment design and decision quality.
- Statsig. [Managing sample ratio mismatch](https://docs.statsig.com/experiments/monitoring/srm). SRM diagnostics already exist in established platforms.
- GrowthBook. [Experimentation playbook](https://www.growthbook.io/insights/experimentation-playbook-better-decisions). Primary outcomes, guardrails and decision design already exist in established practice.
- Almgren and Chriss (2001). [Optimal execution of portfolio transactions](https://doi.org/10.21314/JOR.2001.041). Cost/risk tradeoff; the synthetic simulator is not a full Almgren–Chriss optimal-control implementation.
- HftBacktest. [Documentation](https://hftbacktest.readthedocs.io/en/latest/index.html). Realistic replay, queue and latency models; the prototype does not replicate those capabilities.
- [ABIDES simulation](https://github.com/abides-sim/abides). Reference for agent-based exchange simulation.
- [LOBSTER sample data](https://lobsterdata.com/info/DataSamples.php). Possible source for a properly licensed replay sample; confirm availability/rights before ingesting or redistributing.

## v0.4 differentiation update

These are demonstrable workflow properties, not claims of superiority over mature vendors: (1) constrained policy selection with an independent numerical reference; (2) explicit source-period-metric contracts and quarterly abstention; (3) pre-registered adjusted-estimator workflow and assignment diagnostics; (4) selection/test separation with completion uncertainty; (5) local data-quality journal and visible archive resets. Market references still require direct comparative benchmarking. See `RELEASE_V04.md` for exact tests and limitations.
