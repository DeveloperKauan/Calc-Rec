# Decision Systems Lab 0.9 — Evidence Integrity & Decision Reliability

**Data de corte: 2 de dezembro de 2026.** Evolucao da v0.8, mantendo os 12 ambientes e o protocolo prospectivo original. Prototipo de pesquisa, nao recomendacao de investimento ou sistema de producao.

## 1. Resumo executivo

Esta release privilegia conclusoes verificaveis, inclusive negativas, em lugar de adicionar dashboards. Tres entregas: replay historico com a mesma contabilidade do protocolo prospectivo, auditoria semantica das fontes arquivadas, e benchmark pareado de consultas financeiras entre as versoes 0.8 e 0.9. O novo motor Veritas conserva as 59 respostas validas do conjunto de regressao e elimina 41 respostas indevidas. O replay indica que a politica de controle de risco nao superou nem o caixa nem a carteira fixa 60/40 no retorno composto historico. A integridade local foi reforcada, mas nao substitui autenticidade externa ou certificacao temporal.

## 2. Quant: replay fiel ao protocolo congelado

Fonte: 308 meses derivados do espelho educacional dos fatores NEFIN, janeiro de 2001 a agosto de 2026. O arquivo oficial nao foi novamente obtido nesta sessao. O replay utiliza a serie normalizada congelada, nao um novo holdout. As 25 primeiras observacoes fornecem o historico inicial; os 283 retornos mensais resultantes cobrem fevereiro de 2003 a agosto de 2026.

O protocolo paper-rms24-v1 usa, no mes t, 24 retornos mensais excedentes observados ate t-2. A volatilidade prevista e raiz de 12 vezes a media dos quadrados desses retornos (com piso de variancia de 1e-8). A exposicao w e min(1, 0.12/volatilidade); sem alavancagem. Comparadores: mercado integral, 60% mercado / 40% caixa, e caixa. Cada mes e uma exposicao independente, iniciada e encerrada em caixa; cobra-se 10 pontos-base por lado. A contabilidade nao e equivalente a um portfolio continuamente carregado. Para retorno de mercado m, retorno do caixa r e custo unilateral c=0.001, o retorno liquido e:

```
(1 - c*w) * ((1-w)*(1+r) + w*(1+m)*(1-c)) - 1
```

Os resultados compostos, para R$ 10.000 iniciais hipoteticos, sao:

| Politica | Patrimonio final (R$) | CAGR | Volatilidade anualizada | Drawdown mensal |
|---|---:|---:|---:|---:|
| RMS24 | 108687,97 | 10,65% | 12,85% | -28,81% |
| Mercado integral | 131438,06 | 11,54% | 20,51% | -47,04% |
| 60/40 fixo | 144960,40 | 12,01% | 12,35% | -29,15% |
| Caixa | 123702,37 | 11,26% | 1,19% | 0,00% |

A volatilidade usa desvio-padrao amostral dos retornos mensais vezes raiz de 12. Drawdown e observado apenas no fechamento mensal. O replay nao inclui impostos, restricoes de negociacao, tracking error ou outros custos reais; proxies academicos nao sao instrumentos investiveis. A media da exposicao RMS24 foi 61,86%. Das 272 janelas sobrepostas de 12 meses, 139 foram positivas contra caixa e 133 negativas. A mediana da diferenca de retorno composto foi +0,56 ponto percentual; a pior foi -34,71 pontos percentuais (nov/2007 a out/2008). Contra mercado, 126/272 foram positivas; mediana -0,35 ponto percentual. As janelas sao dependentes: nao devem ser usadas como 272 observacoes independentes para inferencia. O arquivo inclui 22 anos civis completos (2004-2025) sem remover os periodos parciais da amostra principal.

Conclusao: a reducao do drawdown contra mercado nao demonstra superioridade economica. Nesta amostra, 60/40 ofereceu maior retorno e menor volatilidade que RMS24. Nao foram escolhidos novos hiperparametros depois de observar o replay. Os dados ja eram conhecidos, portanto nao ha alegacao de novo teste cego, alfa, ou rentabilidade futura.

Reproducao: `python tools/protocol_replay.py` gera `data/protocol-replay.json`; `python tools/validate_protocol_replay.py` confere 1.812 calculos de pesos, retornos, metricas e agregacoes com uma implementacao independente NumPy. Erro absoluto maximo 6,573e-14. O painel NEFIN exporta as 283 linhas e os resultados completos em JSON/CSV.

