# Decision Systems Lab — execução v0.2.0

## Entrega

A v0.1 tinha quatro funções isoladas e quatro testes. A v0.2 contém uma aplicação HTML autocontida, quatro experiências interativas, importação de séries/experimentos em CSV, relatórios exportáveis, registros de fontes, ferramentas Python de pesquisa, testes automatizados, simulações documentadas e estudos de caso para portfólio. A implementação não depende de uma chave de API para abrir a demonstração.

## Resultados efetivamente executados

**Atenção:** Atlas, Product Science e Execution usam dados/cenários sintéticos. Veritas contém 13 fatos públicos curados de três comunicados oficiais, não a ingestão integral das demonstrações da CVM. Os resultados abaixo não são retorno de investimento, receita de produto, clientes reais, avaliação de um LLM ou dados de produção.

### Atlas Quant

No fixture de 1.500 observações sintéticas, a seleção em validação cronológica escolheu **Rolling 20**. Portanto, não há melhora do modelo selecionado sobre o Rolling 20 de referência. As cinco opções são Rolling 20, Rolling 60 e EWMA com λ de 0,94, 0,97 e 0,99. A meta de risco é 12% ao ano e o custo hipotético é de 10 bps por unidade de giro. Os 300 últimos dias formam o holdout temporal.

| Métrica | Meta de volatilidade | Equal-weight diário |
|---|---:|---:|
| Volatilidade realizada | 12,51% | 25,94% |
| CAGR | 16,84% | 25,31% |
| Drawdown máximo | −11,66% | −24,55% |

O retorno ativo anualizado aritmético foi −9,56 pp, com intervalo bootstrap descritivo de −28,43 a +10,59 pp. A política reduziu risco no cenário, mas abriu mão de retorno e não demonstrou alfa. Resultados em JSON. A reprodução Python concordou nas 14 métricas comparadas a 1e−9, incluindo o modelo escolhido.

Também executei a hipótese exploratória de mínima variância com rebalanceamento mensal, lookback fixo de 60 dias e custos comparáveis:

| Política mensal | Volatilidade | CAGR | Drawdown |
|---|---:|---:|---:|
| Equal weight | 25,96% | 25,12% | −24,63% |
| Covariância amostral | 22,61% | 9,94% | −25,36% |
| Shrinkage Ledoit–Wolf | 22,69% | 11,15% | −24,98% |

Não escolher um método vencedor apenas pelo holdout sintético. A atribuição HAC opcional foi testada em fatores simulados com coeficientes conhecidos; ainda não foi aplicada a fatores reais NEFIN.

### Veritas AI

- 13 registros financeiros públicos da Petrobras (2024/2025) e Vale (2025).
- 18/18 respostas numéricas corretas e 16/16 recusas corretas no conjunto de regressão escrito durante o desenvolvimento (34 casos). Não é uma estimativa de precisão geral ou um benchmark cego.
- Exemplos: lucro líquido reportado Petrobras 2025 de R$ 110,1 bi; crescimento anual calculado a partir dos valores arredondados de 110,1/36,6 − 1; Capex/FCO = 112,9/200 = 56,45%. A resposta inclui a fonte e a fórmula.
- A versão offline é um motor determinístico baseado em regras. Um adaptador local Ollama permite um LLM propor uma intenção JSON; confirmação humana e validação do motor precedem o cálculo. O modelo real não foi executado porque não havia serviço/modelo disponível. Não apresentar isso como RAG com LLM já validado.

### Product Science

Cenário hipotético de conversão do CTA de comunidade: 25.000 usuários em cada grupo; 23,0% no controle e 26,5% no tratamento. Efeito absoluto +3,50 pp; IC Newcombe 95% de +2,74 a +4,26 pp. Com hipótese de valor R$ 8 por conversão, 100 mil usuários futuros e R$ 2.000 de custo, o valor líquido projetado é R$ 26 mil. A recomendação é *ship candidate*, sujeita à revisão humana. Não é receita observada. O instrumento não mede entrada real no WhatsApp sem dados adicionais legitimamente coletados; o clique é apenas proxy.

