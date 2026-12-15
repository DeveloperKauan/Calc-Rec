"""One-shot private collection for cron or task scheduler. Do not run alongside serve_market on the same state directory."""
import argparse,json
from pathlib import Path
from market_data import Config,ROOT,read_cache,refresh,atomic_json
from market_journal import Journal

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cache',type=Path,default=ROOT/'data/market-cache.json');mode=p.add_mutually_exclusive_group();mode.add_argument('--quotes-only',action='store_true');mode.add_argument('--history-only',action='store_true');a=p.parse_args()
    j=Journal(a.cache.with_suffix('.sqlite3'));cfg=Config.from_env();r=refresh(j.recover() or read_cache(a.cache),cfg,quotes=not a.history_only,history=not a.quotes_only);j.record(r);atomic_json(a.cache,r)
    s=r['status'];print(json.dumps({'status':s,'audit':j.recent(1)},ensure_ascii=False,indent=2));return int(bool((not a.history_only and (s.get('quote_errors') or s.get('catalog_error'))) or (not a.quotes_only and cfg.history_provider!='none' and (s.get('history_errors') or s.get('research_error')))))
if __name__=='__main__':raise SystemExit(main())
