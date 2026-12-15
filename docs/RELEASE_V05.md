# Decision Systems Lab — v0.5 | Empirical research release

**Data da pesquisa:** 02/12/2026. **Escopo:** protótipo de pesquisa, não serviço em produção, recomendação de investimento ou sistema de execução de ordens. A v0.4 foi preservada em outra pasta. Esta entrega é uma evolução dos quatro projetos, com ênfase na evidência empírica do Atlas Quant. Veritas, Product Science, Experiment Studio e Execution Lab permanecem com os métodos e dados da v0.4; não há novos experimentos de produção ou LLM executado.

## 1. Entregáveis

- Dez telas integradas, funcionando offline: Overview, B3 Market, Atlas, Portfolio Studio, Brazil Evidence, NEFIN Market Lab, Veritas, Product Science, Experiment Studio e Execution Lab.
- Brazil Evidence: série anual observada de índices B3 e CDI, pesos fixos configuráveis, rebalanceamento, custos, risco nos fechamentos anuais, correlação e exportação.
- NEFIN Market Lab: dados mensais derivados de uma série real de fatores diários, quatro estimadores de risco, seleção temporal, quatro políticas long-only, custos, giro, drawdown mensal, bootstrap e sensibilidade de parâmetros.
- Factor Intelligence: fotografia publicada pelo NEFIN, estatísticas diárias reais em quatro janelas, inferência HAC e Holm, importação de CSV mensal e análise mensal apenas quando há uma base válida.
- Coleta oficial NEFIN diária/mensal independente da brapi. Conservação do último cache válido, SHA-256, bloqueio de regressão de cobertura, checagem de revisões e atualização automática a cada 24 horas por padrão.
- Correção de `.dockerignore` para incluir os novos coletores. Docker, CI, configuração e documentação atualizados. Não foi realizado deploy ou build Docker real.
- Testes novos para integridade, limites, ausência de antecipação, comparação de validação, custo/giro, bootstrap, dados defeituosos, retenção de cache e serviço HTTP. Referência independente NumPy.

## 2. Dados e rastreabilidade

| Arquivo | Período / cobertura | Origem e observações |
|---|---|---|
| `brazil-annual-2010-2025.csv` | 16 fechamentos de cada índice; 15 retornos anuais | B3 (IBOV, IFIX, IBrX 50), CDI anual bruto arredondado de fonte secundária PiOne. Não é base diária. |
| `brazil-evidence.json` | índices e fotografia NEFIN de 08/09/2026 | Consultas públicas, transcrição de dados publicados. As duas convenções de ponderação de fatores são identificadas. |
| `nefin-market-monthly-2001-2026.csv` e `.json` | 308 meses: jan/2001 a ago/2026 | Derivado do espelho educacional `analisemacropro/dados-cursos`, arquivo `mfgp/nefin_factors.csv`, com 6.367 linhas diárias na origem (02/01/2001 a 08/09/2026). Exclui 5 dias de setembro; 6.362 dias agregados. |
| `nefin-factor-daily-study.json` | 6.362 linhas incluídas; 3 regimes + total | Estatísticas calculadas a partir do mesmo blob; sem redistribuição das linhas diárias brutas. |
| `b3-seed.json` e CSVs da v0.3 | fechamento 01/12/2026, catálogo parcial consultado 02/12/2026 | 9 cotações e 45 registros de catálogo preservados. Não é feed ao vivo, nem universo histórico completo. |

Blob Git da série espelhada: `46849ee06dd9a364c37facf719107017b775f390`. O arquivo público foi consultado integralmente pelo conector GitHub, com checagem de schema, datas únicas e crescentes, valores finitos, cobertura e maior distância entre datas (5 dias). O retorno mensal de mercado foi calculado como produto de `1 + Rm_minus_Rf + Risk_Free` menos 1; a taxa livre de risco mensal foi calculada como produto de `1 + Risk_Free` menos 1. Os 308 pares de retornos foram transferidos em inteiros de escala 10^8, reconciliados por contagem e checksum ponderado (736544070, módulo 1000000007). Arredondamento de fração mensal a 8 casas decimais. SHA-256 do CSV resultante: `640b0c0c0fc0055ffcd492afe7a625dd6dd6cab08e685e4c2ddf8606ac24168f`.

