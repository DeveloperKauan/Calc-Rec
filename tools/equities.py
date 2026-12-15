"""Build a dated, issuer-linked Brazilian cash-equity research snapshot."""
import argparse, csv, gzip, hashlib, io, json, os, re, tempfile, zipfile
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.request import Request
from market_data import open_retry, today, ROOT, need

CVM='https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/{}/DADOS/{}_cia_aberta_{}.zip'
B3='https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{}.ZIP'
OUT=ROOT/'data/equities.json.gz'
TICKER=re.compile(r'(?=[A-Z0-9]*[A-Z])[A-Z0-9]{4}(?:[345678]B?|11|55)')
UNITS={'ALUP11':3,'BPAC11':3,'BRBI11':3,'ENGI11':5,'IGTI11':3,'KLBN11':5,'SANB11':2,'SAPR11':5,'TAEE11':3}
def digits(s):return re.sub(r'\D','',s)
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def download(pair):
    path,url=pair
    if path.exists():return
    with open_retry(Request(url,headers={'User-Agent':'DecisionSystemsLab/1 research'}),timeout=115) as r, path.open('wb') as f:
        while block:=r.read(1048576):
            need(f.tell()+len(block)<=200_000_000,'Archive size limit')
            f.write(block)

def records(z,part):
    names=[n for n in z.namelist() if re.search('^.+_cia_aberta_'+part+r'\d{4}\.csv$',n,re.I)]
    need(len(names)==1 and z.getinfo(names[0]).file_size<320_000_000,'Invalid member '+part)
    with z.open(names[0]) as f:
        reader=csv.DictReader(io.TextIOWrapper(f,encoding='latin1'),delimiter=';')
        for row in reader:
            if None in row or None in row.values():raise ValueError('Malformed CVM row')
            yield row

def registry(path,asof):
    mapping=defaultdict(set);companies={}
    with zipfile.ZipFile(path) as z:
        for r in records(z,'geral_'):
            if r['Data_Referencia']>asof:continue
            c=digits(r['CNPJ_Companhia'])
            companies[c]=[r['Nome_Empresarial'],r['Setor_Atividade'],r['Codigo_CVM']]
        for r in records(z,'valor_mobiliario_'):
            if not r['Valor_Mobiliario'].startswith(('Ações Ordin','Ações Pref','Units')):continue
            if r['Data_Referencia']>asof or r['Data_Inicio_Negociacao']>asof or (r['Data_Fim_Negociacao'] and r['Data_Fim_Negociacao']<=asof):continue
            t=r['Codigo_Negociacao'].strip().upper()
            if TICKER.fullmatch(t) and r['Sigla_Entidade_Administradora']=='B3':
                mapping[t].add(digits(r['CNPJ_Companhia']))
    return mapping,companies

def prices(paths,asof):
    by=defaultdict(dict);meta={};sessions=set()
    for path in paths:
        with zipfile.ZipFile(path) as z:
            need(len(z.filelist)==1 and z.filelist[0].file_size<2500000000,'Invalid COTAHIST ZIP')
            with z.open(z.filelist[0]) as f:
                need(f.readline().startswith(b'00COTAHIST'),'Invalid B3 header')
                for line in f:
                    if line.startswith(b'99COTAHIST'):break
                    if line[24:27]!=b'010' or line[39:42].strip() not in (b'ON',b'PN',b'PNA',b'PNB',b'PNC',b'PND',b'UNT'):continue
                    need(len(line.rstrip(b'\r\n'))==245,'Invalid B3 width')
                    t=line[12:24].decode().strip()
                    if not TICKER.fullmatch(t):continue
                    dt=line[2:10].decode()
                    if dt>=asof.replace('-',''):continue
                    if line[52:56].strip()!=b'R$':continue
                    price=int(line[108:121]);factor=int(line[210:217])
                    need(price>0 and factor>0 and dt not in by[t],'Invalid or duplicate close '+t+' '+dt)
                    isin=line[230:242].decode().strip()
                    by[t][dt]=(round(price/factor,6),isin)
                    sessions.add(dt)
                    if dt>meta.get(t,[''])[0]:
                        meta[t]=[dt,line[27:39].decode('latin1').strip(),line[39:42].decode().strip(),isin,int(line[170:188])/100]
                else:raise ValueError('Incomplete B3 file')
    days=sorted(sessions)[-253:]
    need(len(days)>245,'Insufficient market history')
    return by,meta,days

