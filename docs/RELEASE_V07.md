# Decision Systems Lab 0.7 — Robust Decision Engine

## Entrega e escopo

A v0.7 preserva os 12 ambientes da v0.6 e os coletores B3/NEFIN, mas acrescenta mecanismos de controle de validade e fragilidade. Não é recomendação financeira, sistema de ordens, produto em produção, prova de superioridade comercial ou estudo prospectivo. Dados observados e simulações permanecem separados. Nenhuma premissa de valuation de empresa real é preenchida automaticamente.

### 1. Atlas: execução temporal conservadora

Um forecast estatístico para t pode usar informações até t−1. Em uma carteira close-to-close, porém, negociar ao preço de fechamento que acaba de produzir esse sinal pode ser otimista. O Atlas passa a usar a previsão com uma defasagem adicional de um pregão, ou seja, retorno até t−2, tanto na seleção QLIKE quanto na alocação. O comparador Python reproduz essa convenção e o estudo mensal independente também usa a janela terminada em t−2. O forecast isolado do Risk Desk continua ex ante, usando dados até t−1; ele não representa uma estratégia negociada. Custos proporcionais ao giro unilateral, ausência de alavancagem, posição inicial em caixa e benchmark equal-weight são preservados. Não se presume disponibilidade do preço de execução, nem capacidade ou slippage real.

Fixture sintético de 1.500 retornos: seleção 60/20/20; modelo Rolling 20. Na partição de 300 observações, a alocação adaptativa obteve retorno anualizado de 15,94%, volatilidade 12,43%, drawdown −12,22%, versus 25,31%, 25,94%, −24,55% do equal-weight. Sharpe de 0,603 versus 0,688. Valores diferentes da v0.6 porque a convenção temporal mudou. Não há alegação de alpha. As 14 métricas JS/Python do Atlas permanecem concordantes nas nove casas decimais testadas. Alterar os retornos t ou t−1 do holdout não altera o sinal em t; alterar observações posteriores não altera a seleção anterior. Os arquivos de relatórios de releases anteriores são históricos.

### 2. Risk Desk: previsão de risco e diagnóstico ex ante

Com pesos fixos hipotéticos, calcule a série de retornos da carteira e a perda L=-r. Compare a simulação histórica dos últimos 126 retornos (HS126), EWMA normal (lambda .94) e simulação histórica filtrada por EWMA. Na filtrada, a inovação histórica é padronizada pela volatilidade disponível antes do respectivo retorno e redimensionada pela volatilidade da previsão em t. Warmup 146 observações, seleção por pinball loss na partição de validação, teste posterior de pelo menos 80 observações. Regra de corte: max(206,floor(.65*N)), amostra mínima 286. Modelos selecionados sem observar o teste. O benchmark é HS126. Confianças 95%, 97,5% e 99%; não equivale a estimativa regulatória de capital. O quantil e a média da cauda modelada são relatados em unidades de perda, sem impor piso zero. A calibração usa violação estrita L>VaR e relata empates.

Pinball loss = (L-q)*(p-I(L<q)), p é a confiança. O teste exato binomial bicaudal compara número de violações com Bin(n,1-p) sob hipótese de cobertura e independência. O teste condicional de runs avalia excesso de agrupamento de violações: dado k violações, todas as posições são equiprováveis sob permutabilidade. P(runs=r|k,n)=C(k-1,r-1)*C(n-k+1,r)/C(n,k); p unilateral para runs pequenos. As hipóteses e diagnósticos não demonstram validade fora da amostra. Esperança de violações e empates são sinalizados; poucos eventos não permitem conclusão de calibração. ES é descritivo, não há teste formal de calibração de ES. O teste de cobertura pressupõe independência; agrupamento indica que essa interpretação exige cautela. A escolha entre modelos é fixa na partição de teste, embora cada forecast atualize o estado usando observações passadas do teste.

Amostra observada congelada: 352 retornos de ITUB4, PETR4, VALE3 (pesos 30% cada + 10% caixa), janeiro/2022 a maio/2023. Proveniência e hashes em RELEASE_V06.md e data/risk-replay.json; espelho educacional, não autenticado pelo provedor original. Validação 03/08/2022–30/11/2022: pinball médio HS126 18,0478 bps, EWMA normal 18,1658, filtrada 18,3267. Teste 01/12/2022–31/05/2023: 124 pregões, 5 violações, 6,2 esperadas, p binomial 0,835913; VaR médio 2,260%, ES médio 2,907%. Gate INSUFFICIENT_TAIL. Não é o risco atual; alteração dos pesos após ver os resultados é exploração. Exportação JSON inclui previsões por data e diagnóstico.

