"""Non-destructive restart and restoration check on a private collector journal."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3,sys,json
from market_journal import Journal
from market_data import Config,validate_research_integrity
from serve_market import Collector

def verify(source):
    if not source.is_file(): raise ValueError('Missing source')
    with TemporaryDirectory() as folder:
        dst=Path(folder)/'market-cache.sqlite3'
        with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as db,sqlite3.connect(dst) as copy:
            db.backup(copy)
            if copy.execute('PRAGMA integrity_check').fetchone()!=('ok',):raise ValueError('Corrupt backup')
        original=Journal(source).recover()
        if original is None:raise ValueError('No verified snapshots')
        for _ in range(2):
            collector=Collector(Config.from_env(),dst.with_suffix('.json'))
            if collector.cache!=original:raise ValueError('Restart drift')
        r=validate_research_integrity(original['research'])
        return dict(sqlite='ok',restarts=2,hash=r['sha256'],sessions=len(r['rows']))
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1]).resolve()),indent=2))