A origem NEFIN foi identificada no espelho; os dados brutos não puderam ser autenticados independentemente contra o CSV oficial neste ambiente. Não há certificação point-in-time, licença de redistribuição integral, calendário completo de pregões ou histórico de revisões. Não se deve usar esta amostra para afirmar desempenho comercial. O pacote inclui somente dados derivados e pequenos snapshots públicos. Antes de publicar o repositório ou redistribuir quaisquer dados, confira termos das fontes.

O script `tools/nefin_market.py --verify-file CAMINHO.csv` verifica o SHA Git de um arquivo bruto fornecido e exige reprodução exata dos retornos mensais. `--verify-download` tenta o download do caminho público e exige o mesmo hash; não atualiza silenciosamente a base congelada se o blob mudou. `tools/factor_study.py --file CAMINHO.csv` reproduz as estatísticas dos fatores a partir do mesmo arquivo. Os downloads diretos falharam por indisponibilidade de rede no ambiente de execução. Esses dois comandos com o bruto exato não foram executados até o fim. A transferência dos resultados derivados e sua utilização foram reconciliadas e validadas.

## 3. Estudo anual B3

Começa após o fechamento de 2010 e termina em 2025, excluindo 2026 ainda incompleto. Índices são comparações de níveis, não preços de fundos disponíveis para execução. O CDI bruto é arredondado a duas casas percentuais na fonte secundária, podendo divergir marginalmente de outras publicações. Sem inflação, impostos, taxas de administração ou tracking error. O drawdown e o desvio-padrão só refletem observações anuais. Pesos padrão: 50% IBOV, 25% IFIX, 25% CDI, custo linear de 10 bps sobre metade da soma das mudanças absolutas de peso após drift. Compra inicial sem custo neste estudo específico; isso difere do protocolo mensal, que inclui entrada. Rebalanceamentos ocorrem no início de cada ano. Resultados descritivos, não teste de uma estratégia pré-registrada.

| Série | CAGR | Patrimônio final (R$ 10.000) |
|---|---:|---:|
| CDI | 9,69% | 40.055,91 |
| IFIX | 9,26% | 37.753,10 |
| Carteira fixa | 8,01% | 31.758,08 |
| IBrX 50 | 7,10% | 27.989,36 |
| Ibovespa | 5,79% | 23.248,80 |

## 4. NEFIN Market Lab: desenho da pesquisa

### 4.1 Protocolo

Mercado proxy NEFIN, não Ibovespa, ação individual ou produto investível. Taxa livre de risco da mesma fonte, não substituição por CDI. O mercado diário total é reconstruído por Rm−Rf + Rf e composto por mês. A análise usa o excesso mensal entre as duas séries; quadrado do excesso é proxy ruidoso da variância realizada, não variância intradiária. A previsão usa o histórico até t−2 para a decisão do mês t (uma defasagem mensal adicional, conservadora em relação à disponibilidade). O valor inicial da EWMA é a média dos quadrados dos primeiros 24 meses. Não há alavancagem nem venda a descoberto.

| Partição | Datas | Meses |
|---|---|---:|
| Histórico inicial | 2001-01 a 2016-04 | 184 |
| Validação de previsão | 2016-05 a 2021-06 | 62 |
| Teste temporal | 2021-07 a 2026-08 | 62 |

Estimadores: RMS12 e RMS24 (média dos quadrados de excesso), EWMA85, EWMA94. Piso de variância 1e-8. Critério: menor média QLIKE = log(v_hat) + excesso²/v_hat na validação. O modelo selecionado é RMS24, QLIKE −4,13760442; EWMA94 −4,13447028; EWMA85 −3,85876090; RMS12 −2,88130509. A diferença entre os primeiros modelos é pequena. Nenhum resultado do teste é usado na seleção computacional. A divisão é retrospectiva: não há pré-registro independente e o histórico já existe; não alegar evidência prospectiva intocada.

