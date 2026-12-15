# Decision Systems Lab v0.4 — relatório de execução

**Data:** 02/12/2026 · **Status:** protótipo de pesquisa funcional, não produção.  
**Escopo:** evolução incremental da v0.3, preservando os quatro produtos e a infraestrutura B3.  
**Artefatos:** HTML autocontido, código-fonte modular, relatórios JSON, testes, datasets sintéticos, fontes públicas curadas e configuração de serviço persistente.

## Resumo executivo

O objetivo da release não é afirmar superioridade comercial, mas aumentar a qualidade da evidência e da engenharia defendível em entrevistas. O código separa coleta, contratos, cálculos, apresentação e validação independente. A aplicação tem oito rotas: overview, B3 Market, Atlas, Portfolio, Veritas, Product, Experiment e Execution. Todo núcleo de pesquisa funciona offline. Resultados simulados e dados públicos observados continuam separados.

### B3 Market Intelligence

- Mantém 9 cotações de referência do fechamento de 01/12/2026 e a amostra parcial de 45 registros da listagem pública consultada em 02/12/2026. São os dados reais de partida da v0.3, não um novo feed certificado.
- Fontes: [brapi histórico](https://brapi.dev/docs/acoes/historico), [brapi listagem](https://brapi.dev/docs/acoes/list), [SGS 11](https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic). A documentação do histórico determina o uso de `adjustedClose`; os limites por plano podem mudar. [FAQ de janelas](https://brapi.dev/faq/quais-sao-os-timeframes-disponiveis) informa 3 meses no gratuito. A pesquisa exige 500 retornos comuns, portanto a janela grátis não entrega backtest longo imediatamente.
- `tools/market_data.py::extend_history`: só acumula séries com ticker, fonte e ajuste iguais; interseção de pelo menos 20 datas, calendário idêntico na sobreposição e razão novo/antigo constante dentro de tolerância relativa de 1e-6. A extensão reescala valores anteriores à âncora fresca, sem alterar seus retornos. Revisão incompatível ou sobreposição insuficiente reinicia explicitamente a janela; não inventa preços nem ajusta eventos corporativos por conta própria. Janela acumulada limitada a aproximadamente dez anos. Desative com `B3_ACCUMULATE_HISTORY=0`.
- `tools/market_journal.py`: SQLite WAL, snapshots comprimidos com SHA-256, retenção padrão de 64, recuperação de último registro íntegro. É diário local de coleta, não trilha inviolável nem certificação do provedor. A exportação JSON continua atômica. O diário é fonte de recuperação do serviço. Use um único processo escritor por diretório.
- `/api/health` verifica processo e estado do cache; não é prova de atualização de mercado. O terminal exibe progresso de histórico por ativo, motivos de reset e tentativas do diário.
- `tools/market_job.py`: coleta única para agendador, com diário e persistência, código de saída não zero em falha de dados. Não executar em paralelo com o serviço. `compose.yaml`: reinício, volume privado, acesso limitado ao loopback, execução não-root. Docker não instalado no ambiente, portanto build não validado. Não expor API a Internet aberta.
- A rede do runtime permaneceu sem resolução DNS para brapi, BCB e NEFIN. Consultas de histórico na web também não retornaram payload utilizável. Não foi carregado um histórico real longo nesta release. O fluxo de extensão e recuperação foi testado com fixtures controladas. Não reivindicar que a coleta live está validada.

### Atlas Portfolio Studio

**Hipótese:** minimizar volatilidade realizada em uma validação histórica sob mandato long-only, exposição integral aos ativos, teto por ativo e custo por giro. Benchmark: equal weight com a mesma frequência de rebalanceamento e os mesmos custos. Não selecionar pelo desempenho no teste.

**Configuração default:** 1.500 retornos sintéticos; janela 126 sessões; teto 40% por ativo no rebalanceamento; 10 bps por giro unilateral; shrinkage diagonal 30%; quatro políticas (equal weight, inverse volatility, minimum variance amostral, minimum variance com shrinkage fixo). Nenhum parâmetro escolhido depois de ver o teste desta demonstração. O holdout da base sintética é conhecido, logo não representa confirmação empírica intocada.

| Política | CAGR | Vol. anualizada | Drawdown máx. | Sharpe excedente | Giro |
|---|---:|---:|---:|---:|---:|
| Equal weight | 25,12% | 25,96% | -24,63% | 0,68 | 1,16x |
| Inverse volatility | 23,70% | 25,37% | -24,16% | 0,65 | 1,21x |
| Minimum variance (selecionada na validação) | 14,85% | 23,07% | -22,17% | 0,37 | 1,43x |
| Minimum variance / shrinkage | 16,03% | 23,11% | -22,13% | 0,41 | 1,47x |

**Interpretação:** a seleção reduziu volatilidade e drawdown na amostra simulada, porém também reduziu retorno e Sharpe. O diferencial aritmético anualizado foi -9,27 pp, IC bootstrap circular em blocos de 10 sessões (1.200 réplicas) de -18,48 pp a +1,36 pp. Não sustenta superioridade de retorno. O risco de cauda diário médio das 5% piores perdas foi 3,11% versus 3,54%. Após drift, o maior peso pode exceder o limite de rebalanceamento; não há alavancagem nem short. A interface deixa isso explícito.

**Validação independente:** `tools/validate_portfolio.py` reproduz os cálculos e pesos com NumPy e SLSQP; 32 métricas comparadas, maior erro absoluto de métrica de 1,761e-7, pesos de 1,046e-7, e erro relativo máximo de objetivo de 2,529e-13 em 36 matrizes PSD geradas. Ambos escolheram `minvar_sample`. Esses números são verificações numéricas em fixtures, não prova de desempenho financeiro. Os resultados completos estão em `reports/portfolio-independent-validation.json` e `reports/portfolio-demo.json`.

**Metodologia:** dados até t−2 geram sinal; execução teórica no fechamento t−1; retornos no intervalo seguinte. Split 60/20/20, seleção por menor vol na validação, desempate por giro. Rebalance mensal. Projetor euclidiano no simplex com teto; gradiente projetado com passo escalado por norma infinita da covariância. Covariância estimada em janela passada e shrinkage diagonal fixo, não Ledoit–Wolf. Intervalo bootstrap emparelhado e descritivo, sem correção de múltiplas hipóteses. Exposição atual e contribuição de risco são estimadas com dados até o último fechamento e não são sinais de compra.

### Veritas AI — evidências trimestrais oficiais

Foram adicionados 14 registros de dois comunicados públicos, totalizando 27 fatos anuais/trimestrais. A base usa o período explícito `2026Q3`, data de divulgação, moeda, unidade, definição da métrica, localizador e URL. A fonte Petrobras foi publicada em 10/11/2026; Vale em 29/10/2026.

| Empresa | Métrica | 3T26 |
|---|---|---:|
| Petrobras | Lucro líquido reportado | R$ 39,8 bi |
| Petrobras | Lucro sem eventos exclusivos | R$ 47,9 bi |
| Petrobras | EBITDA ajustado | R$ 85,8 bi |
| Petrobras | EBITDA sem eventos exclusivos | R$ 94,5 bi |
| Petrobras | Fluxo operacional de caixa | R$ 61,8 bi |
| Petrobras | Investimentos reportados | R$ 33,0 bi |
| Petrobras | Dívida bruta no fim do período | US$ 70,0 bi |
| Petrobras | Dívida líquida no fim do período | US$ 57,8 bi |
| Petrobras | Dividendos e JCP aprovados para o período | R$ 15,3 bi |
| Vale | EBITDA proforma consolidado | US$ 3,5 bi |
| Vale | Investimentos reportados | US$ 1,3 bi |
| Vale | Fluxo livre recorrente | US$ 1,4 bi |
| Vale | Fluxo livre total | US$ 2,2 bi |
| Vale | Dívida líquida expandida no fim do período | US$ 16,4 bi |

**Fontes oficiais:** [Petrobras — 3T26](https://agencia.petrobras.com.br/w/negocio/petrobras-registra-lucro-l%C3%ADquido-de-r-39-8-bilh%C3%B5es-no-terceiro-trimestre-de-2026); [Vale — 3T26](https://vale.com/pt/confira-os-resultados-financeiros-do-3t26). `data/quarters.json` contém os localizadores e metadados. Não confundir dívida (estoque) com resultado de fluxo, nem EBITDA proforma com EBITDA ajustado. As respostas trimestrais aceitam uma métrica, uma empresa, um período explícito; recusam períodos ausentes, 4T26, comparações, moedas incompatíveis e valores anuais usados como substitutos. Não foram feitos scraping de balanços, avaliação cega de LLM ou atualização automática de CVM.

### Experiment Studio — causal product science

Métricas contínuas (ex.: tempo, gasto, ações por usuário) sob desenho randomizado. O estimador ajustado usa ANCOVA interagida, inspirado em [Lin (2013)](https://doi.org/10.1214/12-AOAS583), com ajuste de pré-experimento; o conceito de redução de variância é relacionado a [Deng et al. (2013), CUPED](https://doi.org/10.1145/2433396.2433413), mas a implementação não é CUPED de inclinação comum. A intenção é demonstrar inferência causal defensável, não apresentar uma implantação no Meu Provão.

| Métrica | Bruto | Ajustado HC3 |
|---|---:|---:|
| Efeito estimado | 1,5625 | 1,1537 |
| Erro-padrão | 0,2286 | 0,1602 |
| IC 95% | [1,1144; 2,0106] | [0,8396; 1,4677] |

Demonstração sintética de 2.400 unidades, com efeito médio modelado e covariável preditiva; redução de variância estimada de 50,87%. Uma redução em um cenário não garante ganhos em outros; o cenário fraco é incluído. Validação independente com statsmodels, diferença absoluta de coeficiente 2,15e-13 e SE 5,55e-17. Estudo de 600 experimentos simulados com n=400, um DGP iid heterocedástico fixo: cobertura ajustada de 95,0%, bruta de 96,5%, redução média relativa de variância de 36,71%. Não é certificação de cobertura geral. A análise exige unidades únicas, pré-métrica anterior à randomização, braços completos e ausência de PII; bloqueia SRM a 0,001 e horizonte aberto. Não implementa correção de multiplicidade, desenho clusterizado, testes sequenciais, cálculo de poder contínuo ou guardrails nesta tela. A decisão é evidência candidata, nunca rollout automático.

### Execution Lab — seleção e teste independente

Sete políticas: Immediate, TWAP e cinco participações-proxy (10/25/50/75/100%). Cada política usa os mesmos 400 caminhos na seleção; o objetivo é `mean + lambda * (ES95 - mean)`, respeitando limite inferior Wilson unilateral nominal de conclusão (default ≥95%). Se nenhuma passa, o sistema recusa selecionar. A política selecionada é congelada e avaliada em 400 outros caminhos e 400 caminhos de estresse. Benchmark TWAP nos mesmos caminhos; não trocar política com base no holdout. Estresse: liquidez restrita e volatilidade elevada. Simulação exógena, sem fila, ordens passivas ou histórico intradiário real. Inspiração em [Almgren e Chriss (2001)](https://doi.org/10.21314/JOR.2001.041), sem afirmar implementação do modelo original.

Default CLI: participação-proxy 100% foi selecionada. No holdout simulado: custo médio 4,85 bp, ES95 15,13 bp, 400/400 completas, limite unilateral 99,33%. TWAP: custo médio 1,92 bp, ES95 28,39 bp, 400/400 completas. A política escolhida possui maior custo médio e menor cauda neste cenário; o trade-off é intencional. Passou o estresse definido. Não é teste de desempenho real, não é um POV operacional de corretora e não deve ser usado para ordens reais. Os números da UI podem diferir dos defaults CLI quando as configurações de ordem forem distintas.

## Verificações e reprodução

```bash
python tools/make_facts.py
python tools/make_quarters.py
python tools/build.py
node tools/run_demo.js
node tools/portfolio_demo.js
node tools/advanced_demo.js
node --test tests/*.test.js
python -m unittest discover -s tests -p 'test_*.py' -v
python tools/validate_portfolio.py
python tools/validate_causal.py
python tests/browser_test.py
```

Dependências e comandos de implantação em `START_HERE.md` e `README.md`. O CI foi atualizado para executar as novas validações; não houve publicação nem execução do CI externo. Testes Chromium com `set_content` verificam desktop/mobile simulados, não Safari/iOS real. 103 testes Node + 58 Python aprovados e 20 verificações de interface/fluxo (16 rota-viewport, 4 integrações). Os resultados dos testes e capturas são incluídos em `reports/`. A validação independente e as simulações de cobertura são complementares à contagem dos testes.

## Estratégia de portfólio

O diferencial não é copiar terminais comerciais: mostrar de modo explícito quando uma conclusão é ou não defensável. A alocação separa seleção de teste; o corpus separa períodos e definições; o produto bloqueia decisão sem desenho válido; a execução não seleciona pelo cenário de teste. Tudo reproduzível em dois ambientes de cálculo quando possível. Não alegar superioridade a QuantConnect, AlphaSense, Bloomberg, Statsig ou ferramentas de execução consolidadas sem benchmark público comparável.

## Próximas condições para release profissional

1. **Empírico:** obter dados ajustados com licença, com benchmark investível e universo histórico, reconciliar ajustes e datas com calendário oficial B3; repetir protocolos em um período intocado. NEFIN (https://nefin.com.br/data/portfolios/) é fonte acadêmica de portfólios, não instrumento investível.
2. **AI:** automatizar ingestão e revisão de CVM, separar data de referência de data de publicação e avaliar um LLM real com conjunto cego, citações numéricas, latência e custo.
3. **PM:** pré-registrar um experimento autorizado, instrumentar eventos com consentimento e minimizar dados, avaliar cobertura/poder no desenho real; reportar resultado negativo se necessário.
4. **Execution:** obter amostra licenciada de dados de microestrutura, calibrar liquidez e impacto, implementar fila/matching, testar replay com latência e custo; só pesquisa.
5. **Deploy:** ambiente privado persistente, backup, controle de acesso, política de retenção, observabilidade, secrets e direitos de distribuição. Sem disponibilização pública automática.

Todas as decisões de arquitetura (janela, limite, modelo, custo, seleção, fonte) são propostas explícitas deste projeto, não preferências confirmadas do usuário nem recomendações de investimento. 

### Tentativa de coleta externa desta release

Em 02/12/2026, o comando `market_job.py --quotes-only` foi executado em estado temporário isolado. A conexão com a fonte falhou para o catálogo e os quatro tickers do modo gratuito. A execução retornou código 1, preservou as 9 cotações e 45 registros da amostra e gravou um snapshot auditável. Nenhuma série histórica longa foi produzida. Registro: `reports/market-live-attempt-v04.txt`.