def statement(path,kind,asof,ids):
    selected={};data=defaultdict(dict);caps={}
    with zipfile.ZipFile(path) as z:
        for r in records(z,''):
            c=digits(r['CNPJ_CIA']);end=r['DT_REFER'];v=int(r['VERSAO'])
            if c not in ids or not end<=r['DT_RECEB']<=asof:continue
            if v>selected.get((c,end),[0])[0]:
                selected[c,end]=[v,int(r['ID_DOC']),r['DT_RECEB'],r['CD_CVM'],r['DENOM_CIA']]
        for r in records(z,'composicao_capital_'):
            k=digits(r['CNPJ_CIA']),r['DT_REFER']
            if k in selected and int(r['VERSAO'])==selected[k][0]:
                if r['QT_ACAO_TOTAL_CAP_INTEGR'].isdigit() and r['QT_ACAO_TOTAL_TESOURO'].isdigit():
                    n=int(r['QT_ACAO_TOTAL_CAP_INTEGR'])-int(r['QT_ACAO_TOTAL_TESOURO'])
                    if n>0:caps[k]=n
        for scope in ('con','ind'):
            for section,keys in [('DRE',{'3.01','3.03','3.05','3.09','3.09.01','3.11','3.11.01','3.13','3.13.01'}),('BPA',{'1','1.01','1.01.01'}),('BPP',{'2.01','2.01.04','2.02.01','2.03','2.03.09','2.07','2.07.01','2.07.09','2.08','2.08.09'})]:
                for r in records(z,section+'_'+scope+'_'):
                    a=r['CD_CONTA']
                    if a not in keys or r['ORDEM_EXERC']!='ÚLTIMO' or r['DT_FIM_EXERC']!=r['DT_REFER']:continue
                    end=r['DT_REFER'];k=digits(r['CNPJ_CIA']),end
                    if k not in selected or int(r['VERSAO'])!=selected[k][0] or r['CD_CVM']!=selected[k][3]:continue
                    if r['MOEDA'] not in ('REAL','REAIS','BRL') or r['ESCALA_MOEDA'] not in ('MIL','UNIDADE'):continue
                    start=r.get('DT_INI_EXERC','')
                    if start and (start>end or start[-2:]!='01'):continue
                    key=(k,scope,start)
                    val=Decimal(r['VL_CONTA'].replace(',','.'))*(1000 if r['ESCALA_MOEDA']=='MIL' else 1)
                    need(val.is_finite() and abs(val)<10**18,'Invalid value')
                    data[key][a]=(int(val),r['DS_CONTA'].lower()) if a not in data[key] else (None,'duplicate')
    out={}
    for (k,scope,start),flow in sorted(data.items()):
        if not start or k in out:continue
        balance=data.get((k,scope,''),{})
        f={**flow,**balance}
        def num(a,term=''):
            n,name=f.get(a,(None,''))
            return n if term in name else None
        key=next((a for a in ('3.09','3.11','3.13') if 'lucro' in f.get(a,(0,''))[1] and 'período' in f[a][1] and 'descontinuad' not in f[a][1]),'')
        profit=num(key,'lucro')
        if profit is None:continue
        equity=next((num(a,'patrimônio líquido') for a in ('2.03','2.07','2.08') if num(a,'patrimônio líquido') is not None),None)
        minority=next((num(a,'não control') for a in ('2.03.09','2.07.09','2.08.09') if num(a,'não control') is not None),None)
        parent_eq=equity if scope=='ind' else num('2.07.01','controlador')
        if scope=='con' and equity is not None and minority is not None:parent_eq=equity-minority
        parent=profit if scope=='ind' else num(key+'.01','controladora')
        basis=scope
        if scope=='con' and profit and parent in (0,None):
            individual=data.get((k,'ind',start),{})
            parent=next((v for a,(v,title) in individual.items() if a in ('3.09','3.11','3.13') and 'lucro' in title and 'período' in title and v),None)
            basis='ind' if parent else None
        if not num('1','ativo total'):continue
        short=num('2.01.04','empréstimos');long=num('2.02.01','empréstimos')
        debt=short+long if short is not None and long is not None else None
        v,doc,received,code,name=selected[k]
        out[k]=dict(start=start,end=k[1],scope=scope,v=v,doc=doc,received=received,
            profitCode=key,rev=num('3.01','receita'),gross=num('3.03','resultado bruto'),ebit=num('3.05','resultado financeiro'),
            net=profit,owner=parent,ownerScope=basis,equity=equity,book=parent_eq,assets=num('1','ativo total'),
            cash=num('1.01.01','caixa'),debt=debt,current=num('1.01','ativo circulante'),
            due=num('2.01','passivo circulante'),shares=caps.get(k),line=flow.get('3.01',(0,''))[1][:90],
            cvm=code,name=name,kind=kind)
    return out

