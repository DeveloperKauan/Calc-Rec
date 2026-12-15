# Release 0.11 • 15 December 2026

[Public terminal](https://decision-systems-lab.rayo-da-vila-5801.chatgpt.site) · [CI history](https://github.com/DeveloperKauan/Calc-Rec/actions/workflows/research-ci.yml) · [Runbook](../START_HERE.md) · [Studies](STUDIES.md)

## Verified

| Area | Evidence and decision |
| --- | --- |
| Build and deployment | [Manifest](../reports/deployment.json). All 37 application scripts in the HTTPS response matched the generated static build. Hosting may inject additional infrastructure markup. The local API, market cache, secrets and SQLite files are excluded. |
| Regression | [Local checks](../reports/verification.txt). 361 Node and 146 Python tests. Chromium, Firefox and WebKit each visited 12 routes at 320, 390 and 1440 px. Separate controlled secure-origin tests exercised CSP, comparison, pin persistence, export and opening a thesis. Actual Chromium loopback storage, backup, hydration and restore also passed. |
| Acquisition | [Collector](../reports/collector.json), [B3](../reports/reconciliation.json), [calendar](../reports/calendar.json), [NEFIN](../reports/official-nefin.json). The public quote fallback can be partial. A production browser check obtained two demo quotes and 2,317 catalog entries. Counts vary. Private collection returned four demo quotes and all four histories. |
| Disclosures | [Public extract](../data/public.json). Two independent downloads of five DFP archives and SGS yielded identical JSON on the release day. 45 issuer-years and 90 accounts. Source hashes and receipt dates are included. |
| Recovery | [SQLite restore](../reports/restore.json). Verified journal backup and two new collector instances. Binding stays on loopback outside the container. Origin, host, body and symbol checks protect privileged local actions. The service assumes one trusted local user. |
| Container | [Docker CI](https://github.com/DeveloperKauan/Calc-Rec/actions/runs/49558627025/job/152591889691). Built the image, served health from a read-only container, restarted it with the same named state volume and rechecked health. |
| Research | [Atlas](../reports/observed.json), [CPU](../reports/model.json), [injection](../reports/injection.json), [power](../reports/power.json), [independent audit](../reports/experiment-audit-independent.json), [execution](../reports/book.json). Reproduction commands are in the runbook. |

## Implemented, awaiting external observation

| Scope | Owner and verification |
| --- | --- |
| [Weekday refresh](../.github/workflows/daily.yml) | Repository owner. Check the first scheduled Actions run for a successful fast-forward of data/public.json. Manual workflow dispatch uses the same script. The website reads the JSON at startup and retains the bundled snapshot on failure. |
| Full calendar of collection | Operator. Keep the private collector online on a trusted host, monitor the readiness endpoint and retain daily backups. There is no public multi-user API or cloud custody of personal research. |
| 2027 protocol | Research owner. [Frozen registration as first published here](https://github.com/DeveloperKauan/Calc-Rec/blob/b63d6464172ee1bbe36e56e770503aabed49ba94/data/prospective-registration.json). Public version history on 15 December anchors the bytes from that day only. No retrospective certification of the embedded timestamp. |

## External gates

| Gate | Next evidence |
| --- | --- |
| Quant | The provider or data owner must supply licensed point-in-time membership, delisting history and corporate-action vintages. Current adjusted values are not independently reconstructed. Official NEFIN bytes end 8 September 2026, so November is unavailable. Keep the frozen protocol and observe months only when eligible. |
| Veritas | An independent reviewer must supply unseen questions, independent numerical references and source labels. The CPU comparison uses development examples. |
| Product | The project owner and privacy lead must approve discovery and instrumentation before any contact or logging. Then verify the baseline, traffic and independent assignment census. No production experiment or student data. |
| Execution | Obtain separate licensed sessions with message-level order identities and latency observations. Current evidence covers a single US day. No trading connection. |
| Device | A device tester must run the comparison, export, storage and navigation checks on physical iOS Safari. Automated WebKit is an approximation. |

## Sources and distribution

- [CVM DFP](https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp). The extracted filing database in data/public.json is offered under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Attribution to Comissão de Valores Mobiliários. Regeneration code in tools/public_data.py.
- [BCB SGS 11](https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic). Daily percentage divided by 100, compounded over calendar differences. This is a cash proxy.
- [B3 historical quotations](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/) and [brapi](https://brapi.dev/faq). Compare unadjusted closes separately. The public site queries demo endpoints directly and does not serve the downloaded private price database.
- [NEFIN](https://nefin.com.br/data/risk-factors/) and [LOBSTER samples](https://php.lobsterdata.com/info/DataSamples.php). Source archives are excluded. These are research demonstrations. The inherited seed and educational series retain their source references. No blanket commercial reuse license is asserted for third-party material or this repository.
- [Ledge](https://ledge.com.br/) informed the ticker-first workflow. The warm palette and compass follow the supplied design. No proprietary Ledge feed, authentication or branding is required.
