"""Extract explicitly selected consolidated annual CVM DFP accounts from a local ZIP.
Produces an auditable staging JSON, NOT automatic Veritas corpus replacement.
Latest versions in the supplied archive are retrospective, not point-in-time.
"""
import argparse, hashlib, io, json, re, unicodedata, zipfile
from pathlib import Path
import pandas as pd

SOURCE='https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp'
UNITS={'UNIDADE':1,'MIL':1000,'MILHAO':1000000,'MILHOES':1000000}
def norm(x):return ''.join(c for c in unicodedata.normalize('NFD',str(x).upper()) if unicodedata.category(c)!='Mn').strip()
def extract(archive,member,company_code,account,year):
    with zipfile.ZipFile(archive) as z:
        if member not in z.namelist():raise ValueError('Member not found; use --inspect')
        if not re.search(r'_(DRE|BPA|BPP|DFC_MI|DFC_MD)_con_\d{4}\.csv$',member):raise ValueError('Only supported consolidated statement CSVs')
        if z.getinfo(member).file_size>300_000_000:raise ValueError('Archive member too large')
        df=pd.read_csv(io.BytesIO(z.read(member)),sep=';',encoding='latin1',dtype=str)
    needed={'CD_CVM','CD_CONTA','ORDEM_EXERC','DT_REFER','DT_FIM_EXERC','VERSAO','MOEDA','ESCALA_MOEDA','VL_CONTA','DS_CONTA','DENOM_CIA'}
    if not needed<=set(df.columns):raise ValueError(f'Missing schema fields: {needed-set(df.columns)}')
    df=df.loc[(pd.to_numeric(df.CD_CVM,errors='coerce')==company_code)&(df.ORDEM_EXERC.map(norm)=='ULTIMO')&df.DT_REFER.str.startswith(str(year),na=False)].copy()
    if df.empty:raise ValueError('Company/year not found')
    if df.DT_REFER.nunique()!=1:raise ValueError('Multiple reference dates; inspect archive instead of choosing automatically')
    df['version_number']=pd.to_numeric(df.VERSAO,errors='raise')
    # Filter latest version for entire statement, not per account.
    df=df.loc[df.version_number==df.version_number.max()]
    df=df.loc[(df.CD_CONTA==account)&df.DT_FIM_EXERC.str.startswith(str(year),na=False)]
    if len(df)!=1:raise ValueError(f'Expected a single current-period account, found {len(df)}; do not guess')
    row=df.iloc[0];unit=norm(row.ESCALA_MOEDA);currency=norm(row.MOEDA)
    if unit not in UNITS or currency not in {'REAL','REAIS','BRL','R$'}:raise ValueError(f'Unexpected units/currency: {unit}/{currency}')
    value=float(row.VL_CONTA.replace(',','.'))*UNITS[unit]/1e9
    if not pd.notna(value) or abs(value)==float('inf'):raise ValueError('Nonfinite value')
    return {'status':'staged_requires_review','company_code':company_code,'company_name':row.DENOM_CIA,'year':year,'account_code':row.CD_CONTA,'account_description':row.DS_CONTA,'value':value,'unit':'BRL bn','scope':'consolidated; current exercise; latest supplied archive version','reference_date':row.DT_REFER,'period_end':row.DT_FIM_EXERC,'period_start':row.get('DT_INI_EXERC') if pd.notna(row.get('DT_INI_EXERC')) else None,'version':int(row.version_number),'original_value':row.VL_CONTA,'original_scale':row.ESCALA_MOEDA,'source':SOURCE,'member':member,'archive_sha256':hashlib.sha256(Path(archive).read_bytes()).hexdigest(),'warning':'Review accounting definition and period before mapping to a Veritas metric. Not a point-in-time filing history.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('--inspect',action='store_true');p.add_argument('--member');p.add_argument('--company-code',type=int);p.add_argument('--account');p.add_argument('--year',type=int);p.add_argument('--output');a=p.parse_args()
    if a.inspect:
        with zipfile.ZipFile(a.archive) as z:print('\n'.join(z.namelist()))
        return
    if not all([a.member,a.company_code,a.account,a.year]):p.error('Provide --member --company-code --account --year')
    result=json.dumps(extract(a.archive,a.member,a.company_code,a.account,a.year),ensure_ascii=False,indent=2)
    if a.output:Path(a.output).write_text(result+'\n',encoding='utf-8')
    print(result)
if __name__=='__main__':main()
