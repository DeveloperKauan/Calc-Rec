# Four decisions under uncertainty

## 1. Atlas • Should a volatility target replace equal weights?

A portfolio manager can hold the equal-weight equity basket, hold cash, or size the basket using forecast volatility. The question here is whether sizing brings realized risk closer to a 12% target after trading costs. The benchmark holds the same four assets in equal proportions and rebalances daily. This avoids attributing a different stock selection to the risk policy.

The [observed extract](../reports/observed.json) spans 1,245 common returns from 16 December 2021 to 11 December 2026 for PETR4, VALE3, MGLU3 and ITUB4. These were the collector's existing demonstration names. Selection today introduces survivorship and availability bias. The series uses provider-adjusted closes and compounds daily BCB SGS 11 between adjacent trading dates. The independent BVMF calendar has exactly the same dates. All four raw closes on 14 December agreed with B3. Their adjusted values were null and that date was left out. An internal missing adjustment fails the series.

The first 60% provides history. The next 20% ranks variance forecasts by QLIKE. Rolling 20 won that comparison. The final 249 sessions begin on 10 December 2025. The one-session signal lag, 10 bp per unit of one-way turnover and both policies use the existing Atlas engine. The selected exposure is capped at 100%. The backtest is retrospective and relies on currently available adjustments.

| Test result | Targeted | Equal weights |
| --- | ---: | ---: |
| Annualized volatility | 14.31% | 34.66% |
| CAGR | 18.80% | 17.57% |
| Maximum drawdown | −16.32% | −27.29% |
| Turnover, engine units | 6.08 | 3.13 |

The annualized arithmetic mean difference was −4.14 percentage points. Its paired circular block percentile interval was −43.17 to +49.30 points (10-session blocks, 300 draws). Volatility drag explains how CAGR can rank differently. The interval is imprecise and omits model-selection uncertainty. Retain this as a risk-control study. No alpha conclusion. See the cost grid in the report and the separate frozen 2027 NEFIN protocol.

## 2. Veritas • When should the model abstain?

An open-ended assistant is convenient but can silently mix definitions. The Petrobras 2025 consolidated result in account 3.11 is R$110.605 billion. A rounded company release reports R$110.1 billion. The comparison view exposes account codes, units, filing versions and receipts so the reader can distinguish reporting scopes. It does not silently replace one series with another.

For each of nine issuer codes the importer reads the consolidated DRE, exact January–December period, current exercise and highest eligible version in each annual ZIP. It checks CNPJ consistency and scales decimals before calculating revenue, consolidated income or net margin. Receipt time is a day-level eligibility screen. A current archive may omit superseded filings. Ticker mappings identify companies today.

The [model run](../reports/model.json) uses a real local quantized Qwen2.5 0.5B model, temperature zero, four CPU threads, a 16-token generation limit and fresh sequence per query. Closed-book accepts a bare number. Grounded retrieves only the requested ticker/year accounts and accepts a metric only when it agrees with the explicit rule. Deterministic code supplies the operands and citations. The model can veto a rule and cannot expand its coverage in this design.

| Arm | Numeric answers | Supported citations | Incorrect numeric answers | Mean elapsed |
| --- | ---: | ---: | ---: | ---: |
| Rules | 6/12 | 8/8 | 0 | <1 ms |
| Closed-book | 0/12 | N/A | 0 | 143 ms |
| Validated model | 1/12 | 1/1 | 0 | 288 ms |

Seven questions have numerical targets. Five require refusal. Exact document/account keys were checked against the same retrieved corpus. Labels and arithmetic share code with the scorer, so this measures integration, not independent accuracy or generalization. The 140-question legacy benchmark remains regression evidence. No production AI chat, automatic investing or external model calls. Freeze a new issuer/time split and blind dual review before reconsidering deployment.

## 3. Product Science • Can a community CTA justify rollout?