## 3. Integridade dos dados e protocolo prospectivo

Na v0.8, a verificacao do hash do bruto nao comprovava que os retornos mensais usados pelo protocolo derivavam daquele bruto. `tools/nefin_market.py` agora rele o CSV arquivado, valida o SHA-256, reconstroi a agregacao mensal, compara as linhas e o digest normalizado, cobertura, contagem de linhas e data de corte. Verifica a data de coleta e recusa dados posteriores a ela, arquivos simbolicos e alteracoes re-hashadas que nao reproduzam o arquivo original. A coleta atual exige o mes efetivo de retrieval para o gate prospectivo.

O novo `tools/audit_prospective.py` audita uma cadeia exportada, verifica correspondencia ao genesis distribuido, reproduz as fontes referenciadas por eventos LOCK, SETTLE e REVISION e compara, opcionalmente, checkpoints externos fornecidos pelo operador. O servico impede nova operacao automatica se a auditoria das fontes historicas falhar. `GET /api/prospective/audit` apresenta esse diagnostico. Testes adversariais incluem fonte ausente, fonte alterada, metadados inconsistentes e retornos mensais modificados com novo digest.

Estado real da auditoria: `REGISTRATION_ONLY`, um evento de registro, zero eventos de fonte, zero previsoes e zero resultados prospectivos. O motor `tools/prospective.py` e o registro distribuido `data/prospective-registration.json` permaneceram inalterados. Identificadores:

- Engine SHA-256: `5553bb12dd61f9c104cae0a3cbf95d5ac3d3c746fc899bb640147180f195c1e4`
- Head do registro: `ccadb89c7693070145bc2a32e5ab72831a7af68f3809570072903c9a59f3c4de`
- CSV derivado congelado SHA-256: `640b0c0c0fc0055ffcd492afe7a625dd6dd6cab08e685e4c2ddf8606ac24168f`
- Git blob do espelho de origem: `46849ee06dd9a364c37facf719107017b775f390`

A cadeia local permite detectar inconsistencias; nao comprova que seus timestamps foram publicados externamente, nao autentica o provedor e nao e inviolavel por um operador com controle de todos os arquivos. O checkpoint opcional compara um hash previamente retido, nao autentica sua origem. Ancoragem independente ainda e necessaria. Nenhuma previsao de 2027 pode ser reconstruida retroativamente. A pagina oficial do NEFIN informa dados ate 8 de setembro de 2026; o historico oficial completo ate novembro ainda nao esta disponivel nesta execucao.

## 4. Veritas: confiabilidade antes de abrangencia

`src/financial-language.js` implementa cobertura lexical conservadora. A pergunta explicita precisa identificar empresa, metrica e periodo suportados; qualificadores que alterem significado contabil, empresas adicionais, conversoes cambiais implicitas, aritmetica nao suportada e tokens desconhecidos levam a abstencao. Uma intencao tipada proposta por um modelo nao pode substituir a interpretacao explicita nem transformar uma pergunta ambigua em resposta. Corrigiu-se o contrato legado que aceitava uma proposta mesmo quando o texto era somente `test`.

Benchmark pareado: o mesmo conjunto de 140 casos de desenvolvimento foi executado no codigo real da v0.8 e da v0.9, com corpus identico. 59 consultas validas e 81 nao suportadas. Cada resposta valida e conferida quanto a valor, unidade e evidencias; nos casos invalidos, o comportamento esperado e a recusa.

| Resultado | 0.8 | 0.9 |
|---|---:|---:|
| Consultas validas corretas | 59/59 | 59/59 |
| Consultas nao suportadas recusadas | 40/81 | 81/81 |
| Respostas indevidas | 41/81 | 0/81 |
| Total correto | 99/140 | 140/140 |

O conjunto foi construido para testar as falhas identificadas; nao e uma amostra aleatoria, independente ou cega. A melhora demonstra regressao corrigida, nao generalizacao. Pode haver recusas de perguntas naturais validas fora da gramatica. Nenhum LLM foi chamado neste benchmark. Nao comparar estas metricas a produtos de IA sem protocolo comum.