O peso de mercado é min(1, alvo_anual / sqrt(12*v_hat)), com o saldo na taxa livre de risco. Alvo inicial 12% a.a. Comparam-se mercado 100%, 60/40 fixo e caixa 100%. Todos começam em caixa, custo unilateral de 10 bps sobre |peso alvo − peso anterior após drift|, inclusive compra inicial. Custo aproximado linear, sem spread, impacto, tracking error ou impostos. Retorno líquido por mês = (1−custo)*(1+retorno bruto)−1. O alvo refere-se à previsão de volatilidade de excesso; volatilidade reportada é de retorno total mensal ×sqrt(12), o que não é a mesma grandeza. Sharpe é média do excesso líquido sobre o caixa dividida por desvio-padrão amostral do excesso ×sqrt(12); indefinido para caixa.

### 4.2 Resultados observados

| Política | CAGR | Volatilidade anualizada | Drawdown nos fechamentos mensais | Sharpe | Patrimônio final |
|---|---:|---:|---:|---:|---:|
| Controle de risco | 10,30% | 11,17% | 7,68% | -0,105 | R$ 16.594,03 |
| Mercado integral | 6,14% | 16,74% | 22,81% | -0,257 | R$ 13.604,42 |
| 60/40 | 8,88% | 10,12% | 10,90% | -0,258 | R$ 15.520,96 |
| Taxa livre de risco | 12,24% | 0,68% | 0,00% | indefinido | R$ 18.161,64 |

Controle de risco: 66,19% de exposição média, 35,68% de giro unilateral anualizado. A redução da perda observada nos fechamentos mensais em relação ao mercado foi substancial; a estratégia não superou a taxa livre de risco e o Sharpe de excesso foi negativo. Não há recomendação. Os 62 meses formam uma amostra limitada e atravessam regimes específicos.

Diferença média anualizada (não CAGR ou alfa) controle menos mercado = 3,10 pp a.a.; intervalo bootstrap circular percentil 95%, 2.000 replicações, blocos de seis meses, semente 812: −0,80 a +7,88 pp. A dependência temporal e instabilidade de regimes limitam a interpretação. Grade 4×4: metas 8%, 12%, 16%, 20%; custos 0, 10, 30, 60 bps. É uma análise exploratória da mesma janela; escolher a melhor combinação após vê-la invalida seu uso como teste final independente.

## 5. Fatores: inferência e robustez

A fotografia de retornos anualizados publicada pelo NEFIN até 08/09/2026 distingue value weighted e equally weighted. Exemplo: momento em um ano −12,91% na versão value weighted e +11,12% na equally weighted. Essas estatísticas publicadas não são confundidas com as médias aritméticas calculadas abaixo. Não se compõe o spread long-short como se fosse patrimônio de um fundo long-only.

Para o espelho diário, use média aritmética diária ×252, desvio-padrão amostral ×sqrt(252), Newey-West Bartlett com cinco defasagens e IC normal marginal de 95%. Testes bilaterais de média zero para cinco prêmios, Holm ajustado dentro de cada janela. Taxa livre de risco não faz parte da família de hipóteses. Períodos retrospectivos: amostra completa 6.362; 2001–2010 2.476; 2011–2019 2.225; 2020–ago/2026 1.661. A correção não abrange a exploração conjunta de múltiplas janelas.

| Fator | Média a.a. | IC HAC marginal 95% | p ajustado Holm |
|---|---:|---:|---:|
| MKT | 3,95% | -4,94%; 12,84% | 1,000 |
| SMB | -0,72% | -7,37%; 5,92% | 1,000 |
| HML | 5,46% | -2,59%; 13,51% | 0,734 |
| WML | 10,83% | 2,02%; 19,64% | 0,080 |
| IML | 0,13% | -6,50%; 6,75% | 1,000 |

Nenhum prêmio rejeita média zero a 5% após Holm na amostra completa. WML teria p marginal aproximado 0,016. Esse resultado ilustra a diferença entre significância nominal e múltiplas tentativas. Diferenças por regime são descritivas, não testes de quebra estrutural. A interface exibe também o valor da taxa livre de risco, sem hipótese de média zero.

O CSV mensal oficial do NEFIN segue uma metodologia própria; a análise mensal só roda quando se importa uma série genuína ou o serviço coleta uma base validada. Não foram fabricados prêmios mensais a partir de composições diárias de spreads. O importador verifica unidade, cabeçalhos, continuidade, datas e tamanho de amostra; origem de arquivo local permanece não verificada. Essa coleta ainda não foi validada contra uma resposta HTTP real neste ambiente.