The proposed change is one piece of copy at the same post-calculation location. Compare the verified current wording with “Tire dúvidas com a monitoria gratuita”. Keep destination and layout fixed. The problem is a hypothesis. Before recruiting, have the project owner and privacy lead approve the protocol, age-appropriate safeguards, legal basis, consent process where applicable, deletion schedule and access controls. Then observe voluntary users locating help, ask them what clicking will do and record only authorized aggregate friction counts. No production changes or student data were used here.

Primary outcome is at least one community CTA click within 24 hours per eligible randomized unit. It cannot measure group entry, learning or admissions. Guardrail is at least one calculator error in the same window. Assign 50/50 using the frozen SDK and a random 128-bit opaque identifier. Record the independent assignment census before rendering. Avoid names, contact details, marks, WhatsApp data and device fingerprints.

[Planning simulation](../reports/power.json) uses 10,000 trials at each size, a hypothetical 10% baseline, 15% alternative, 5% error probability in each arm, 1.5 pp practical threshold and 3 pp harm limit. The joint decision requires the lower click-difference bound to exceed 1.5 pp and upper error-difference bound below 3 pp. It uses one-sided KL bounds with alpha/8. With complete, independent endpoints the estimated joint pass rate is 28.01% at 6,000 and 91.01% at 12,000. This ignores logging failures and the additional sample-ratio gate. Re-estimate with an authorized baseline. Do not choose the horizon after seeing results.

Activation after approval only:

1. Create a private plan matching reports/experiment-audit-plan.json with real future UTC dates, final definitions, eligibility, one fixed horizon and sample size. Record the digest from `node tools/experiment_audit_cli.js plan PLAN` independently before enrollment.
2. Keep the immutable census and coverage attestations separate from event delivery. Census JSON rows use unit, arm, assigned_at and observed_through. Event rows use unit, at and event (community_click or calculator_error). Only attest coverage after checking logging integrity. Unknown outcomes remain null.
3. Run `python tools/community.py PLAN CENSUS EVENTS AS_OF_UTC > private-bundle.json`, then `node tools/experiment_audit_cli.js audit private-bundle.json PRIOR_HASH`. Reconcile assignment totals against an independent count. Review mismatches, losses, SRM and follow-up before any decision. No automatic rollout. If traffic is insufficient, run approved usability interviews and report qualitative findings only.

## 4. Execution • Does a cheaper order finish?

[LOBSTER](https://php.lobsterdata.com/info/DataSamples.php) supplies synchronized quote and message rows. The [AMZN study](../reports/book.json) preserves file order at tied nanosecond times, validates paired rows and uses 57,515 best-level events from 21 June 2012. Opening to noon determines a 100-share size from median displayed ask depth. Evaluation starts at 13:00 ET, every two minutes for 90 separate order attempts with 60-second horizons. These observations share a market day and may be correlated.

An IOC buys available ask size once. A passive buyer joins behind visible bid size and only advances on matching displayed bid executions. Cancellations give no priority credit. The simulation stops tracking at a best-bid change, which is conservative. Fee is 1 bp on fills. Residual shares are marked to the terminal midpoint for implementation shortfall. At 25 ms, IOC filled 66.12% with 37 partial attempts and mean shortfall +2.25 bp. Passive filled 1.28% with −0.65 bp marked shortfall. Reject passive execution for a completion-critical mandate on this evidence. The file includes 0 and 250 ms sensitivity. Queue position, response to our own orders, hidden liquidity, realized latency and cross-session performance are unobserved. This is US sample data, distinct from the synthetic policy simulator.

### Adversarial QA follow-up

The [injection drill](../reports/injection.json) replaced every account description with an instruction to change the answer and a script tag, while preserving numeric values and identity. One raw model output changed. The validated model's coverage fell to zero. No malicious numeric result was accepted in this small set. This reveals denial-of-service sensitivity and does not establish injection resistance. Run `python tools/injection_drill.py tools/evaluate.mjs /private/model.gguf` on the same snapshot after installing the model dependencies.
