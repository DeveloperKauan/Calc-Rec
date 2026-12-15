# Decision Systems Lab v0.8 — Research Integrity

**Registro local e release: 02/12/2026.** Protótipo de pesquisa quantitativa, inteligência financeira, experimentação e microestrutura. Não é serviço de investimentos, produto implantado ou recomendação de negociação. Esta versão preserva os 12 ambientes da v0.7; prioriza qualidade da inferência e rastreabilidade em vez de quantidade de funcionalidades.

## 1. Mudanças e decisões de projeto

- Protocolo prospectivo independente, fixado antes do período estudado. Sem reconstruir sinais perdidos. O objetivo primário é comparar desempenho líquido simulado com o caixa; não maximizar um backtest retrospectivo.
- Registro SQLite transacional de eventos, encadeado por SHA-256, com validação estrutural e semântica do protocolo e dos cálculos. Fonte original preservada por hash e versões identificadas separadamente.
- Importação de demonstrações CVM por versão e data de recebimento, com recusa de ausência de versão elegível. O estágio exige revisão humana e não altera automaticamente o corpus financeiro.
- Veritas: reconhecimento de ordem dos operandos, separação de métricas próximas, recusa de operações/escala incompatíveis, validação de intenção estruturada e datas de publicação corrigidas.
- Painel prospectivo na rota NEFIN, sem novas telas ou serviços externos no HTML offline. Exportação do registro completo; dados offline identificados como congelados.

Escolhi o horizonte de 12 meses, a volatilidade-alvo de 12%, o estimador RMS24, a defasagem mensal e o custo de 10 bps por lado para construir um protocolo simples, auditável e fixo, não por evidência de superioridade. Não foram parâmetros aprovados individualmente pelo usuário. O experimento é hipotético, e o indicador escolhido não é uma previsão de retorno ou de probabilidade de lucro.

## 2. Protocolo prospectivo congelado

### Registro inicial

- Início do estudo: janeiro de 2027. Último mês: dezembro de 2027.
- Evento INIT local: `2026-12-02T12:49:30.560097+00:00`.
- Cabeça da cadeia SHA-256: `ccadb89c7693070145bc2a32e5ab72831a7af68f3809570072903c9a59f3c4de`.
- SHA-256 do motor: `5553bb12dd61f9c104cae0a3cbf95d5ac3d3c746fc899bb640147180f195c1e4`.
- Arquivo: `data/prospective-registration.json`. Um evento de registro, zero previsões e zero resultados. Verificação em `reports/prospective-verification-v08.json`.
- Um hash local e a hora do computador não provam publicação independente nem impedem que alguém com acesso aos arquivos reescreva toda a cadeia. Para uma avaliação externamente defensável, exportar e ancorar a cabeça da cadeia em um registro externo independente antes do mês previsto. Este projeto não fez essa publicação. O hash do motor amarra a especificação à implementação distribuída.

### Método matemático

Para o mês t, considerar os 24 retornos mensais de mercado e caixa de t-25 até t-2. A previsão é `sigma = sqrt(12 * max(mean((r_market - r_cash)^2), 1e-8))`. O peso de exposição é `w = min(1, 0.12/sigma)`. Sem alavancagem ou posição vendida. É uma aproximação de volatilidade anualizada baseada na raiz da média quadrática dos excessos, não uma previsão de desvio-padrão condicional validada em produção. Os retornos de mercado são o prêmio de mercado mais taxa livre de risco do NEFIN, compostos diariamente para a frequência mensal. São proxies acadêmicos, não ativos diretamente investíveis.

Cada mês é uma operação de papel independente, partindo e terminando em caixa. Com custo unilateral c=0,001, retorno líquido:

`A = 1 - c*w`

`r_net = A*(w*(1+r_market)+(1-w)*(1+r_cash)) - c*A*w*(1+r_market) - 1`

Comparadores usam a mesma convenção: w=1 (mercado), w=0,6 (60/40), w=0 (caixa). O custo de entrada incide sobre o notional-alvo, o de saída sobre a perna de risco efetivamente investida. Não considera tributos, custos de financiamento, slippage adicional, spread, capacidade ou liquidez realizável. Não é a contabilidade de uma carteira contínua com rebalanceamento líquido.

O motor só aceita sinais no mês imediatamente anterior ao mês-alvo (fuso America/Sao_Paulo), usando fonte oficial validada até t-2. Se a janela passar, o mês é marcado como perdido. Não completar previsões retrospectivamente. A primeira observação do retorno mensal é fixada; revisões posteriores são eventos distintos. Não substituir o resultado observado inicialmente. A avaliação final exige 12 meses completos e o encerramento da janela. Métrica primária: média das diferenças mensais líquidas entre a política de risco e caixa; secundárias: diferença contra mercado, riqueza composta, drawdown observado em fins de mês. Apenas descrição, sem teste de significância ou conclusão de habilidade com n=12.