def trailing(series):
    if not series:return None
    latest=series[-1]
    def annual(r):return 360<=(date.fromisoformat(r['end'])-date.fromisoformat(r['start'])).days<=370
    if annual(latest):return dict(latest,refs=[latest['doc']])
    prior=next((r for r in reversed(series) if r['kind']=='dfp' and annual(r) and date.fromisoformat(r['end'])+timedelta(days=1)==date.fromisoformat(latest['start'])),None)
    ytd=next((r for r in series if prior and r['start']==prior['start'] and int(r['end'][:4])==int(latest['end'][:4])-1 and r['end'][4:]==latest['end'][4:]),None)
    if not prior or not ytd or any(r['scope']!=latest['scope'] for r in (prior,ytd)):return None
    result=dict(latest,refs=[latest['doc'],prior['doc'],ytd['doc']],start=(date.fromisoformat(ytd['end'])+timedelta(days=1)).isoformat())
    for metric in ('rev','gross','ebit','net','owner'):
        a,b,c=[r[metric] for r in (latest,prior,ytd)]
        result[metric]=a+b-c if None not in (a,b,c) else None
    return result

def collect(root,asof,cache=False):
    y=int(asof[:4])
    registry_year=y-1 if asof[5:]<'03-01' else y
    urls={f'dfp{i}':CVM.format('DFP','dfp',i) for i in range(y-5,y)}
    urls.update({f'itr{i}':CVM.format('ITR','itr',i) for i in (range(y-1,y+1) if asof[5:]>='05-01' else range(y-2,y))})
    urls.update(fca=CVM.format('FCA','fca',registry_year),year=B3.format(y),prev=B3.format(y-1))
    if asof[5:]>='05-01':urls['dfp'+str(y)]=CVM.format('DFP','dfp',y)
    urls['fre']=CVM.format('FRE','fre',registry_year)
    if asof[5:]<'02-01':urls['extra']=B3.format(y-2)
    paths={k:root/(k+'.zip') for k in urls}
    with ThreadPoolExecutor(3) as pool:list(pool.map(download,[(paths[k],u) for k,u in urls.items()]))
    mapping,co=registry(paths['fca'],asof)
    by,meta,days=prices([paths[k] for k in ('extra','prev','year') if k in paths],asof)
    directory=json.loads((ROOT/'data/issuers.json').read_text())
    for t,c in [('TUPY3','84683374000149'),('PPLA11','15073274000188')]:
        if c in co:mapping[t].add(c)
    seen={}
    for sym,(dt,name,share,isin,volume) in meta.items():
        if dt<days[0]:continue
        issuer=directory.get(sym[:4])
        if issuer and issuer[0] in co and issuer[0] not in mapping[sym] and mapping[sym]:
            print('Mapping conflict',sym,issuer[0],mapping[sym]);mapping[sym].add(issuer[0])
        if issuer and not mapping[sym]:mapping[sym].add(issuer[0])
        if sym.endswith('B') and not mapping[sym]:mapping[sym]=mapping.get(sym[:-1],set())
        seen[sym]=dt
    universe=set(seen)|{s for s in mapping if s[:4] in directory and not s.endswith('B') and s+'B' not in seen}
    securities={};issuers={}
    for t in sorted(universe):
        candidates=mapping[t]
        c=next(iter(candidates)) if len(candidates)==1 else None
        info=directory.get(t[:4])
        if c:
            name,sector,code=co.get(c,[t,'',''])
            issuers[c]=dict(name=name,sector=info[1] if info and info[0]==c and info[1] else sector,cvm=code)
        dt,name,kind,isin,volume=meta[t] if t in seen else (None,(co.get(c) or [t])[0],'ON' if t.endswith('3') else 'UNT' if t.endswith('11') else 'PN',None,None)
        values=[(i,by[t][d][0]) for i,d in enumerate(days) if d in by[t] and by[t][d][1]==isin]
        last=values[-1][1] if values else None
        # Rebase each series. Never join classes or different ISINs.
        first=values[0][1] if values else None
        securities[t]=dict(id=c,label=name,kind=kind,isin=isin,date=dt,price=last/100 if last else None,
            multiple=UNITS.get(t) if kind=='UNT' else 1,
            change=round((last/values[-2][1]-1)*100,4) if len(values)>1 and values[-2][0]+1==values[-1][0] else None,
            turnover=round(volume) if volume else None,
            chart=[round(v/first*10000) for i,v in values],offset=values[0][0] if values else 0,
            ticks=[i for i,v in values] if values and values[-1][0]-values[0][0]+1!=len(values) else None)
    capital={}
    with zipfile.ZipFile(paths['fre']) as z:
        for r in records(z,'capital_social_'):
            if r['Tipo_Capital']!='Capital Emitido' or r['Data_Autorizacao_Aprovacao']>asof:continue
            n=r['Quantidade_Total_Acoes']
            if n.isdigit() and int(n)>0:
                c=digits(r['CNPJ_Companhia'])
                capital[c]=max(capital.get(c,()),(r['Data_Autorizacao_Aprovacao'],int(r['ID_Documento']),int(n)))
    reports=defaultdict(list)
    for key,path in paths.items():
        if key[:3] not in ('itr','dfp'):continue
        tmp=root/(key+'.v3.parsed')
        if cache and tmp.exists():rr=json.loads(tmp.read_text())
        else:
            rr=[[c,v] for (c,dt),v in statement(path,key[:3],asof,set(co)|set(issuers)).items()]
            if cache:tmp.write_text(json.dumps(rr))
        for c,row in rr:
            if c in issuers:reports[c].append(row)
    for c,i in issuers.items():
        ordered=sorted(reports[c],key=lambda r:(r['end'],r['kind']=='dfp'))
        annual=[r for r in ordered if r['kind']=='dfp'][-5:]
        i['series']=annual
        latest=ordered[-1] if ordered else None
        last=trailing(ordered)
        if latest:
            count=latest.pop('shares')
            amount=capital.get(c)
            i['capital']=amount
            scale=next((k for k in (1,1000) if count and amount and .85<=count*k/amount[-1]<=1.03),None)
            i['shareScale']=scale
            i['outstanding']=count*scale if scale else None
            latest['shares']=count
        i['latest']=latest
        i['ttm']=last
        if last:
            i['inputs']=[{k:r[k] for k in ('doc','v','start','end','received','ownerScope','rev','net','owner','ebit','gross')} for r in ordered if r['doc'] in last['refs']]
        for row in annual+[latest,last]:
            if row:
                for k in ('name','cvm'):row.pop(k,None)
    return dict(schema=2,asof=asof,days=days,stocks=securities,issuers=issuers,
        sources={k:[url,digest(paths[k])] for k,url in urls.items()})

