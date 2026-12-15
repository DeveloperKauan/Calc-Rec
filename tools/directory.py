"""Resolve conflicting prefixes conservatively from the listed companies directory."""
import base64,json,re,sys
from collections import defaultdict
from pathlib import Path
from market_data import ROOT,open_retry,need
URL='https://sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall/GetInitialCompanies/'
def page(i):
    if len(sys.argv)>1:return json.loads((Path(sys.argv[1])/f'b3{i}.json').read_text())
    query=json.dumps(dict(language='pt-br',pageNumber=i,pageSize=120,company=''),separators=(',',':'))
    with open_retry(URL+base64.b64encode(query.encode()).decode(),timeout=70) as f:return json.load(f)
def directory():
    data=defaultdict(set)
    first=page(1)
    for n in range(1,first['page']['totalPages']+1):
        p=page(n) if n!=1 else first
        need(p['page']['pageNumber']==n and p['results'],'Bad B3 directory page')
        for row in p['results']:
            k=row['issuingCompany'];c=row['cnpj'].zfill(14)
            if row['type']=='1' and row['status']=='A' and re.fullmatch('[A-Z0-9]{4}',k) and c.isdigit() and int(c):
                data[k].add((c,row['segment']))
    result={k:list(v)[0] for k,v in data.items() if len(v)==1}
    need(len(result)>300,'Incomplete directory')
    return result
if __name__=='__main__':
    (ROOT/'data/issuers.json').write_text(json.dumps(directory(),ensure_ascii=False,sort_keys=True,indent=1)+'\n')
