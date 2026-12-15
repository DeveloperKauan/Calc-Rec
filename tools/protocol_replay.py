"""Method-matched retrospective replay of the already frozen prospective rule.
Uses the original engine, not a re-fitted model. Historical mirror only.
No future observations in signals; no point-in-time claim, no new holdout.
"""
from __future__ import annotations
import argparse, csv, hashlib, io, json, math, statistics
from pathlib import Path
from market_data import digest
from nefin_market import validate, BLOB
from prospective import PROTOCOL, engine_sha, forecast, outcomes, verify, required_months, drawdown

R=Path(__file__).resolve().parents[1]
POLICIES=tuple(PROTOCOL['policies'])


def load_frozen(root=R):
    d=json.loads((root/'data/nefin-market-monthly.json').read_text())
    raw=(root/'data/nefin-market-monthly-2001-2026.csv').read_bytes()
    h=hashlib.sha256(raw).hexdigest()
    if d['kind']!='nefin_mirror_frozen' or d['blob_sha1']!=BLOB or h!=d['csv_sha256']:
        raise ValueError('Frozen source identity/hash mismatch')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if reader.fieldnames!=['period','market','cash','days']:raise ValueError('Unexpected CSV schema')
    rows=[{'period':x['period'],'market':float(x['market']),'cash':float(x['cash']),'days':int(x['days'])} for x in reader]
    if rows!=d['rows']:raise ValueError('Frozen CSV and JSON differ')
    validate(rows,'2026-09')
    return d,rows,h


def metrics(records):
    n=len(records)
    if n<2:raise ValueError('At least two months required')
    out={}
    for k in POLICIES:
        xs=[r['returns'][k] for r in records]
        cs=[r['returns']['cash'] for r in records]
        gross=math.prod(1+x for x in xs);exc=[a-b for a,b in zip(xs,cs)]
        out[k]={'compound':gross-1,'cagr':gross**(12/n)-1,'vol_annual':statistics.stdev(xs)*math.sqrt(12),'month_end_drawdown':drawdown(xs),'mean_monthly_excess_cash':statistics.mean(exc),'months_above_cash':sum(x>0 for x in exc),'terminal_multiple':gross}
    return {'n':n,'first':records[0]['period'],'last':records[-1]['period'],'policies':out,'mean_weight':statistics.mean(r['weight'] for r in records),'mean_monthly_difference_vs_market':statistics.mean(r['returns']['risk']-r['returns']['market'] for r in records)}


def replay(rows):
    validate(rows, '2026-09')
    records=[]
    for t in range(25,len(rows)):
        h=rows[t-25:t-1]
        r=rows[t]
        if [x['period'] for x in h]!=required_months(r['period']):raise ValueError('Lag mismatch')
        w=forecast(h)['weight']
        records.append({'period':r['period'],'history_first':h[0]['period'],'history_last':h[-1]['period'],'weight':w,'forecast_vol':forecast(h)['vol_annual'],'returns':outcomes(w,r)})
    return records


def report(root=R):
    d,rows,h=load_frozen(root)
    receipt=json.loads((root/'data/prospective-registration.json').read_text())
    verify(receipt['events'])
    if len(receipt['events'])!=1:raise ValueError('Expected original INIT receipt')
    records=replay(rows)
    by={}
    for rec in records:by.setdefault(rec['period'][:4],[]).append(rec)
    cohorts=[];partial=[]
    for y,recs in by.items():
        if len(recs)==12 and recs[0]['period']==y+'-01' and recs[-1]['period']==y+'-12':
            m=metrics(recs);cohorts.append({'year':int(y),'returns':{k:v['compound'] for k,v in m['policies'].items()},'risk_minus_cash':m['policies']['risk']['compound']-m['policies']['cash']['compound'],'risk_minus_market':m['policies']['risk']['compound']-m['policies']['market']['compound'],'mean_weight':m['mean_weight']})
        else:partial.append({'year':int(y),'n':len(recs),'first':recs[0]['period'],'last':recs[-1]['period']})
    windows=[]
    for i in range(len(records)-11):
        w=records[i:i+12];a={k:math.prod(1+r['returns'][k] for r in w)-1 for k in POLICIES}
        windows.append({'first':w[0]['period'],'last':w[-1]['period'],'risk_minus_cash':a['risk']-a['cash'],'risk_minus_market':a['risk']-a['market']})
    # All windows included, overlap explicitly noted: never treat as independent trials.
    def summary(key):
        ws=sorted(windows,key=lambda r:r[key]);return {'positive':sum(w[key]>0 for w in ws),'negative':sum(w[key]<0 for w in ws),'zero':sum(w[key]==0 for w in ws),'median':statistics.median(w[key] for w in ws),'worst':ws[0],'best':ws[-1]}
    return {'schema':1,'kind':'RETROSPECTIVE_METHOD_MATCHED_NOT_PROSPECTIVE','source':d['source'],'source_blob_sha1':d['blob_sha1'],'source_csv_sha256':h,'rows_sha256':digest(rows),'receipt_head_sha256':receipt['events'][0]['hash'],'engine_sha256':engine_sha(),'protocol':PROTOCOL,'coverage':{'input_n':len(rows),'burn_in_months':25,'first':records[0]['period'],'last':records[-1]['period'],'n':len(records)},'full':metrics(records),'calendar_years':cohorts,'partial_years':partial,'rolling_12m':{'n':len(windows),'risk_minus_cash':summary('risk_minus_cash'),'risk_minus_market':summary('risk_minus_market'),'overlapping':True},'records':records,'warnings':['Reutiliza a mesma amostra histórica conhecida; não é holdout novo, experimento prospectivo ou teste de significância.','Base espelhada e agregada, não autenticada contra o bruto oficial; vintages disponíveis na época não foram recuperadas.','Mesma regra RMS24, defasagem e custos de entrada/saída do protocolo congelado, sem selecionar parâmetros.','Cada mês começa e termina em caixa; resultados diferem da contabilidade de carteira contínua do backtest NEFIN anterior.','Janelas móveis de 12 meses se sobrepõem: proporções descritivas, não probabilidades nem observações independentes.','Proxy acadêmico, não uma carteira investível; sem impostos, spread, slippage adicional ou capacidade.']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=R/'data/protocol-replay.json');a=p.parse_args();r=report();a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in r.items() if k not in ('records','calendar_years')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