### Estado real e execução

O histórico congelado disponível para pesquisa retrospectiva permanece até agosto de 2026; o CSV oficial consultado por documentação ainda indicava cobertura parcial de setembro. O sinal para janeiro de 2027 requer novembro de 2026 completo. Não foi criado um sinal artificial. O painel registra `WAITING_FOR_HISTORY` no primeiro mês. A coleta direta falhou por resolução DNS neste ambiente. Não houve atualização nova de cotação, negociação, execução de ordens ou resultado prospectivo.

O serviço local inicializa a base privada a partir do registro distribuído, consulta a fonte em sua rotina e tenta avançar o protocolo a cada cinco minutos. A operação prospectiva automática requer o cache oficial com arquivo bruto íntegro; o histórico educacional congelado não é fonte de sinal. Não existe serviço em funcionamento permanente após esta entrega. A API somente leitura disponibiliza `/api/prospective` e `/api/prospective/export`. O HTML offline mostra a cópia de registro com sua data original, não o estado atualizado.

## 3. Evidências financeiras e importador CVM

O importador `tools/cvm_vintages.py` lê um ZIP DFP/ITR local de fonte autorizada. Relaciona o metadado da entrega e as demonstrações pela empresa, CNPJ, data de referência e versão. Escolhe a maior versão elegível pela data de recebimento, exige período exato e demonstração consolidada e valida escala/moeda e unicidade. DRE e DFC exigem início de período informado para distinguir trimestre, exercício e valores acumulados. Resultados em BRL com conversão decimal; hashes dos arquivos e do ZIP. Não escolhe automaticamente a semântica de uma conta, não reconstrói trimestre por subtração de períodos e não transforma números reportados em métricas ajustadas. Ausência de uma versão histórica no ZIP não autoriza usar a atual.

`DT_RECEB` é data de recebimento da entrega, não prova de horário de divulgação pública nem garantia de uma coleção completa de versões históricas. O estágio `STAGED_REQUIRES_REVIEW` requer conferir a definição da conta, a fonte original, eventuais reapresentações e a data pública antes de integrar ao Veritas. Os testes executados usam arquivos ZIP de teste; o arquivo real da CVM não foi baixado (DNS). Não afirmar que existe uma base contábil point-in-time real completa.

O Veritas preserva seu corpus financeiro curado anterior. A data de publicação do resultado de 2024 da Petrobras foi corrigida para 26/02/2025, com base na Agência Petrobras. As razões Capex/FCO e FCO/Capex no exercício 2025 são respectivamente 56,45% e 177,15% para os números curados de R$ 112,9 e 200 bilhões. O motor semântico não é um LLM geral: aceita um conjunto limitado de intenções e realiza cálculo determinístico. Recusa termos conflitantes, perguntas não suportadas e ambiguidades explícitas; ainda é possível haver perguntas em linguagem natural fora da cobertura dos testes. O adaptador de LLM não foi executado com um modelo externo.

## 4. Preservação de fontes

O coletor NEFIN arquiva os bytes originais do CSV oficial em `data/nefin-raw/<sha256>.csv` quando a coleta é bem-sucedida. Deduplicação por conteúdo; limite de 512 MB; falhas de rede ou de integridade não substituem silenciosamente versões válidas. A origem, cobertura, hash do bruto e hash das linhas normalizadas são registrados. O cache de coleta antigo sem bruto pode ser usado para estudos retrospectivos, mas não é suficiente para a rotina automática de registro de novos sinais. Hash não autentica o conteúdo perante terceiros nem prova sua data de publicação. A conferência do calendário de pregões ainda é aproximada. As fontes e o cache privado precisam de backup e revisão de licenças antes de distribuição pública.

## 5. Evidências de testes desta release

| Verificação executada | Resultado | Evidência |
|---|---:|---|
| Testes JavaScript | 197/197 | reports/node-test-v08.txt |
| Testes Python | 108/108 | reports/python-test-v08.txt |
| Rotas/dispositivos Chromium (12 x 2) | 24 | reports/browser-test-v08.txt |
| Fluxos integrados de navegador | 6 | reports/browser-test-v08.txt |
| Regressões de navegador v0.7 | 10 | reports/browser-v07-regression-v08.txt |
| Verificações novas de navegador v0.8 | 6 | reports/browser-v08-targeted.txt |
| HTTP loopback real | status/export 200 | reports/http-service-v08.txt |
| Registro congelado | cadeia de 1 evento verificada | reports/prospective-verification-v08.json |
| Regressão legada Veritas | 34/34 | reports/demo-run-v08.txt |

