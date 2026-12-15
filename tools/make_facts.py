"""Curated facts from public company releases, not a scraped or exhaustive dataset."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P25='https://agencia.petrobras.com.br/w/negocio/lucro-l%C3%ADquido-da-petrobras-alcan%C3%A7a-r-110-bilh%C3%B5es-em-2025'
P24='https://agencia.petrobras.com.br/pt/w/negocio/petrobras-lucra-r-36-6-bilhoes-em-2024'
V25='https://vale.com/w/vale-releases-2025-annual-report-highlighting-progress-in-safety-sustainability-and-value-creation?assetEntryId=11985529'
rows=[]
def add(company,year,metric,value,unit,url,source,location):
    published_at='2026-03-06' if url==P25 else '2025-02-26' if url==P24 else '2026-04-15' if url==V25 else None
    rows.append(dict(published_at=published_at, period_end=f'{year}-12-31', id=f'{company.lower()}-{year}-{metric}',company=company,year=year,metric=metric,value=value,unit=unit,url=url,source=source,location=location,scope='annual company release; reported rounded amount',kind='public_fact'))
for year,url,source,items in [(2025,P25,'Agência Petrobras — resultado anual 2025, publicado em 06/03/2026', [('net_income',110.1,'BRL bn','Opening paragraph'),('net_income_exclusive',100.9,'BRL bn','Financial result, excluding exclusive events'),('operating_cash',200,'BRL bn','Operating cash flow paragraph'),('capex',112.9,'BRL bn','Investimentos'),('ebitda_exclusive',244.3,'BRL bn','Financial result, excluding exclusive events'),('gross_debt',69.8,'USD bn','Gross debt paragraph')]),(2024,P24,'Agência Petrobras — resultado anual 2024, publicado em 26/02/2025',[('net_income',36.6,'BRL bn','Opening paragraph'),('net_income_exclusive',103,'BRL bn','Result excluding exclusive events'),('operating_cash',204,'BRL bn','Opening paragraph'),('capex',91,'BRL bn','Opening paragraph')])]:
    for m,v,u,l in items:add('PETROBRAS',year,m,v,u,url,source,l)
for m,v in [('revenue',38.4),('adjusted_ebitda',15.5),('recurring_fcf',4.8)]:add('VALE',2025,m,v,'USD bn',V25,'Vale — release do relatório anual 2025','Financial performance highlights')
(ROOT/'data/facts.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