## 6. Engenharia e automação

Executar `python tools/serve_market.py --open` em Python 3.11+ (Windows pode precisar de tzdata). A página abre no navegador, porta 8000, loopback. O serviço coleta cotações/catálogo B3 conforme janelas configuradas na v0.4, tenta históricos ajustados, e agora inicia dois coletores independentes NEFIN:

- `/api/factors`: arquivo mensal value weighted; cache `factor-cache.json`.
- `/api/nefin-market`: série diária oficial agregada em meses completos; cache `nefin-market-cache.json`.

`B3_FACTOR_HOURS=24` (entre 6 e 168). Validação antes de promover, hash do bruto e dos dados normalizados, última tentativa e erro, contagem de revisões em meses sobrepostos. A série diária live não substitui a base congelada se começa após jan/2001 ou termina antes ago/2026; meses de borda truncados e mês em andamento são excluídos. A validação não detecta todo pregão ausente, portanto não é certificação de completude de calendário. O navegador consulta automaticamente o serviço quando a rota está visível; por padrão mantém o experimento congelado reproduzível. Selecione "Usar base oficial coletada" para recalcular a pesquisa a partir da coleta nova. Um erro conserva a base válida; sem internet, o snapshot continua utilizável.

O Dockerfile e `.dockerignore` incluem os novos coletores, dados necessários e configuração de volume. Serviço privado, não publicar porta em interface pública. Sem servidor permanente, a automação só ocorre enquanto o processo local/contêiner estiver ativo e conectado. Para publicação futura, há necessidade de autenticação, política de acesso, termos de dados, rate limits, observabilidade, orçamento e testes de deploy; não abrir acesso público à infraestrutura privada atual.

## 7. Verificações realmente executadas

- 118 testes Node aprovados (`reports/engine-test-v05.txt`).
- 71 testes Python aprovados (`reports/python-test-v05.txt`). Total: 189.
- 20 verificações de telas (10 × desktop 1440 e mobile 390) e quatro integrações/fallback, sem erro JavaScript ou overflow horizontal de página (`reports/browser-test-v05.txt`). Inclui interações com parâmetros, CSV inválido e preservação de dados. Tabelas extensas têm rolagem interna.
- Referência NumPy independente: 60 comparações de métricas, previsões, pesos e retornos da base derivada mensal e dos níveis anuais; erro máximo absoluto 1,7764e-15 (`reports/nefin-independent-validation.json`). Não é auditoria independente dos valores brutos de origem.
- Checagem do método HAC contra Statsmodels em fixture simulado; correção de Holm calculada com `math.erfc` a partir dos momentos estimados no espelho. Reprodução integral do estudo diário via CSV bruto ainda pendente.
- Tentativas de conexão NEFIN registradas (`reports/nefin-live-attempt-v05.txt`, `reports/nefin-market-live-attempt-v05.txt`): indisponibilidade de rede, sem inventar dados nem declarar integração ao vivo bem-sucedida.
- Testes de desktop e celular renderizados com Chromium/Playwright; screenshots do NEFIN e Brazil Evidence incluídos. Docker não executado. CI atualizado mas não executado em runner GitHub remoto. Relatórios da v0.4 conservados no pacote como evidência histórica, não testes novos nesta versão.

Reproduzir localmente:

```bash
python -m pip install -r requirements-research.txt
python tools/build.py
node --test tests/*.test.js
python -m unittest discover -s tests -p 'test_*.py' -v
python tools/validate_nefin.py
python -m pip install -r requirements-browser.txt
playwright install chromium
python tests/browser_test.py
```

O HTML não requer essas dependências para uso offline. Os scripts analíticos e de testes precisam de Node, Python e dependências conforme os manifests. Os coletores operam por biblioteca padrão, salvo adaptador opcional Yahoo e tzdata em sistemas sem IANA. O serviço local não é obrigatório para usar a base congelada.

## 8. Próximas evidências necessárias (não executadas)

