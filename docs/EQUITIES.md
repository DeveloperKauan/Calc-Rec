# Ações brasileiras · versão 0.12

[Abrir ITUB4](https://decision-systems-lab.rayo-da-vila-5801.chatgpt.site/?acao=ITUB4) · [Atualizações](https://github.com/DeveloperKauan/Calc-Rec/actions/workflows/daily.yml) · [Primeira execução](https://github.com/DeveloperKauan/Calc-Rec/actions/runs/49570616650) · [Base que ela publicou](https://github.com/DeveloperKauan/Calc-Rec/commit/8543688c06b0503e78c9c4564fbec3fc0d932777)

## Uso diário

Use a tecla **/** para buscar empresas por nome, ticker ou CNPJ. A estrela fixa o ativo no navegador. Abra **Comparar** e selecione até três pares. O gráfico usa pregões comuns. Uma ação pouco líquida pode reduzir a amostra de todos os pares. Confira as datas antes de comparar preços e múltiplos. A aba **Teses** preserva a cotação datada e as suas premissas. A aba **Fontes** mantém o coletor opcional, com cobertura própria.

Em **Explorar ações**, filtre por segmento, ordene e exporte o CSV. O arquivo contém os preços disponíveis em todas as páginas do filtro. Para usar preços pessoais, importe um CSV UTF-8 de até 200 KB com a primeira linha `ticker;data;preco` e linhas como `PETR4;2026-12-14;39,55`. Use a data efetiva do preço. A carga é atômica e recusa datas futuras ou anteriores à cotação da base, tickers desconhecidos, preços inválidos e linhas duplicadas. A importação substitui o lote pessoal anterior e vale só na aba. **Restaurar B3** ou recarregar remove os valores. O JSON da comparação separa `personal` de `stock` e inclui os indicadores calculados, as DFP, os insumos dos últimos 12 meses e os endereços e hashes das fontes.

## Cobertura medida em 15/12/2026

| Recorte | Quantidade |
|---|---:|
| Códigos pesquisáveis, incluindo históricos e sem negócio na janela | 481 |
| Papéis com preço em algum dos 253 pregões | 434 |
| Papéis com preço e resultado de 12 meses | 414 |
| Papéis negociados no pregão de 14/12, todos vinculados a CNPJ | 325 |
| Emissores distintos no cadastro final | 345 |
| Emissores com fluxo de 12 meses | 337 |
| Emissores com escala da quantidade de ações corroborada | 256 |

Os totais não são uma contagem oficial de empresas atualmente listadas. O universo combina negócios à vista em reais de ações e units com registros do FCA vinculados ao diretório de empresas da B3. Exclui ETFs, FIIs, direitos, opções, BDRs e o mercado fracionário separado. A série para cada código começa no ISIN vigente na última observação. Dez códigos históricos ficaram sem identificação inequívoca e aparecem só com o histórico de preço. Não use esse recorte retrospectivo para inferir o universo disponível em cada data.

## Como verificar os números

- O [coletor](../tools/equities.py) baixa COTAHIST da B3 e arquivos DFP, ITR, FCA e FRE da [CVM](https://dados.cvm.gov.br/organization/cia-aberta). Atribuição à Comissão de Valores Mobiliários. A extração dos dados da CVM é disponibilizada sob [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). O diretório suplementar é gerado por [directory.py](../tools/directory.py). O cruzamento usa CNPJ com zeros iniciais e evita resolver ambiguidades pelo nome comercial.
- Cotações usam D-1 ou anterior em São Paulo. A variação diária exige dois pregões adjacentes. O volume é financeiro, em reais. Os gráficos partem de um índice inteiro de base 10.000, com arredondamento. Não incluem ajuste por dividendos, bonificações, grupamentos ou desdobramentos. A queda de uma série pode refletir evento societário. O estudo Atlas usa um contrato de dados separado.
- Por CNPJ e encerramento, prevalece a última versão recebida até o corte. A DRE usa o maior intervalo acumulado disponível com o mesmo fim, preferindo consolidado e depois individual. Para fluxo anual móvel, somamos ao último ano completo o acumulado atual e subtraímos o mesmo período do ano anterior. Exigimos continuidade e mesmo escopo. Saldo patrimonial vem da última demonstração. A coleta incorpora reapresentações e não reconstitui as informações disponíveis a investidores no passado.
- Receita corresponde à conta 3.01, cujo significado varia por setor. As contas de lucro podem ser 3.09, 3.11 ou 3.13 conforme o plano de contas. O lucro atribuível usa a abertura da controladora. Quando zerada ou ausente com lucro consolidado diferente de zero, busca-se a DRE individual do mesmo período e documento. Consulte `ownerScope`. O ROE usa lucro atribuível e patrimônio da controladora ao fim do período. O ROA usa resultado líquido e ativo total final. A dívida parcial considera as contas 2.01.04 e 2.02.01 identificadas como empréstimos, menos caixa 1.01.01. Não equivale à dívida líquida ajustada informada por cada companhia.
- A quantidade integralizada menos tesouraria é comparada ao capital emitido no FRE. Aceitamos a escala 1 ou 1.000 quando o resultado está entre 85% e 103% do total emitido. É uma verificação de ordem de grandeza. Ações em circulação no fim do período não substituem a média ponderada do LPA contábil. LPA e VPA estimados pressupõem direitos econômicos iguais e consideram fatores explícitos para units. O traço indica indisponibilidade, ausência de escala confiável ou denominador não positivo. Preços de datas diferentes dos balanços podem incluir eventos posteriores.

## Operação e evidências

A agenda pede uma execução às horas pares UTC, no minuto 23. O GitHub pode atrasar execuções. O coletor bloqueia queda relevante de cobertura, retrocesso de data ou versão, calendário inválido e fechamento duplicado. Uma falha preserva o arquivo publicado. O navegador consulta o GitHub na abertura, no botão de atualização e a cada duas horas. Se a rede falhar, permanece a base carregada. O horário da consulta não altera a data do negócio. A brapi pode fornecer uma cotação adicional para os ativos de demonstração. O terminal não requer token. Não há cotação intradiária universal garantida.

O arquivo de lançamento `data/equities.json.gz` teve SHA-256 `295ef30ba8739ab38ea95e72b5facdf7343de60b8b6fc350f1a276e83ab4c3f7`. O deploy do código [e5a833f](https://github.com/DeveloperKauan/Calc-Rec/commit/e5a833f457bbfda07445f97dff321487111ab879) foi verificado por comparação de todos os 37 scripts do build com os retornados no endereço público. Os três motores executaram o HTML recebido com uma reprodução local da resposta gzip do GitHub.

```sh
python tools/build.py
python -m unittest discover -s tests -p test_equities.py
for engine in chromium firefox webkit
do
  ENGINE=$engine python tests/browser_daily.py
done
```

O [teste de integridade](../tests/test_equities.py) reconstrói todos os fluxos móveis e verifica escalas, calendário, classes, units e rejeição de bases incompatíveis. O [teste de interface](../tests/browser_daily.py) cobre filtros, importação válida e rejeitada, restauração, quatro ativos, teclado no gráfico, JSON, favoritos e teses em 320, 390 e 1.440 px.
