# v0.9 — independent evidence gates

See `RELEASE_V09.md`. Replay of the frozen protocol and source-to-derived-data auditing completed; paired Veritas regression corrected the identified false supports. No new blind holdout, prospective observation or live LLM. Prioritize official data acquisition and licensing; independent timestamp anchoring; observing the unchanged 2027 protocol; externally authored blind benchmark with real LLM; a real consented product experiment; real market microstructure calibration; secure deployment, persistence and Safari/iOS. Do not tune on historical replay, claim out-of-sample superiority, or backfill missed prospective months. Previous roadmap sections are historical.

# v0.8 — research integrity gates

See RELEASE_V08.md. The prospective protocol is locally registered, not independently timestamped; first forecast still blocked by missing complete November history. CVM vintage staging passed fixture tests, not real archive ingestion. Prioritize official data authenticity, external anchoring, prospective observation, real CVM/LLM validation, real product experiment, microstructure calibration and secure deployment. No historical backfill, no live alpha claim, no background job is running on the user's behalf.

# v0.7 — evidence gates before expansion

The release adds temporal signal lag, financial publication cutoffs, calibrated-model diagnostics, robust scenario weights, finite-look inference and a synthetic minimax policy. See RELEASE_V07.md. Next priorities are authorized point-in-time adjusted prices and verified filing vintages; a locked prospective test; an actual blinded LLM benchmark; a real consented experiment; real microstructure calibration; and secure deployment/HTTP/Safari tests. These are backlog gates, not completed work. Do not tune the existing retrospective holdouts into claims of alpha.

# v0.6 — release gates

Prioritize authorized real data ingestion and actual HTTP/iOS usage before expanding scope. See `RELEASE_V06.md`, section 7. The new workspaces are prototypes; old roadmap content below is historical, not a declaration of unfinished or completed work.

# Update v0.5 — empirical evidence gate

O passo de pesquisa com dados observados foi parcialmente concluído: 15 retornos anuais B3/CDI e 308 meses do proxy NEFIN. Leia `RELEASE_V05.md`. O gargalo residual é autenticação do bruto oficial, histórico point-in-time de ativos investíveis, validação prospectiva, LLM real, experimento real, dados de microestrutura e implantação. As etapas históricas abaixo são backlog, não descrição de trabalho pendente idêntica à v0.2.

# Próximas releases — plano de execução com gates

Este plano é um backlog, não tarefas já executadas nem promessa de trabalho futuro assíncrono. A v0.2 entrega protótipos funcionais. A prioridade agora é maximizar evidência técnica e impacto de carreira, sem sacrificar rigor para ter mais telas.

## Stage 1 — Atlas 0.3: real Brazilian research

**Escopo sugerido: 1–2 semanas de trabalho dedicado, dependente dos arquivos autorizados.**

- Baixar manualmente o workbook setorial NEFIN e fatores/taxa livre de risco, revisar documentação, licença, período, retorno em fração, versões e construção dos proxies. Não colocar dados não autorizados no Git. `prepare_nefin.py --inspect`, mapear colunas explicitamente, gerar CSV e manifest; rever datas, eventos extremos e cobertura. Testar importador no XLS verdadeiro, incluir checks de esquema com fixture legal. Não confundir carteira publicada com ativo diretamente negociável.
- Pré-registrar hipóteses, modelos, custos e intervalos antes de rodar período final. Separar blocos de tempo intocados; fixar meta/custos a priori. Comparar previsão de risco à Rolling 20 e alocação à equal-weight, apresentar erro de alvo e perdas relativas. Sensibilidade de blocos bootstrap e períodos, sem seleção pelo teste. Analisar exposição aos fatores, regressão HAC e pesos shrinkage. Investigar risco de revisões e limitações de ponto no tempo.
- Publicar relatório com manifesto, parâmetros, tabela de todas as hipóteses e resultado negativo se aplicável. Concluir somente quando uma terceira pessoa reproduzir as métricas usando os mesmos inputs e não houver acesso a dados futuros nas decisões.

**Entregável:** artigo técnico em inglês, demo do holdout real claramente separado do fixture, pesquisa independente com log de tentativas.

