"""Check reported unadjusted prices against a B3 daily COTAHIST file privately."""
from datetime import date,datetime
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from urllib.request import Request
import json,sys
from market_data import BRT,BRAPI,DEMO,open_retry,http_json,result_data,need,today

def parse(raw,session,symbols):
    with ZipFile(BytesIO(raw)) as z:
        need(len(z.infolist())==1 and z.infolist()[0].file_size<50_000_000,'Unexpected ZIP')
        lines=z.read(z.infolist()[0]).decode('latin1').splitlines()
    stamp=session.strftime('%Y%m%d')
    need(lines[0].startswith('00COTAHIST') and lines[-1].startswith('99COTAHIST') and stamp in lines[0],'Header mismatch')
    closes={}
    for line in lines[1:-1]:
        need(len(line)==245 and line[:10]=='01'+stamp,'Day or width mismatch')
        ticker=line[12:24].strip()
        if ticker not in symbols or line[10:12]!='02' or line[24:27]!='010': continue
        need(ticker not in closes and line[52:56].strip()=='R$' and int(line[210:217])==1,'Duplicate, currency or quotation factor')
        closes[ticker]=int(line[108:121])
    need(set(closes)==set(symbols),'Missing cash-market ticker')
    return closes

def audit(session,archive=None):
    need(session<today(),'Completed day required')
    url='https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_D'+session.strftime('%d%m%Y')+'.ZIP'
    if archive:
        with open(archive,"rb") as f:raw=f.read(10_000_001)
    else:
        with open_retry(Request(url,headers={"User-Agent":"DecisionSystemsLab research"}),timeout=30) as r:raw=r.read(10_000_001)
    need(len(raw)<=10_000_000,'Archive too large')
    official=parse(raw,session,DEMO)
    def compare(t):
        data,h=http_json(BRAPI+'historical',dict(symbols=t,range='3mo',interval='1d',sortOrder='asc'))
        rows=[x for x in result_data(data,t)['historicalDataPrice'] if datetime.fromtimestamp(x['date'],BRT).date()==session]
        need(len(rows)==1 and Decimal(str(rows[0]['close']))*100==official[t],'Price mismatch '+t)
        return dict(ticker=t,matched=True,adjustment_pending=rows[0]['adjustedClose'] is None,hash=h)
    with ThreadPoolExecutor(2) as pool:
        return dict(url=url,date=session.isoformat(),archive_sha256=sha256(raw).hexdigest(),checks=list(pool.map(compare,DEMO)))
if __name__=='__main__':print(json.dumps(audit(date.fromisoformat(sys.argv[1]),*sys.argv[2:]),indent=2))
