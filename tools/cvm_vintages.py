"""Version-aware staging of CVM DFP/ITR accounts from a local official archive.
Receipt date is not proof of public release time. Never silently use a later
revision or mix statement versions. Staged accounts require semantic review.
"""
from __future__ import annotations
import argparse,csv,hashlib,io,json,re,zipfile,unicodedata,math
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from decimal import Decimal,InvalidOperation

class FilingError(ValueError):pass

def require(ok,msg):
    if not ok:raise FilingError(msg)

def day(s):
    require(isinstance(s,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',s) is not None,'Invalid ISO day')
    try:return date.fromisoformat(s)
    except ValueError:raise FilingError('Invalid ISO day') from None

def integer(s):
    require(isinstance(s,str) and re.fullmatch(r'\d+',s) is not None,'Invalid integer identifier');return int(s)
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.upper().strip()) if not unicodedata.combining(c))
def sha(b):return hashlib.sha256(b).hexdigest()
def file_hash(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def member(z,name,columns,limit=150_000_000):
    matches=[i for i in z.infolist() if i.filename.casefold()==name.casefold()];require(len(matches)==1,'Missing or duplicated ZIP member: '+name);require(matches[0].file_size<=limit,'Member too large')
    raw=z.read(matches[0]);r=csv.DictReader(io.StringIO(raw.decode('latin-1')),delimiter=';');fields=r.fieldnames or [];require(len(fields)==len(set(fields)) and columns<=set(fields),'Missing/duplicate fields in '+name)
    def rows():
        for x in r:
            require(None not in x and all(v is not None for v in x.values()),'Ragged CSV row');yield x
    return rows(),sha(raw)

META={'CNPJ_CIA','CD_CVM','DT_REFER','VERSAO','ID_DOC','DT_RECEB','LINK_DOC','DENOM_CIA'}
DATA={'CNPJ_CIA','CD_CVM','DT_REFER','VERSAO','ORDEM_EXERC','DT_FIM_EXERC','CD_CONTA','VL_CONTA','DS_CONTA','MOEDA','ESCALA_MOEDA','GRUPO_DFP','DENOM_CIA'}
FLOW={'dre','dfc_mi','dfc_md'}
STATEMENTS=FLOW|{'bpa','bpp'}
UNITS={'UNIDADE':Decimal(1),'MIL':Decimal(1000),'MILHAO':Decimal(1000000),'MILHOES':Decimal(1000000)}

def stage(archive,kind,company_code,reference,cutoff,statement,accounts,period_end,period_start=None):
    archive=Path(archive);require(archive.is_file() and archive.stat().st_size<=250_000_000,'Archive missing or too large');require(kind in ('dfp','itr') and statement in STATEMENTS,'Unsupported filing or statement');require(type(company_code) is int and company_code>0,'Invalid CVM code');ref,asof,end=day(reference),day(cutoff),day(period_end);require(end==ref<=asof,'Only current exercise ending at reference date; cutoff must follow period end');require(isinstance(accounts,list) and 1<=len(accounts)<=100 and len(accounts)==len(set(accounts)) and all(re.fullmatch(r'\d+(?:\.\d+)*',a) for a in accounts),'Invalid/duplicate account codes')
    if statement in FLOW:require(period_start is not None and day(period_start)<=end,'Explicit flow start required (quarter vs YTD)')
    else:require(period_start is None,'Stock accounts do not have a flow start')
    meta_name=f'{kind}_cia_aberta_{ref.year}.csv';data_name=f'{kind}_cia_aberta_{statement}_con_{ref.year}.csv'
    with zipfile.ZipFile(archive) as z:
        m,meta_hash=member(z,meta_name,META,20_000_000);vintages={}
        for x in m:
            if integer(x['CD_CVM'])!=company_code or x['DT_REFER']!=reference:continue
            v=integer(x['VERSAO']);received=day(x['DT_RECEB']);require(v>0 and received>=ref and v not in vintages,'Duplicate or inconsistent filing version');require(integer(x['ID_DOC'])>0 and bool(x['CNPJ_CIA'].strip()),'Missing filing identity');vintages[v]=x
        eligible=[v for v,x in vintages.items() if day(x['DT_RECEB'])<=asof];require(eligible,'No filing receipt eligible on cutoff date');chosen=max(eligible);filing=vintages[chosen]
        # Fail closed if metadata version numbering contradicts receipt ordering.
        order=sorted(vintages);require(all(day(vintages[a]['DT_RECEB'])<=day(vintages[b]['DT_RECEB']) for a,b in zip(order,order[1:])),'Version/receipt order conflict')
        url=urlsplit(filing['LINK_DOC']);require(url.scheme in ('https','http') and url.hostname in ('www.rad.cvm.gov.br','rad.cvm.gov.br','www.cvm.gov.br','sistemas.cvm.gov.br','dados.cvm.gov.br') and not url.username and not url.password,'Unrecognized document link')
        r,data_hash=member(z,data_name,DATA|({'DT_INI_EXERC'} if statement in FLOW else set()));found={};groups=set();identity=set();version_exists=False
        for x in r:
            if integer(x['CD_CVM'])!=company_code or x['DT_REFER']!=reference or integer(x['VERSAO'])!=chosen:continue
            version_exists=True;require(x['CNPJ_CIA']==filing['CNPJ_CIA'],'Statement identity mismatch');groups.add(x['GRUPO_DFP']);identity.add(x['DENOM_CIA'])
            if norm(x['ORDEM_EXERC'])!='ULTIMO' or x['DT_FIM_EXERC']!=period_end or x['CD_CONTA'] not in accounts:continue
            if statement in FLOW and x['DT_INI_EXERC']!=period_start:continue
            require(x['CD_CONTA'] not in found,'Ambiguous matching account; no arbitrary selection')
            u=norm(x['ESCALA_MOEDA']);cur=norm(x['MOEDA']);require(cur in ('REAL','REAIS','BRL','R$') and u in UNITS,'Unsupported currency/scale');require(re.fullmatch(r'[+-]?\d+(?:[.,]\d+)?',x['VL_CONTA'].strip()) is not None,'Invalid account value')
            try:brl=Decimal(x['VL_CONTA'].strip().replace(',','.'))*UNITS[u]
            except InvalidOperation:raise FilingError('Invalid decimal') from None
            require(brl.is_finite() and abs(brl)<Decimal('1e18'),'Nonfinite or implausibly large account');found[x['CD_CONTA']]={'account':x['CD_CONTA'],'description':x['DS_CONTA'],'original_value':x['VL_CONTA'],'original_scale':x['ESCALA_MOEDA'],'brl_decimal':format(brl,'f'),'brl_bn':float(brl/Decimal(10**9))}
        require(version_exists,'Eligible metadata version not present in statement archive; no later or earlier fallback');require(len(groups)==1 and all('CONSOLID' in norm(g) for g in groups),'Unexpected statement scope');require(len(identity)==1,'Conflicting company identity');require(set(found)==set(accounts),'Required account absent in the exact version and period')
    return {'status':'STAGED_REQUIRES_REVIEW','kind':kind,'company_code':company_code,'cnpj':filing['CNPJ_CIA'],'company':filing['DENOM_CIA'],'reference':reference,'receipt_cutoff':cutoff,'version':chosen,'id_doc':integer(filing['ID_DOC']),'received_on':filing['DT_RECEB'],'document_link':filing['LINK_DOC'],'statement':statement,'scope':'consolidated current exercise','period_start':period_start,'period_end':period_end,'accounts':[found[a] for a in accounts],'provenance':{'archive_sha256':file_hash(archive),'metadata_member':meta_name,'metadata_sha256':meta_hash,'statement_member':data_name,'statement_sha256':data_hash,'source':f'https://dados.cvm.gov.br/dataset/cia_aberta-doc-{kind}'},'warning':'Receipt-date eligible version in this supplied archive. Not proof of public release time or completeness of historical versions. Review account mapping, licensing and dates before use; do not silently merge into Veritas.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--kind',choices=['dfp','itr'],required=True);p.add_argument('--company',type=int,required=True);p.add_argument('--reference',required=True);p.add_argument('--as-of',required=True);p.add_argument('--statement',choices=sorted(STATEMENTS),required=True);p.add_argument('--accounts',nargs='+',required=True);p.add_argument('--period-start');p.add_argument('--output',type=Path);a=p.parse_args()
    try:r=stage(a.archive,a.kind,a.company,a.reference,a.as_of,a.statement,a.accounts,a.reference,a.period_start)
    except (FilingError,OSError,zipfile.BadZipFile,csv.Error,UnicodeError) as e:p.exit(1,'BLOCKED: '+str(e)+'\n')
    s=json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if a.output:a.output.write_text(s,encoding='utf-8')
    print(s,end='')
if __name__=='__main__':main()