1. Confirmar download oficial do NEFIN e reproduzir as estatísticas no bruto, comparar versões e termos de uso. Obter universo histórico de ações e eventos corporativos autorizado com dados point-in-time, sem viés de sobrevivência. Construir validação rolling prospectiva, erro de previsão e comparação contra instrumentos efetivamente negociáveis.
2. Veritas: carregar DFP/ITR da CVM com metadados de revisão, auditar mapeamento por unidade/período e estabelecer benchmark de perguntas não usado para desenvolvimento. Executar um LLM real com avaliação de precisão, abstenção, custo e latência. O corpus atual continua com 27 fatos públicos da v0.4 e motor determinístico de perguntas.
3. Product Science: experimento pré-registrado e autorizado no Meu Provão, com instrumentação auditada, amostra suficiente, proteção dos dados, análise ITT, SRM, métricas primárias e guardrails. As pesquisas da v0.4 são sintéticas.
4. Execution Lab: dados de book/tape licenciados, replay com regras verificadas da bolsa e análise de slippage real. Os resultados continuam sintéticos; não executar ordens.
5. Deploy controlado, documentação em inglês, CI remoto, governança, testes de segurança e observabilidade. Não prometer atualização perpétua via chat.

## 9. Referências primárias e secundárias

- [B3 — Ibovespa, evolução anual](https://sistemaswebb3-listados.b3.com.br/indexStatisticsPage/variation/IBOVESPA?language=pt-br)
- [B3 — IFIX, evolução anual](https://sistemaswebb3-listados.b3.com.br/indexStatisticsPage/variation/IFIX?language=pt-br)
- [B3 — IBrX 50, evolução anual](https://sistemaswebb3-listados.b3.com.br/indexStatisticsPage/variation/IBXL?language=pt-br)
- [PiOne — CDI, fonte secundária](https://app.pione.com.br/indices/cdi)
- [NEFIN/USP — Risk factors](https://nefin.com.br/data/risk-factors/)
- [Análise Macro — repositório educacional de dados](https://github.com/analisemacropro/dados-cursos)
- [Arquivo espelhado NEFIN](https://github.com/analisemacropro/dados-cursos/blob/main/mfgp/nefin_factors.csv), consulte o hash para identificar a versão usada.
- [Brapi — documentação de históricos](https://brapi.dev/docs/acoes/historico)
- [Banco Central — SGS 11](https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic)
- Moreira & Muir (2017), [Volatility-Managed Portfolios](https://www.nber.org/papers/w22208).
- Patton (2011), Volatility forecast comparison using imperfect volatility proxies, *Journal of Econometrics*, 160(1), 246–256. [DOI](https://doi.org/10.1016/j.jeconom.2010.03.034).
- Newey & West (1987), A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix, *Econometrica*, 55(3), 703–708. [DOI](https://doi.org/10.2307/1913610).
- Holm (1979), A simple sequentially rejective multiple test procedure, *Scandinavian Journal of Statistics*, 6(2), 65–70. [JSTOR](https://www.jstor.org/stable/4615733).
- [The Probability of Backtest Overfitting](https://escholarship.org/uc/item/4w1110bb). Não foi calculada PBO neste release; referência para controle de sobreajuste futuro.

## 10. Portfolio case study (English)

**Question.** Can a conservative volatility-targeting policy improve the risk profile of a Brazilian market proxy after transaction costs, and does it beat the actual risk-free alternative?

**Method.** I derived a reproducible monthly market and cash dataset from a public educational mirror of Brazilian NEFIN daily factors. I excluded incomplete months, preserved source identity and designed chronological model selection using QLIKE. I compared four policies under a common cost model and a conservative signal lag, quantified a paired return-difference interval with a block bootstrap, and independently reproduced calculations in NumPy. I retained the frozen experiment separately from automated data ingestion to avoid silently changing the evidence.

**Result.** Over the retrospective 62-month test partition, volatility control had 7.68% month-end maximum drawdown compared with 22.81% for full market exposure. Its annualized compound return was 10.30%, below the 12.24% risk-free proxy; its excess-return Sharpe was negative. The bootstrap interval for average annualized differential against the market included zero. Daily momentum looked significant before multiple testing, but not after Holm adjustment. I reported these failures instead of tuning the strategy to beat the benchmark.

**Limits.** Revised mirror data are not point-in-time, market proxy is not an executable ETF, and the retrospective partition was not preregistered. The project demonstrates applied quantitative research, numerical validation, data provenance, fail-closed ingestion and product-oriented presentation, not a proven trading strategy.