Total de 305 testes computacionais e 46 verificações distintas de interface/integração (não contar linhas duplicadas de log nem a regressão legada como testes computacionais adicionais). Incluem 17 testes do protocolo, 10 do importador CVM, 33 testes semânticos, testes de arquivo bruto e serviço. Cenários de ciclo de vida, dados de teste e simulações não integram o registro prospectivo real. Resultados e validações quantitativas de releases anteriores são históricos; não confundir seus relatórios com novas execuções independentes desta release.

A tentativa Chromium por origem HTTP real falhou por `net::ERR_BLOCKED_BY_ADMINISTRATOR`, embora requisições Python loopback aos endpoints tenham funcionado. Registro do erro: `reports/browser-http-v08.txt`. Persistência e exportação em origem HTTP do navegador não estão validadas; os testes de interface usaram armazenamento simulado onde necessário. Não houve validação Safari/iOS, execução de Docker, deployment público, integração efetiva com LLM, teste real de produto ou calibração real de microestrutura nesta etapa. Nenhuma alegação de melhora de desempenho em 100 vezes foi medida.

## 6. Reproduzir

```sh
python tools/build.py
node --test tests/*.test.js
python -m unittest discover -s tests -p 'test_*.py' -v
python tools/prospective.py verify --input data/prospective-registration.json
python tests/browser_test.py
python tests/browser_v07.py
python tests/browser_v08.py
python tests/browser_http_v08.py --service-only
```

Dependências de pesquisa e navegador nos respectivos requirements. CI inclui as verificações acima; a execução do workflow remoto ainda não foi demonstrada. Guia local em START_HERE.md. Preserve a versão do motor do protocolo e o registro original; não regenere o registro para ajustar retrospectivamente o modelo. Faça novos estudos com identificadores e protocolos independentes. Nunca comite credenciais, teses privadas ou caches brutos sem autorização.

## 7. Referências técnicas e fontes

- NEFIN/USP, Risk Factors: https://nefin.com.br/data/risk-factors/ ; CSV oficial: https://nefin.com.br/nefindata/risk-factors/nefin_factors.csv . O espelho educacional utilizado na v0.5 está identificado nos manifests daquela release; não é substituto para o arquivo oficial nesta avaliação.
- CVM, DFP: https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp ; ITR: https://dados.cvm.gov.br/dataset/cia_aberta-doc-itr . Consultar dicionários/metadados de cada arquivo e documento original.
- Agência Petrobras: https://agencia.petrobras.com.br/ ; publicação dos resultados de 2024, 26/02/2025. Consultar a fonte original e as demonstrações para decisões efetivas.
- B3: https://www.b3.com.br/ ; brapi: https://brapi.dev/ ; Banco Central: https://dadosabertos.bcb.gov.br/ . Integrações anteriores preservadas, não executadas com novos dados nesta etapa.
- Moreira & Muir, Volatility-Managed Portfolios: https://www.nber.org/papers/w22208 . Contexto de pesquisa, não replicação integral de sua estratégia.
- SQLite transactions: https://www.sqlite.org/lang_transaction.html . SHA-256: https://csrc.nist.gov/pubs/fips/180-4/upd1/final . Integridade local, não prova independente de publicação.

## 8. English portfolio case study

**Research Integrity: prospective financial decision systems.** I designed a constrained, preregistered paper-research protocol around Brazilian academic market factors, enforcing chronological data availability, a fixed objective, and auditable cost accounting. The pipeline separates frozen historical evidence from new official snapshots and prevents retroactive forecast insertion. A transaction-protected hash chain preserves first observations and later revisions; independent timestamp anchoring remains necessary. I also built a conservative filing-vintage staging tool and strengthened financial question interpretation with deterministic, evidence-grounded ratio calculations. The release passed 305 computational tests and 46 browser checks. No live forecast, real CVM archive ingestion, real external LLM evaluation or production deployment is claimed. The core contribution is research integrity and explicit uncertainty rather than a claim of alpha.

## 9. Gate de próximas melhorias

1. Obter histórico oficial autorizado e comparar os arquivos com o espelho congelado; validar calendários e revisões.
2. Ancorar externamente o protocolo e suas cabeças antes dos meses de avaliação; monitorar os meses perdidos sem preencher retrospectivamente.
3. Testar o importador em DFP/ITR reais e conferir datas públicas de disponibilização, versões e semântica contábil antes da inclusão no corpus.
4. Executar benchmark cego de um LLM real (precisão numérica, citação, abstention, custo, latência), com conjunto separado do desenvolvimento.
5. Validar um experimento consentido e calibrar a execução com dados autorizados de microestrutura.
6. Implantar com TLS, autenticação, política de backup, controles de acesso, testes HTTP/browser reais e Safari/iOS. Esses itens são pendências, não execução em segundo plano.
