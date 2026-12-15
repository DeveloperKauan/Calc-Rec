"""Curated release facts, explicitly period- and definition-scoped. No live scraping."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
P='https://agencia.petrobras.com.br/w/negocio/petrobras-registra-lucro-l%C3%ADquido-de-r-39-8-bilh%C3%B5es-no-terceiro-trimestre-de-2026'
V='https://vale.com/pt/confira-os-resultados-financeiros-do-3t26'
rows=[]
for c,source,url,pub,items in [
 ('PETROBRAS','Agência Petrobras — 3T26',P,'2026-11-10',[
 ('net_income',39.8,'BRL bn','Lucro líquido reportado'),('net_income_exclusive',47.9,'BRL bn','Lucro líquido sem eventos exclusivos'),('adjusted_ebitda',85.8,'BRL bn','EBITDA ajustado'),('ebitda_exclusive',94.5,'BRL bn','EBITDA ajustado sem eventos exclusivos'),('operating_cash',61.8,'BRL bn','Fluxo de caixa operacional'),('investment',33,'BRL bn','Investimentos reportados'),('gross_debt',70,'USD bn','Dívida bruta no fim do período'),('net_debt',57.8,'USD bn','Dívida líquida no fim do período'),('approved_distributions',15.3,'BRL bn','Dividendos e JCP aprovados para o período')]),
 ('VALE','Vale — resultados financeiros 3T26',V,'2026-10-29',[
 ('proforma_ebitda',3.5,'USD bn','EBITDA proforma consolidado'),('investment',1.3,'USD bn','Investimentos reportados'),('recurring_fcf',1.4,'USD bn','Fluxo de caixa livre recorrente'),('total_fcf',2.2,'USD bn','Fluxo de caixa livre total'),('expanded_net_debt',16.4,'USD bn','Dívida líquida expandida no fim do período')])]:
 for m,v,u,l in items:
  rows.append(dict(id=f'{c.lower()}-2026Q3-{m}',company=c,year=2026,quarter=3,period='2026Q3',period_start='2026-07-01',period_end='2026-09-30',published_at=pub,metric=m,value=v,unit=u,url=url,source=source,location=l,scope='Quarterly company release; rounded reported values. Debt metrics are period-end stocks, not quarterly flows.',kind='public_fact'))
(R/'data/quarters.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