Arquivos: `reports/veritas-benchmark-v09.json` (casos individuais, resultado de cada versao, hashes de corpus e codigo) e `data/veritas-benchmark-summary.json` (resumo para o painel). Hash do conjunto: `eb2849073ef51d3a29298eb33c68011d98d4965416ec5e650cee8fd201b7a9f1`. Para executar o motor atual: `node tools/veritas_benchmark_v09.js`. Para reproduzir o pareamento, descompacte a v0.8 separadamente e use `node tools/veritas_benchmark_v09.js --baseline /caminho/decision-systems-lab-v0.8`. A base antiga nao foi embutida no ZIP novo.

## 5. Verificacao de engenharia

- 339 testes JavaScript e 126 testes Python aprovados nesta sessao: 465 no total; incluem fixtures e regressao, nao 465 experimentos independentes.
- 42 verificacoes distintas de navegador: 24 rotas x tamanhos (12 rotas, dois viewports), seis integracoes com fixtures, doze checks dos paineis novos. Chromium desktop e mobile emulado; nao Safari/iOS.
- 1.812 comparacoes numericas independentes NumPy; tres endpoints HTTP reais em loopback (status, export e auditoria) com status 200 e conteudo consistente.
- Relatorios de teste em `reports/*v09*.txt`, verificacao numerica em `reports/protocol-replay-independent-validation.json`, auditoria em `reports/prospective-audit-v09.json`, screenshots `reports/v09-*.png`. Resultados de releases anteriores permanecem historicos, nao foram todos reexecutados individualmente.
- Manifesto SHA-256 lista arquivos distribuidos; o proprio manifesto nao e auto-hasheado. O ZIP foi verificado por CRC e pelos digests. Isso nao certifica autoria ou data externa.

## 6. Operacao e limites

Abra `index.html` para o modo offline. Execute `python tools/serve_market.py --open` para o servico local conectado, usando credenciais autorizadas conforme `.env.example`. Preserve os arquivos brutos e o diario SQLite em backups; exporte e ancore os hashes antes dos periodos pertinentes. Nao exponha o servico local publicamente sem autenticacao, TLS, revisao de seguranca e operacao apropriada. Veja START_HERE.md.

A tentativa direta de DNS para NEFIN e CVM falhou novamente. Nao houve ingestao de novos arquivos oficiais, novas cotacoes, previsao prospectiva, execucao de LLM real, experimento real de produto, negociacao, replay de book real, teste Docker ou deploy permanente. Product Science e Execution Lab preservam a implementacao anterior; os esforcos desta release foram concentrados em Quant e Veritas. Persistencia em origem HTTP no navegador nao foi novamente validada; os testes de integracao utilizam fixtures de armazenamento. Nenhum processo em background foi deixado ativo em nome do usuario. A automacao depende da execucao do servico em ambiente com conectividade e direitos de dados. Antes de publicar publicamente, valide direitos de redistribuicao de cada fonte.

## 7. English portfolio case study

**Evidence integrity for quantitative allocation and financial question answering.** Built an audit-oriented decision system around a fixed allocation policy and a conservative evidence-grounded financial query engine. Replayed the exact registered accounting over 283 Brazilian market-proxy months, independently verified 1,812 numerical quantities, and reported a negative economic result rather than tuning away underperformance. Implemented archive-to-derived-data verification and ledger source replay, preserving the prospective registration. Compared two actual engine versions over a curated 140-case regression set: eliminated 41 unsupported responses while retaining 59 correct supported responses. The evidence is retrospective and development-set only; no prospective performance, independent timestamp, live LLM benchmark, or production deployment is claimed. Next evidence gates: authorized primary data, prospective results, external blind questions, and real deployment validation.

## References and provenance

- NEFIN/USP, Risk Factors: https://nefin.com.br/data/risk-factors/
- Official file endpoint configured by the protocol: https://nefin.com.br/nefindata/risk-factors/nefin_factors.csv
- Educational mirror of the factors: https://github.com/analisemacropro/dados-cursos/blob/main/mfgp/nefin_factors.csv (blob identified above).
- CVM open data: https://dados.cvm.gov.br/
- Detailed prior methods and bibliography: `docs/METHODS.md`, `docs/RELEASE_V05.md`, `docs/RELEASE_V07.md`, `docs/RELEASE_V08.md`.