O planejamento aproximado de amostra para superar o limiar de 1,5 pp com efeito esperado de 3,5 pp e baseline de 23% resultou em 14.595 unidades. Na simulação balanceada de 14.596 unidades (7.298 por grupo), executei 20.000 réplicas por cenário:

| Cenário Bernoulli | Cobertura empírica IC | Rejeição de zero | Limite inferior > 1,5 pp |
|---|---:|---:|---:|
| pA=pB=23% | 95,05% | 4,95% | 0,00% |
| pA=23%, pB=26,5% | 95,14% | 99,86% | 80,08% |
| pA=pB=1%, 250 por grupo | 97,47% | 2,53% | 0,00% |

O teste não modela interferência, clusters, parada sequencial ou perdas de instrumentação. A aproximação de poder não inclui o guardrail. Não generalizar a cobertura simulada para o mundo real. Nenhum experimento foi implantado.

### Execution Lab

160 caminhos sintéticos comuns, ordem de compra de 2.000 unidades, 20 ticks, latência 1 tick, taxa 1 bp, impacto transitório 8 bps.

| Política | Custo médio (bps) | P95 (bps) | Caminhos completamente preenchidos |
|---|---:|---:|---:|
| Immediate | 5,49 | 13,47 | 98,75% |
| TWAP | 2,90 | 24,49 | 100% |
| Participation proxy | 3,80 | 18,01 | 100% |

Sob a restrição exploratória de conclusão >=99%, TWAP tem menor custo médio neste cenário, mas pior cauda do que participation. Em um estresse de 5.000 unidades, liquidez restrita, latência 3 ticks e vol. 15 bps por tick, TWAP completou 100% dos 200 caminhos, enquanto as demais políticas completaram 0%. O custo de ordens incompletas inclui marcação do residual e não é comparável sem a taxa de conclusão. A matriz contém 24 configurações × 200 caminhos × 3 políticas, totalizando 14.400 simulações de políticas. Não há replay real, posição em fila, matching FIFO, negociação ao vivo ou execução de ordens.

## Qualidade e bloqueios

- 44 testes Node, 8 testes Python; 10 verificações de interface em Chromium headless; 34 questões de regressão Veritas. Todos os checks reportados passaram.
- Interface funcional em viewport 1440px e 390px. Capturas reais no pacote. Navegação carregada via `set_content`, pois navegação para arquivo local/URLs foi bloqueada. Não testado em Safari ou iPhone físico. O deploy ainda não foi publicado.
- Downloads da NEFIN, CVM e BCB falharam por bloqueio de rede/DNS. Os adaptadores existem e passaram em fixtures; leitura da planilha XLS original depende de `xlrd`, não exercitado neste ambiente. Nenhum resultado sintético foi apresentado como histórico real.
- A conexão com Ollama foi implementada, mas um modelo real não foi testado. Corpus pequeno, interpretação linguística restrita, fonte de comunicados em vez de DFP consolidada integral.
- A pesquisa concorrencial compara mecanismos e posicionamento, não uma auditoria exaustiva ou prova de superioridade.
- As quatro marcas são nomes provisórios. A opção por uma aplicação única offline-first, JavaScript para a demonstração e Python para validação independente foi uma decisão de engenharia para reduzir custo e dependências.

## Como usar agora

1. Abra `index.html` e experimente os quatro laboratórios. Caso um preview mobile não execute JS, use navegador desktop ou servidor local (README).
2. Leia `docs/CASE_STUDIES.md`; execute os comandos do README e revise os resultados antes de apresentá-los como parte do seu portfólio.
3. Para a próxima release, use os gates em `docs/ROADMAP.md`, principalmente dados reais e validação independente. Não fazer alegações profissionais que ainda não foram demonstradas.
