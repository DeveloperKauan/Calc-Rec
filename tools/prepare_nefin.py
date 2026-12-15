"""Normalize an explicitly mapped NEFIN Excel sheet and a daily cash series.
No guessing sheet names, units, dates or columns; no forward-fill.
The original workbook and cash file stay local, with hashes in a sidecar.
"""
import argparse, hashlib, json
from pathlib import Path
import pandas as pd
import numpy as np

SOURCE='https://nefin.com.br/data/portfolios/'

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def cash_series(path,date_col,value_col,unit,date_format):
    p=Path(path)
    raw=pd.read_json(p,dtype=False) if p.suffix.lower()=='.json' else pd.read_csv(p,sep=None,engine='python')
    if date_col not in raw or value_col not in raw:raise ValueError('Cash columns not found')
    date=pd.to_datetime(raw[date_col],format=date_format,errors='raise').dt.strftime('%Y-%m-%d')
    cash=pd.to_numeric(raw[value_col].astype(str).str.replace(',','.',regex=False),errors='raise')
    if unit=='percent':cash=cash/100
    out=pd.DataFrame({'date':date,'cash':cash})
    if out.date.duplicated().any():raise ValueError('Duplicate dates in cash series')
    return out

def normalize(workbook,sheet,header,date_cols,assets,cash_file,cash_date,cash_value,cash_unit,cash_date_format,output):
    raw=pd.read_excel(workbook,sheet_name=sheet,header=header)
    raw=raw.dropna(how='all')
    raw.columns=[str(x).strip() for x in raw.columns]
    if len(set(raw.columns))!=len(raw.columns):raise ValueError('Duplicate normalized column names')
    if len(set(assets))!=len(assets) or set(assets)&{'date','cash'}:raise ValueError('Invalid asset names')
    cols=date_cols+assets
    if not set(cols)<=set(raw.columns):raise ValueError(f'Missing columns: {set(cols)-set(raw.columns)}; use --inspect first')
    if len(date_cols)==3:
        dates=pd.to_datetime(pd.DataFrame(dict(zip(['year','month','day'],[raw[c] for c in date_cols]))),errors='raise')
    elif len(date_cols)==1:dates=pd.to_datetime(raw[date_cols[0]],errors='raise')
    else:raise ValueError('Provide one date column or three year month day columns')
    market=raw[assets].apply(pd.to_numeric,errors='raise')
    market.insert(0,'date',dates.dt.strftime('%Y-%m-%d'))
    if market.date.duplicated().any():raise ValueError('Duplicate market dates')
    cash=cash_series(cash_file,cash_date,cash_value,cash_unit,cash_date_format)
    out=market.merge(cash,on='date',how='left',validate='one_to_one').sort_values('date')[['date','cash',*assets]]
    if not 500<=len(out)<=15000:raise ValueError('Require 500–15000 observations')
    v=out[['cash',*assets]].to_numpy(float)
    if not np.isfinite(v).all() or (v<=-1).any() or (v>1).any():raise ValueError('Missing, nonfinite or out-of-range returns; inspect overlap/units; no silent filling')
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True);out.to_csv(output,index=False)
    manifest={'kind':'user-provided NEFIN research proxies','source':SOURCE,'workbook_sha256':digest(workbook),'cash_sha256':digest(cash_file),'sheet':sheet,'header':header,'date_columns':date_cols,'asset_columns':assets,'cash_unit_original':cash_unit,'observations':len(out),'date_range':[out.date.iloc[0],out.date.iloc[-1]],'output_sha256':digest(output),'warning':'Retrospective published portfolios, not point-in-time tradable assets; verify data rights and mapping. Market returns assumed fractions per NEFIN catalog.'}
    output.with_suffix('.manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('workbook');p.add_argument('--inspect',action='store_true');p.add_argument('--sheet');p.add_argument('--header',type=int,default=0);p.add_argument('--date-cols',nargs='+');p.add_argument('--assets',nargs='+');p.add_argument('--cash-file');p.add_argument('--cash-date',default='data');p.add_argument('--cash-value',default='valor');p.add_argument('--cash-unit',choices=['percent','fraction'],default='percent');p.add_argument('--cash-date-format',default='%d/%m/%Y');p.add_argument('--output',default='data/atlas-import.csv');a=p.parse_args()
    if a.inspect:
        with pd.ExcelFile(a.workbook) as x:
            for s in x.sheet_names:
                print('\nSHEET:',s);print(pd.read_excel(x,sheet_name=s,header=None,nrows=5).to_string(index=False,header=False))
        return
    if not (a.sheet and a.date_cols and a.assets and a.cash_file):p.error('Inspect workbook, then specify --sheet --date-cols --assets --cash-file')
    print(json.dumps(normalize(a.workbook,a.sheet,a.header,a.date_cols,a.assets,a.cash_file,a.cash_date,a.cash_value,a.cash_unit,a.cash_date_format,a.output),indent=2))
if __name__=='__main__':main()