## Stage 2 — Veritas 0.3: trustworthy financial AI

**Escopo sugerido: 2–3 semanas, depois de obter dados e um modelo executável.**

- Ingerir CVM DFP anual por versões e datas; separar consolidated vs individual, moeda, escala, período, definições de conta e reapresentações. Criar esquema versionado de evidência com arquivo, hash, conta, data, escopo e origem. Não tratar uma linha contábil como equivalência sem revisão. Adicionar política de datas de publicação se usar a informação retrospectivamente.
- Separar documentos/empresas e perguntas antes de construir regras ou prompts. Escrever/validar questões por revisores independentes. Avaliar um conjunto cego de perguntas diretas, cálculos, conflitos, moeda, períodos, documento errado, informação ausente e instruções adversariais. Reportar precisão numérica, precisão das fontes, taxa de respostas, falsas respostas suportadas, latência e custo. Não confundir acerto em exemplos de desenvolvimento com generalização.
- Executar o adaptador Ollama com um modelo de licença adequada e comparar: regras, LLM livre, LLM com recuperação, LLM com intenção tipada/cálculo determinístico. Separar parsing incorreto de evidência ausente. Rejeitar ações fora do esquema. Adicionar teste de recuperação com documento adversarial, limites de tokens, rate limits e validação. Se não houver modelo local, não simular chamada e não anunciar desempenho de IA.
- Passar gate de evidência antes de criar chatbot público: relatório de erros, usuários piloto, fonte por operando e revisão humana de casos ambíguos.

**Entregável:** benchmark versionado próprio, avaliação cega, arquitetura reprodutível, demo pública com corpus autorizado e custo transparente.

## Stage 3 — Product Science 0.3: impacto real com Meu Provão

**Escopo sugerido: depende do calendário e tráfego, não marcar conclusão sem baseline.**

### PRD proposto: comunidade de estudos

**Problema a validar:** estudantes interessados em apoio podem não entender o benefício da comunidade ou não encontrar o CTA. Não afirmar que o problema está comprovado antes de discovery.

**Discovery:** conversar com estudantes/monitores de forma apropriada e autorizada; mapear principais dúvidas, clareza do benefício, privacidade e obstáculos. Como parte dos usuários pode ser menor de idade, revisar LGPD, consentimento/base legal, minimização e retenção antes de instrumentar. Não registrar telefone, nome, boletim, mensagem, identificador do WhatsApp ou dados de menores desnecessários. O SDK de referência não constitui solução de compliance.

**Hipótese:** um CTA que explica claramente o valor da comunidade aumenta o percentual de usuários elegíveis que clicam no link, sem deteriorar acesso à calculadora ou outras tarefas relevantes. Clique não é entrada no grupo, aprendizagem ou aprovação. Evitar alegações de depoimentos e resultados sem evidência.

**A/B proposto:** A: CTA atual, após confirmar sua versão. B: texto alternativo com promessa concreta e honesta, botão visível e layout mobile-first. Manter funcionalidades e condições iguais. Randomização estável por unidade pseudônima autorizada, alocação 50/50; evitar cruzamento de variantes. Definir população elegível, início/fim, time zone, regra de deduplicação e logs de assignment antes do teste.

**Primária:** unidades randomizadas elegíveis com >=1 clique autorizado no CTA durante janela fixa, dividido por todas as unidades elegíveis randomizadas; não restringir pós-tratamento a usuários expostos se isso mudar o estimando. **Guardrail:** métrica de falha/abandono de uma tarefa essencial, previamente operacionalizada. Se medir abandono com eventos incompletos, auditar a definição. **Diagnóstico:** SRM, perdas de eventos, duplicidade, crossovers, latência, erros de página e distribuição por dispositivo.

**Plano estatístico:** medir baseline primeiro, definir MDE com valor plausível e um efeito alternativo para planejamento, amostra e duração fixos; estimar também poder para o guardrail. Se tráfego insuficiente, não lançar teste subdimensionado esperando significância. Usar pesquisa qualitativa ou análise observacional claramente rotulada como alternativa. Eventuais regras de segurança sequencial exigem protocolo separado. Definir uma primária e ajustar multiplicidade se adicionar várias. Registrar critérios antes de revelar resultados.