### 3. Veritas: data de publicação como condição de evidência

A data do exercício é diferente da data em que uma fonte está disponível. O novo adaptador src/temporal-evidence.js envolve as regras existentes e valida cada operando contra uma data de corte ISO inclusiva ao fim do dia da publicação. Nenhum dado pode entrar num cálculo histórico se a fonte usada for posterior ou se a sua data for desconhecida. Perguntas com referências temporais ambíguas pedem período explícito e corte separado. Não recupera cotação histórica via cache contemporâneo. Não remove silenciosamente fatos contraditórios para fabricar unicidade. Registros anuais receberam period_end e published_at; a publicação anual Petrobras 2024 permanece sem data confirmada neste registro, portanto recusa consulta com corte. Sem corte, a resposta segue o corpus curado e suas limitações. A data é a da fonte citada, não garantia da primeira disponibilidade ou timestamp de mercado. A cobertura é restrita às 27 evidências curadas; não há ingestão CVM bitemporal completa, reconstituição de versões ou LLM efetivamente executado.

Exemplo: Petrobras lucro líquido 3T26, data de corte 2026-11-09 → abstain; 2026-11-10 → R$39,8 bilhões. Valores arredondados reportados. O CLI aceita --as-of YYYY-MM-DD. Fontes registradas:

- Petrobras 3T26: https://agencia.petrobras.com.br/w/negocio/petrobras-registra-lucro-l%C3%ADquido-de-r-39-8-bilh%C3%B5es-no-terceiro-trimestre-de-2026
- Petrobras 2025: https://agencia.petrobras.com.br/w/negocio/lucro-l%C3%ADquido-da-petrobras-alcan%C3%A7a-r-110-bilh%C3%B5es-em-2025
- Petrobras 2024: https://agencia.petrobras.com.br/pt/w/negocio/petrobras-lucra-r-36-6-bilhoes-em-2024
- Vale anual: https://vale.com/w/vale-releases-2025-annual-report-highlighting-progress-in-safety-sustainability-and-value-creation?assetEntryId=11985529
- Vale 3T26: https://vale.com/pt/confira-os-resultados-financeiros-do-3t26

### 4. Research Desk: robustez a probabilidades subjetivas

O FCFE por ação e os três cenários permanecem explícitos. Para valores v_i e pesos p_i, o motor encontra min/max de soma(q_i*v_i) sujeito a q_i>=0, soma(q_i)=1, 0.5*sum(|q_i-p_i|)<=rho. A solução transfere massa de probabilidade de cenários de valor alto para baixo ou vice-versa, respeitando os limites. Bissecção encontra o menor rho para cruzar o preço. Os extremos são exatos para cenários fixos (até precisão numérica), não intervalos de confiança. Não há probabilidades calibradas, hipóteses de distribuição, correlação com taxa de desconto ou revisão automática do FCFE.

Exemplo fictício DEMO, preço R$30, horizonte 5 anos, valores adverso/base/favorável R$10,28 / R$27,03 / R$50,76 e pesos 25/50/25: valor ponderado R$28,78; apenas 3,0216 pontos percentuais de massa redistribuída podem inverter a comparação com o preço. Com raio 5%, R$26,75–30,80; com 10%, R$24,73–32,83; com 20%, R$20,68–36,87. Resultado de sensibilidade, não indicação de compra/venda. Exportações de tese JSON e MD incluem a fragilidade; backup mantém os dados localmente.

### 5. Product Science: decisões intermediárias com erro controlado

Protocolo de 1–10 análises em tamanhos cumulativos planejados, proporção de randomização, MDE, margem máxima de aumento de eventos ruins e alpha. Os contadores cumulativos de participantes, conversões e eventos ruins de A/B são validados, inclusive incrementos entre análises. O pressuposto é randomização independente Bernoulli, participantes independentes e métricas binárias completamente observadas nos momentos fixados; não utilizar com monitoramento arbitrário, alteração de protocolo, repetição de usuários, clusters, dados atrasados ou interferência. Integridade exige confirmação explícita; agregados não permitem auditar essas premissas. Protocolo exportável antes dos dados, não registro imutável. O modo fixo antigo continua disponível para uma análise final de horizonte fixo, não como monitoramento repetido.

