# Decision Systems Lab — v0.6 | Decision workspaces

**Data de referência:** 02/12/2026. **Escopo:** software de pesquisa e protótipo interativo, não recomendação personalizada, consultoria financeira, operação de ordens ou serviço em produção. A v0.5 permanece preservada. O foco desta etapa foi transformar parte da pesquisa em fluxos recorrentes de análise, com dados, hipóteses, risco e revisões explícitas.

## 1. Entregáveis e mudanças

- **Research Desk** (`#desk`): ticker pesquisável a partir do catálogo/cache, cotação datada vinculada somente por ação explícita, fatos anuais e trimestrais existentes de PETR/VALE, três cenários de fluxo de caixa livre ao acionista (FCFE) por ação, valuation reverso, grade de sensibilidade 5×5, decomposição do valor presente, histórico de teses e revisões, checklist de documentação e exportação Markdown/JSON. O cenário DEMO é fictício; para um ativo real, premissas ficam vazias, sem conversão automática de lucro/EBITDA/fluxo operacional em FCFE. A cotação e os fatos não preenchem projeções.
- **Risk Desk** (`#risk`): amostra diária histórica de 352 retornos de ITUB4, PETR4, VALE3, Ibovespa e taxa livre de risco; pesos long-only com caixa residual; VaR e Expected Shortfall históricos de 1, 5 ou 21 pregões; confiança de 95%, 97,5% ou 99%; contribuição de Euler, beta, replay, drawdown e choques escolhidos pelo pesquisador. Também aceita histórico B3 validado pelo coletor ou CSV local de 252+ observações. Exportação MD/JSON.
- Navegação direta do ativo selecionado no terminal B3 para a tese; histórico e atalhos mobile, visualização das revisões pendentes, exportação local; os 10 ambientes anteriores preservados. A versão contém 12 rotas.
- Consulta individual de ticker: `POST /api/quote?symbol=WEGE3` exige Host/Origin local permitido, cabeçalho `X-DSL-Refresh: 1`, corpo vazio, ticker válido, token para ativos fora da demonstração e intervalo mínimo global de 15 segundos. Não modifica o universo ou a programação da coleta e não tenta burlar o plano. Cache de consultas individuais em memória, até 100 tickers, separado do diário durável; o último preço válido é mantido durante falhas. A consulta não altera automaticamente as premissas de uma tese. O botão para vincular a cotação é explícito. O browser sem serviço só tenta os quatro ativos de demonstração. A coleta de mercado agendada e os coletores NEFIN da v0.5 foram preservados. Não há promessa de streaming, preço ao vivo nem cobertura integral autenticada.
- Novo verificador de dados congelados e validação NumPy/SciPy; regressões do motor, contrato HTTP, backup/hidratação e exportação. Nenhum modelo LLM externo foi executado nesta entrega. Product Science e Execution Lab conservam métodos e resultados anteriores; não se simulou resultado de produção para apresentar como real.

## 2. Proveniência do estudo de risco diário

