"""Bounded, private SQLite journal for market refreshes and recovery.

Snapshots are compressed and SHA-256 checked on read. The journal is local;
not a vendor-certified history, append-only compliance log or tamper-proof ledger.
"""
from __future__ import annotations
import hashlib, json, sqlite3, zlib
from pathlib import Path
from contextlib import closing
from market_data import canonical, digest, now, day, today, validate_research_integrity, MarketError

class Journal:
    def __init__(self,path,retain=64):
        if not 2<=retain<=512: raise ValueError('retain must be 2–512')
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.retain=retain
        with closing(self.connect()) as c, c:
            c.execute('PRAGMA journal_mode=WAL')
            c.execute('CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, sha256 TEXT NOT NULL, payload BLOB NOT NULL, summary TEXT NOT NULL)')
    def connect(self):
        return sqlite3.connect(self.path,timeout=10)
    def record(self,cache):
        raw=canonical(cache);sha=hashlib.sha256(raw).hexdigest();s=cache.get('status',{});r=cache.get('research');quotes=cache.get('quotes',{});catalog=cache.get('catalog') or {}
        summary={'quote_count':len(quotes),'catalog_count':catalog.get('total',0),'catalog_complete':bool(catalog.get('complete')),'quote_errors':len(s.get('quote_errors') or {}),'history_errors':len(s.get('history_errors') or {}),'catalog_error':bool(s.get('catalog_error')),'research_error':bool(s.get('research_error')),'research_hash':r.get('sha256') if r else None,'research_rows':len(r.get('rows',[])) if r else 0,'research_end':r['rows'][-1]['date'] if r and r.get('rows') else None,'histories':{k:len(v.get('values',{})) for k,v in cache.get('histories',{}).items()}}
        with closing(self.connect()) as c, c:
            c.execute('INSERT INTO snapshots(at,sha256,payload,summary) VALUES (?,?,?,?)',(now().isoformat(),sha,zlib.compress(raw,6),json.dumps(summary,sort_keys=True)))
            c.execute('DELETE FROM snapshots WHERE id NOT IN (SELECT id FROM snapshots ORDER BY id DESC LIMIT ?)',(self.retain,))
        return sha
    def recover(self):
        with closing(self.connect()) as c, c:
            for payload,sha in c.execute('SELECT payload,sha256 FROM snapshots ORDER BY id DESC'):
                try:
                    raw=zlib.decompress(payload)
                    if hashlib.sha256(raw).hexdigest()!=sha:continue
                    data=json.loads(raw)
                    if data.get('schema')!=1 or not isinstance(data.get('quotes'),dict) or not isinstance(data.get('histories'),dict) or not isinstance(data.get('status'),dict):continue
                    r=data.get('research')
                    if r is not None:validate_research_integrity(r)
                    return data
                except (MarketError,ValueError,TypeError,KeyError,AttributeError,zlib.error):continue
        return None
    def recent(self,n=8):
        if not isinstance(n,int) or not 1<=n<=64:raise ValueError('Invalid limit')
        with closing(self.connect()) as c, c:
            total=c.execute('SELECT COUNT(*) FROM snapshots').fetchone()[0]
            rows=c.execute('SELECT id,at,sha256,summary FROM snapshots ORDER BY id DESC LIMIT ?',(n,)).fetchall()
        return {'retained':total,'limit':self.retain,'attempts':[dict(id=i,at=at,sha256=sha,**json.loads(s)) for i,at,sha,s in rows]}