Cada limite de Bernoulli é obtido invertendo KL(p_hat||p) <= log(1/delta)/n, delta=alpha/(8*K). O Chernoff unilateral garante probabilidade de falha <=delta sob as hipóteses; o union bound sobre 8 endpoints (2 braços x 2 métricas x 2 direções) em K análises controla simultaneamente a falha por alpha. Diferença B−A usa [L_B−U_A,U_B−L_A]. O SRM usa bound conservador 2 exp(-n KL(n_A/n||split)) com limiar 0,001/K; isso pressupõe alocação Bernoulli independente, não randomização em blocos. O bloqueio de qualidade tem prioridade. Stop por dano se limite inferior de eventos ruins > margem; candidato a revisão se limite inferior de efeito > MDE e superior de dano < margem; futilidade se superior de efeito < MDE; senão continuar ou inconclusivo no final. Registros posteriores a uma parada são apenas exploratórios. Não há rollout automático.

Exemplo sintético: análises aos 10k/30k/60k participantes, baseline 23%, variante 27,5%, eventos ruins 1%/0,9%, MDE 1,5 p.p., margem 0,5 p.p. Aos 10k, intervalo simultâneo do lift 0,185 a 8,801 p.p., dano −1,070 a 0,870: continuar. Aos 30k, lift 2,010 a 6,986, dano −0,658 a 0,458: candidato a revisão. 60k seria pós-parada. Em 2.000 simulações por hipótese: no efeito exatamente MDE, 0 candidatos; no dano exatamente margem, 0 candidatos; benefício+segurança 1.990 candidatos, 1 bloqueio SRM e 9 inconclusivos; dano 2.000 paradas. Essas frequências são apenas checagem de cenários gerados, não prova de taxa zero de erro ou de poder em dados reais.

### 6. Execution Lab: política robusta sob três regimes sintéticos

Sete políticas fixas x três regimes (base, baixa liquidez com vol elevada, atraso e impacto elevado). Cada combinação usa os mesmos caminhos de mercado dentro de um regime/fase para reduzir ruído de comparação; 400 sementes distintas por fase/regime. Seleção e teste separados. Custo de implementação em bps mais penalidade subjetiva (padrão 25 bps) multiplicada pela fração não executada; objetivo mean + lambda*(ES95−mean), lambda padrão .5. Para ser elegível, cada limite inferior simultâneo de conclusão tem que atingir a meta. O limite unilateral usa KL-Chernoff com delta=0,05/(7*3) na escolha, e 0,05/3 no holdout da política fixada. Seleção minimiza o pior objetivo entre regimes elegíveis. Se não houver política, abstém-se; se falhar depois da escolha, não troca de política utilizando o holdout. Intervalos bootstrap pareados de custo vs TWAP são descritivos, não simultâneos; não substituem a prova de execução real. POV com varredura final não é limite rígido de participação.

Com padrão 95% e 400 caminhos por regime/fase, selecionada POV 75 com sweep final. Todas as 400 ordens por regime no holdout completaram; limite inferior simultâneo 98,9816% por regime sob o simulador. Diferenças médias pareadas de custo penalizado em relação a TWAP: base +1,65 bps (IC descritivo 0,47 a 2,80), baixa liquidez +7,35 (5,78 a 8,92), atraso +2,00 (0,93 a 3,10). Ou seja, mais cara em média nos três regimes, embora tenha menor pior objetivo na seleção. Meta 99% é inviável para o tamanho de amostra padrão e o critério de seleção. Não confundir estes cenários com B3 real, nem simulação com probabilidade real de conclusão. Não há ordens enviadas.

## Validação e reprodução