**Gate de decisão:** integridade, horizonte, efeito prático, segurança, evidência de valor e revisão humana. Não medir valor monetário se não houver hipótese confiável; pode substituir por custo de oportunidade/impacto educacional medido sem monetizar arbitrariamente. Documentar resultado inconclusivo sem manipular amostra ou métrica.

**Entregável:** PRD, instrumentação autorizada, decisão registrada com métricas verdadeiras e anonimização, aprendizados e próximos experimentos. Nenhum dado real nem mudança de produção realizada na v0.2.

## Stage 4 — Execution Lab 0.3: market replay and matching

- Auditar código existente de matching engine antes de integrar; confirmar propriedade/licença. Criar contratos de evento (`exchange_ts, receive_ts, order_id, side, price_ticks, qty, action`), snapshots/deltas, validação e replay determinístico. Preservar ordenação e filas sob cancelamento e execução parcial; distinguir feed L2 de L3 (fila desconhecida em L2).
- Usar amostra legalmente disponível, documentar timestamps, spread, tick size e cobertura; não declarar microestrutura B3 se não forem dados da B3. Calibrar liquidez e latência em um período e avaliar outro. Comparar TWAP/participation/arrival e custo de oportunidade; modelar residual separadamente e custos explícitos. Tratar impacto e fila como hipóteses quando não observáveis.
- Introduzir otimização de trajetória com objetivo custo/risco apenas após medir calibração e invariantes. Comparar simuladores estabelecidos quando viável; validar contra casos simples e replay independente. Sem conexão com corretora ou ordens reais.

**Entregável:** engine versionado, replay permitido, benchmark de latência computacional, invariantes de contabilidade e relatório de tradeoffs. Não reivindicar HFT real a partir do simulador sintético.

## Stage 5 — publicação e portfólio

- Separar repositórios ou manter monorepo conforme facilidade de execução; a v0.2 escolheu monorepo offline-first. Antes de publicar, refatorar funções compactas, adotar tipos/linters, revisão de segurança, CI, acessibilidade e licença do código. Validar Safari/iOS físico e outras resoluções, upload/export, carregar pelo servidor estático e confirmar links. Desativar dados reais sensíveis do bundle.
- Apresentar cada estudo em inglês: problema, alternativa, hipótese, método, resultado, limitações, decisão e próximo experimento. Não alegar experiência profissional, contribuição individual ou performance além do demonstrado; compreender e explicar o código gerado com assistência.
- Critério de publicação: outra pessoa consegue rodar e contestar o resultado; evidência de fonte revisável; versão tagueada; sem segredo, PII ou dados de empregador. O código ainda não foi publicado em GitHub nem hospedado em domínio.

**Ordem recomendada:** Atlas real primeiro; começar discovery e avaliação Veritas em paralelo, mas só executar experimentos reais quando fontes, autorização e desenho estiverem prontos. Product Science e Execution devem avançar após os gates necessários, não simplesmente por um cronograma arbitrário.

## v0.4 status and next release gates

Completed locally: capped portfolio studio, quarterly evidence registry, interacted ANCOVA, independent execution policy holdout, persistent B3 journal, conservative overlapping price archive and Docker configuration. Browser and statistical checks pass; external Docker build, live history, actual LLM benchmark, real experiments and market replay remain open. Prioritize **a licensed real historical B3 dataset and an untouched empirical protocol** before expanding visual features. Next, ingest CVM filings with publication dates and benchmark a real model, then validate product and execution models against authorized data. No hosted or background job has been started on the user's behalf.


## v0.10 — gates before a public portfolio release

- Completed locally: fixed-calendar unit-level audit, missing-outcome identification and simultaneous bounds, SHA-256 allocation verification, normalized B3 research integrity and readiness API.
- P0: authorized external data and collection validation; independently retained product assignment census and plan; live empirical results, no synthetic substitution.
- P1: independent Veritas benchmark with actual LLM, CVM official files and an untouched question set; Execution Lab real licensed replay; secure-origin Safari/iOS and persistent storage tests.
- P2: security review, source licensing, documented CI run and public deployment without private data. Do not publish a private data cache or a research service exposed to the internet.
