"""Publish only CVM accounts (ODbL) and BCB SGS 11. Never copy the trading cache."""
from datetime import datetime, timedelta
from pathlib import Path
import argparse, json, hashlib, tempfile, os
from urllib.request import Request
from market_data import ROOT, today, get_cash, open_retry, atomic_json, need
from cvm_vintages import stage, FilingError

ISSUERS={'PETR4':9512,'VALE3':4170,'MGLU3':22470,'WEGE3':5410,
         'ABEV3':23264,'EMBR3':20087,'SUZB3':13986,'GGBR4':3980,'B3SA3':21610}
URL='https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_{}.zip'
OUT=ROOT/'data/public.json'

def extract(path,year,cutoff):
    rows={}
    for symbol,code in ISSUERS.items():
        end=f'{year}-12-31'
        try:
            v=stage(path,'dfp',code,end,cutoff,'dre',['3.01','3.11'],end,f'{year}-01-01')
        except FilingError as e:
            if str(e)=='No filing receipt eligible on cutoff date': continue
            raise
        a,b=v['accounts']
        need('RECEITA' in a['description'].upper() and 'CONSOLIDADO' in b['description'].upper(),'Account definition changed')
        rows[symbol]=dict(name=v['company'],code=code,doc=v['id_doc'],version=v['version'],
                          received=v['received_on'],year=year,accounts=[a,b])
    return dict(url=URL.format(year),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),rows=rows)

def collect(directory,asof,previous,offline=False):
    result={'schema':1,'asof':asof.isoformat(),'filings':{}}
    for year in range(max(2021,asof.year-5),asof.year):
        path=directory/f'{year}.zip'
        if not offline:
            with open_retry(Request(URL.format(year)),timeout=70) as r:
                raw=r.read(50_000_001)
                need(len(raw)<=50_000_000,'CVM size limit')
                path.write_bytes(raw)
        f=extract(path,year,result['asof'])
        for symbol,old in previous.get('filings',{}).get(str(year),{}).get('rows',{}).items():
            new=f['rows'].get(symbol)
            need(new and new['version']>=old['version'],'Missing or regressing filing')
            need(new['version']!=old['version'] or new==old,'Silent revision requires review')
        result['filings'][str(year)]=f
    cash=get_cash(asof-timedelta(days=45),asof-timedelta(days=1))
    need(max(cash['values'])>=max(previous.get('cash',{}).get('values',{'':0})),'Regressing SGS')
    result['cash']=cash
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--archives',type=Path,help='Read previously downloaded YYYY.zip files')
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        old=json.loads(OUT.read_text()) if OUT.exists() else {}
        result=collect(args.archives or Path(d),today(),old,bool(args.archives))
        atomic_json(OUT,result)
        print('CVM',[(y,len(f['rows'])) for y,f in result['filings'].items()],'SGS',max(result['cash']['values']))