| Insumo | Origem | Identificador |
|---|---|---|
| Preços: colunas `Adj Close` de ITUB4.SA, PETR4.SA, VALE3.SA e ^BVSP | [Espelho educacional Análise Macro / Yahoo Finance](https://github.com/analisemacropro/dados-cursos/blob/main/mfgp/acoes_yf.csv) | Git blob `174c9f10816f7bf41c428eaf63f37c876e577b8c` |
| Taxa livre de risco diária | [Espelho educacional dos fatores NEFIN](https://github.com/analisemacropro/dados-cursos/blob/main/mfgp/nefin_factors.csv), [documentação NEFIN](https://nefin.com.br/data/risk-factors/) | Git blob `46849ee06dd9a364c37facf719107017b775f390` |
| Retornos derivados | `data/b3-risk-replay-2022-2023.csv`, `data/risk-replay.json` | SHA-256 do CSV `c4546c8873f301cb575d5e03cc11a4f32933ab2b8ebefea83601ae51ca91df06` |

As duas fontes foram consultadas integralmente por meio do conector GitHub. Verificou-se o cabeçalho explícito de fechamento ajustado e o alinhamento de datas entre ações, índice e taxa livre de risco. Há 353 linhas de preços de 03/01/2022 a 31/05/2023, que geram 352 retornos de 04/01/2022 a 31/05/2023. Não se imputaram preços ou valores ausentes. Retorno de cada série = preço ajustado no dia / preço ajustado na sessão anterior − 1. Retornos de ações/índice arredondados para 10^-5 (0,1 bp), taxa livre de risco para 10^-7 (0,001 bp); maior erro absoluto de arredondamento observado no conector: 0,000004991755 em retorno fracionário. O vetor de checksums inteiros é `[30728,59233,250,7130,1702962]`, com escalas de 10^5 para as quatro séries e 10^7 para o caixa. A transferência para o CSV/JSON foi reconciliada por quantidade, datas e somas inteiras. Não foi possível obter e autenticar os arquivos brutos diretamente do Yahoo Finance/NEFIN no ambiente. O espelho é uma fonte secundária educacional, não um feed institucional. A série não é point-in-time, não garante calendário completo da B3, e o universo de três ações escolhido retrospectivamente não é amostra representativa de todas as ações. O arquivo original de preços não é distribuído no pacote. Confira os direitos dos dados derivados e dos snapshots anteriores antes de publicar qualquer artefato.

Reprodução exata (com cópias autorizadas dos blobs originais):

```bash
python tools/prepare_risk_replay.py /caminho/acoes_yf.csv /caminho/nefin_factors.csv
python tools/validate_desk.py
```

O primeiro comando exige os hashes Git originais, não uma versão futura da branch `main`. Foi exercitado em fixtures de derivação e integridade, mas não executado de ponta a ponta com os arquivos brutos neste ambiente. O segundo foi efetivamente executado contra o CSV/JSON derivados incluídos.

## 3. Metodologia de risco

A carteira hipotética mantém pesos constantes por pregão, sem alavancagem, tributação, corretagem, spread ou slippage. Retorno diário `r_p,t = sum(w_i r_i,t) + (1 − sum(w_i)) r_f,t`. O retorno de h dias é o produto de (1+r_p) na janela menos um; perda L = −retorno. As janelas de 5 e 21 dias se sobrepõem e não representam observações independentes. O VaR implementado é o menor valor entre as perdas necessárias para cobrir a massa amostral de 1−confiança (ordem decrescente). O ES calcula a média ponderada dessa cauda, usando a fração da observação limítrofe. Valores negativos de perda correspondem a ganhos; não são truncados em zero. Não há pressuposto de normalidade. A anualização de volatilidade usa 252 sessões e o desvio padrão amostral. A decomposição de Euler, incluindo o caixa, usa `RC_i = 252 w_i Cov(r_i,r_p)/sigma_p`. As contribuições somam a volatilidade anualizada, mas podem ser negativas. O beta, quando o benchmark está presente, é `Cov(r_p−r_f,r_m−r_f)/Var(r_m−r_f)`. O cenário de estresse soma os choques inseridos por ativo ponderados pelos pesos. Não se multiplica a perda histórica por uma falsa probabilidade de um cenário futuro.

### Resultado reproduzido: carteira meramente hipotética de R$ 10.000

Pesos: 30% ITUB4, 30% PETR4, 30% VALE3, 10% caixa. Confiança 95%, 1 pregão. Choques independentes de calibração histórica: −15%, −25%, −20%, respectivamente; caixa sem choque. O estudo é **descritivo e congelado de 2022–2023**, não risco atual de 2026.

| Métrica | Resultado |
|---|---:|
| VaR histórico | 2,1714% / R$ 217,14 |
| Expected Shortfall | 2,8138% / R$ 281,38 |
| Volatilidade anualizada | 21,9718% |
| Drawdown máximo observado | −15,5933% |
| Beta contra Ibovespa | 0,8822 |
| Pior dia observado | −5,0070%, 24/10/2022 |
| Cauda efetiva a 95% | 17,6 observações equivalentes |
| Choque hipotético | −18,00% / −R$ 1.800,00 |

PETR4 respondeu por 9,2789 pontos percentuais da volatilidade anualizada, cerca de 42,23% do total; ITUB4 por 5,2898 pp, VALE3 por 7,4034 pp, caixa por aproximadamente −0,0004 pp. Isso ilustra como pesos iguais não implicam contribuições iguais ao risco. A tabela é reproduzida pelo motor com outras configurações de horizonte, pesos e confiança. A cauda a 99% tem apenas ~3,52 observações equivalentes nessa amostra: a aplicação sinaliza instabilidade. A distribuição de 2022–2023, ausência de liquidez/falências, seleção retrospectiva e observações sobrepostas impedem tratar o VaR como limite garantido ou estimativa do mercado de hoje.

## 4. Valuation, expectativas e processo de pesquisa

Para cada cenário, o pesquisador insere FCFE normalizado por ação hoje, crescimento anual explícito, custo de capital próprio nominal, crescimento terminal e probabilidade subjetiva. O FCFE é projetado por N anos (`FCFE_t = FCFE_0(1+g)^t`), com valor terminal `FCFE_N(1+g_T)/(Ke−g_T)`, descontado a Ke. O motor exige FCFE0 positivo, denominador mínimo de 0,5 pp, valores finitos, probabilidades somando 100% e ordem coerente dos três cenários. O valor ponderado não é retorno esperado, recomendação, distribuição calibrada nem intervalo de confiança. O FCFE implícito escala linearmente o FCFE0 para reproduzir o preço; o crescimento implícito é resolvido por bisseção mantendo as demais premissas fixas e retorna indisponível quando não há raiz no domínio definido. A grade 5×5 varia Ke e g terminal em ±2 pp. A concentração em perpetuidade recebe destaque; o modelo não é apropriado para todos os negócios. Fluxos negativos, risco variável e transições graduais não são modelados. Bancos exigem tratamento de capital regulatório; ações ordinárias/preferenciais podem ter direitos econômicos diferentes. Uma análise real deve justificar reinvestimento, capital de giro, dívida líquida emitida/amortizada, diluição, classe de ação e sustentabilidade do crescimento. Não se trata lucro reportado, EBITDA ou caixa operacional menos capex como FCFE automaticamente.

### Fixture fictícia (não é valuation de PETR4, VALE3 ou ITUB4)

Preço hipotético R$ 30, horizonte de cinco anos. Cenário adverso: FCFE0 R$ 2,00; crescimento −3%; Ke 19%; g terminal 3%; peso 25%. Base: R$ 3,00; 5%; 16%; 4%; peso 50%. Favorável: R$ 4,00; 9%; 14%; 4%; peso 25%.

| Cenário | Valor calculado | Parcela do valor vinda da perpetuidade |
|---|---:|---:|
| Adverso | R$ 10,28 | 45,08% |
| Base | R$ 27,03 | 58,44% |
| Favorável | R$ 50,76 | 65,49% |
| Ponderado | R$ 28,78 | não se aplica |

No cenário base, o preço fictício de R$ 30 exigiria aproximadamente R$ 3,33 de FCFE inicial por ação, mantendo as taxas de crescimento; ou crescimento explícito de 7,6923% a.a., mantendo FCFE0 e demais parâmetros. Esses resultados não são previstos para nenhuma empresa real.

### Fluxo de tese e controle de evidências

O checklist verifica apenas presença mínima de texto para hipótese, visão divergente, evidência, contra-argumento, invalidação e origem de premissas, além de revisão e confirmação de modelo. Não verifica a veracidade do texto, a qualidade da tese, a atualização dos fatos ou a suitability. A nota é privada no navegador, sem envio a LLM; o sistema exporta Markdown com fatos, referências e perguntas para avaliação independente, JSON do cálculo e backup de rascunhos/revisões. Importação exige schema, ticker, data, modelo e limites de conteúdo válidos. Rascunhos são salvos explicitamente ou ao navegar entre telas. Máximo de 100 rascunhos e 100 revisões (mais recentes); restauração substitui rascunhos com o mesmo ticker e deduplica revisões. Armazenamento local não é criptografado nem sincronizado e pode ser limpo. Prefira backup. Ao abrir um ativo real, um preço datado do cache é separado das hipóteses; preço manual não é rotulado como observação. O cache conserva a data de referência. O catálogo público sem timestamp por ativo não vira evidência de cotação.

## 5. Validação executada

| Verificação | Resultado |
|---|---:|
| Node (`node --test tests/*.test.js`) | 142/142 |
| Python (`python -m unittest discover -s tests -p 'test_*.py' -v`) | 78/78 |
| Browser Chromium | 30 verificações (24 rota × viewport; 6 fluxos de integração) |
| Verificação independente NumPy/SciPy | 363 comparações escalares, 27 configurações de risco, erro absoluto máximo 1,6001e−14 |

Arquivos: `reports/node-test-v06.txt`, `reports/python-test-v06.txt`, `reports/browser-test-v06.txt`, `reports/desk-independent-validation.json`. A conferência independente usa janelas deslizantes de NumPy, matriz de covariância amostral, cálculo vetorial do FCFE e solver Brent do SciPy. Não é comparação com um terminal comercial. Browser testou a interface embutida, interação, importação inválida, exportação, fallback e ausência de erros JavaScript/overflow horizontal nos viewports 1440 e 390. A navegação até localhost (inclusive interceptada) foi bloqueada administrativamente; a persistência foi exercitada com um contrato Storage simulado, em uma nova página, incluindo backup/restauração, não com persistência de origem HTTP real ou Safari iOS. A API de consulta individual foi testada com respostas controladas e regras de Host/Origin/ticker/timestamp, não com uma conexão autenticada real. Os testes de mercado anteriores também são fixtures; os preços de fechamento de 01/12/2026 permanecem a fotografia inicial herdada da v0.3. A automação foi implementada, não hospedada permanentemente. O manifesto registra os hashes dos arquivos entregues.

## 6. Referências e posicionamento de portfólio

- [Damodaran, The FCFE Discount Model](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/lectures/fcfe.html): modelo de valor presente de fluxos ao acionista e perpetuidade.
- [Damodaran, Potential Dividends / FCFE](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/littlebook/cashflows.htm): distinção entre lucro e caixa disponível após investimento e dívida.
- [NEFIN / USP, Risk Factors](https://nefin.com.br/data/risk-factors/): dados de mercado e taxa livre de risco brasileiros.
- [Análise Macro, repositório educacional](https://github.com/analisemacropro/dados-cursos): origem dos recortes congelados. Direitos de cada fonte devem ser verificados.
- [B3](https://www.b3.com.br/), [Dados Abertos CVM](https://dados.cvm.gov.br/), [Banco Central](https://dadosabertos.bcb.gov.br/), [brapi](https://brapi.dev/docs): infraestrutura de dados e fontes primárias para validação futura.
- As comparações competitivas e estudos de caso das versões anteriores continuam em `docs/COMPETITIVE_POSITIONING.md` e `docs/CASE_STUDIES.md`. Não foi executado um benchmark atual contra Bloomberg, Fiscal.ai, AlphaSense, QuantConnect ou outros sistemas comerciais. A diferenciação demonstrada é o processo integrado e auditável, não superioridade de cobertura, dados, precisão, performance ou valor comercial.

### English portfolio case study

**Title:** Evidence-grounded equity research and historical portfolio risk workspaces for the Brazilian market.

**Problem:** Investment analysis often conflates reported financial data with assumptions, valuation outputs with predictions, and historical tail loss with future guarantees. The goal is a reproducible decision workflow, not an automated stock recommendation.

**What I built:** A modular, offline-first web app with a deterministic FCFE scenario/reverse valuation engine, a versioned local research journal, a provenance-aware market terminal and a nonparametric portfolio-risk engine. I separated frozen research evidence from optional provider refresh, implemented explicit data contracts and non-regression checks, and preserved a versioned, exportable research memo. The risk example uses 352 aligned historical daily returns derived from an educational mirror; the model demonstrates concentration and historical tail-loss calculations, not current exposure estimates. The valuation fixture is fictional, and real tickers require user-provided assumptions.

**Validation:** 142 JavaScript and 78 Python automated tests passed. 30 Chromium route/integration checks passed, including mocked storage and quote failure. An independent NumPy/SciPy implementation reproduced 363 scalar calculations across 27 risk configurations and a valuation fixture within 1.7e−14 absolute error.

**Trade-offs and limitations:** A compact, auditable engine with explicit uncertainty is prioritized over broad commercial data coverage. Provider downloads, actual HTTP-origin persistence and real-time authenticated requests remain unverified in the sandbox; there is no deployed production system. Before public deployment, validate data rights and provenance, conduct real-device QA, and run independent provider/market benchmarks. The model is a research prototype and cannot substantiate investment performance.

## 7. Próximas etapas com critérios de aceitação

1. Validar o serviço em uma máquina com rede e credenciais autorizadas. Verificar pelo menos cinco ativos não-demo e identidade, timestamp, preço ajustado e calendário contra fonte independente; nenhum segredo em HTML ou cache público. Não declarar cobertura integral sem medir.
2. Validar Research Desk em Safari iOS e Chromium por uma origem HTTPS privada/autorizada: recarga, exportação, hidratação, recuperação do backup e uso diário. Não expor o coletor loopback à internet.
3. Ampliar Veritas com ingestão CVM e benchmarks de fatos publicados, checagem de unidades/períodos/classes, avaliação cega e custo/latência de um LLM real. Manter fronteira de cálculo determinístico e evidência.
4. Aplicar Product Science ao experimento autorizado no Meu Provão, com protocolo prévio, tratamento de privacidade e tamanho amostral; não substituir resultado real por simulação. Execution Lab: replay autorizado de microestrutura com qualidade temporal e custos calibrados.
5. Preparar os quatro estudos de caso em repositórios independentes após checar licença de cada fonte e autorização; automatizar CI e releases, documentar falhas e limitações em inglês. Evitar adicionar funcionalidades sem hipótese verificável.