def validate(d,old=None):
    need(len(d['stocks'])>=300 and len(d['issuers'])>=240,'Market coverage dropped')
    need(len(d['days'])==253 and sorted(set(d['days']))==d['days'],'Bad calendar')
    need(sum(bool(r['ttm']) for r in d['issuers'].values())>=220,'Insufficient statements')
    if old:
        need(d['days'][-1]>=old['days'][-1] and len(d['stocks'])>=.95*len(old['stocks']),'Regressing snapshot')
        for c,r in old['issuers'].items():
            if c in d['issuers'] and r['latest']:
                new=d['issuers'][c]['latest']
                need(new and (new['end'],new['v'])>=(r['latest']['end'],r['latest']['v']),'Filing regression '+c)
    for t,s in d['stocks'].items():
        need(TICKER.fullmatch(t) and (not s['id'] or s['id'] in d['issuers']),'Invalid security')
        if s['chart']:
            need(len(s['chart'])<=253 and s['chart'][0]==10000 and min(s['chart'])>0,'Invalid chart')
            need(d['days'][(s['ticks'] or [s['offset']+len(s['chart'])-1])[-1]]==s['date'],'Chart alignment')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--archives',type=Path)
    p.add_argument('--output',type=Path,default=OUT)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as root:
        data=collect(args.archives or Path(root),today().isoformat(),bool(args.archives))
        validate(data,json.loads(gzip.decompress(args.output.read_bytes())) if args.output.exists() else None)
        raw=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        args.output.write_bytes(gzip.compress(raw,mtime=0))
        print(data['days'][-1],len(data['stocks']),len(data['issuers']),len(raw),args.output.stat().st_size)