164 testes Node + 78 testes Python, 242 no total. 30 checks legados de navegador e 10 novos fluxos Chromium a 1440/390 px (40 checks distintos). Verificações independentes: 109 probabilidades binomiais exatas (erro máximo 3,90e-13); 2.010 limites Bernoulli; 22.050 verificações numéricas de cauda em grade; 120 extremos por programação linear (erro 2,85e-14); 3.726 comparações de forecast (erro máximo registrado zero). Os números são contagens de comparações, não 28 mil testes independentes. Os grids não demonstram matematicamente a cobertura; a garantia deriva do limite Chernoff e da desigualdade da união sob as premissas. Quatro simulações de 2.000 trajetórias não são experimentos com usuários. O resultado está em reports/v07-independent-validation.json. Testes de navegador usam fixtures e não certificam Safari ou servidor publicado. Não confundir as regressões de desenvolvimento com validação cega.

```bash
pip install -r requirements-research.txt
python tools/make_facts.py
python tools/make_quarters.py
python tools/build.py
node tools/run_demo.js
python tools/research.py data/atlas-synthetic-returns.csv --output reports/python-quant.json
node --test tests/*.test.js
python -m unittest discover -s tests -p 'test_*.py' -v
python tools/validate_v07.py
pip install -r requirements-browser.txt
playwright install chromium
python tests/browser_test.py
python tests/browser_v07.py
```

## Referências técnicas

- Newey & West (1987), A Simple, Positive Semi-definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix, Econometrica. https://doi.org/10.2307/1913610
- Christoffersen (1998), Evaluating Interval Forecasts, International Economic Review. https://doi.org/10.2307/2527341 (contexto; a implementação usa binomial e runs, não o LR de Christoffersen).
- Koenker & Bassett (1978), Regression Quantiles, Econometrica. https://doi.org/10.2307/1913643 (pinball/check loss).
- Chernoff (1952), A Measure of Asymptotic Efficiency for Tests of a Hypothesis Based on the Sum of Observations. https://doi.org/10.1214/aoms/1177729330
- Bertsimas & Sim (2004), The Price of Robustness. https://doi.org/10.1287/opre.1030.0065 (contexto de otimização robusta; conjunto de variação total implementado diretamente por transporte de massa).
- Almgren & Chriss (2001), Optimal Execution of Portfolio Transactions. https://doi.org/10.21314/JOR.2001.041 (contexto, não reprodução do modelo).
- Dados: https://www.b3.com.br/ ; https://nefin.com.br/data/risk-factors/ ; https://dadosabertos.bcb.gov.br/ ; https://brapi.dev/ ; https://github.com/analisemacropro/dados-cursos . Leia RELEASE_V05.md e RELEASE_V06.md antes de reutilizar ou redistribuir.

## Decisões e limites

Escolhi critérios conservadores e defaults auditáveis, não ajustados para produzir retornos atrativos: uma sessão de defasagem, 126 observações e EWMA .94, KL + union bound em vez de um procedimento de group-sequential mais eficiente, distância TV para cenários, três regimes e penalidade subjetiva de execução. São escolhas de engenharia/pesquisa, não parâmetros aprovados por um gestor, especialista regulatório ou equipe de produto. Os resultados não podem ser usados como recomendação de negociação ou rollout. A v0.7 não atualizou cotações por API externa; preserva o snapshot datado e a coleta automática quando o serviço estiver conectado e autorizado. Não houve implantação permanente, teste de persistência HTTP/Safari, autenticação do histórico original, LLM executado, experimento real nem dados de microestrutura real. Os caches e teses pessoais não devem ser publicados. Não se trabalhou em segundo plano.

## Portfolio case study (English)

**Robust Decision Engine: defending decisions under uncertainty.** I improved a Brazil-focused research prototype by isolating temporal data availability from accounting periods and separating statistical forecasts from executable close-to-close signals. I added frozen validation/test partitions, model calibration diagnostics, distributionally robust scenario valuation, finite-look simultaneous confidence bounds with a quality gate, and minimax simulated execution-policy selection. The empirical VaR demonstration uses 352 historical daily returns from a documented educational mirror, with only 124 test forecasts; the insufficient-tail diagnostic prevents unsupported validation claims. The prototype refuses pre-publication evidence and statistically infeasible completion mandates. Independent SciPy/NumPy reproduction checks and explicit synthetic operating-characteristic studies are bundled. No live strategy, production experiment, or live LLM benchmark is claimed. The next gate is authorized point-in-time data and prospective evaluation, not more screens.
