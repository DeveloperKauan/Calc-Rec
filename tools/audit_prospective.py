"""Audit a frozen prospective ledger without mutating it or the registered engine.
Verify every referenced archived CSV by re-aggregation, not just by a hash.
An externally retained seq/hash can prove consistency with that retained checkpoint;
it does not establish the time or identity of whoever created it.
"""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from market_data import digest, safe_error
from nefin_market import verify_raw
from prospective import verify, engine_sha, PROTOCOL


def audit(events, archive, anchors=(), *, registration=None):
    if not isinstance(events, list) or not events:
        raise ValueError('Nonempty ledger required')
    verify(events)
    if registration is not None and events[0] != registration:
        raise ValueError('Genesis event differs from the packaged registration')
    checked=[]
    for e in events:
        if e['kind'] not in ('LOCK','SETTLE','REVISION'):
            continue
        p=e['payload']['provenance']
        d={'kind':'nefin_official_daily_aggregated','source':p['source'],
           'retrieved_at':p['retrieved_at'],'raw_sha256':p['raw_sha256'],
           'raw_archive':p['raw_sha256']+'.csv','sha256':p['rows_sha256'],'rows':p['rows']}
        # Event payloads do not store aggregation_cutoff: it must be the retrieval
        # month (the service imposes this before recording events).
        x={'seq':e['seq'],'kind':e['kind'],'month':e['payload']['month'],'raw_sha256':p['raw_sha256']}
        try:
            verify_raw(d,archive,require_live_cutoff=True)
            x['status']='REPRODUCED'
        except Exception as exc:
            x.update(status='BLOCKED',reason=safe_error(exc))
        checked.append(x)
    checkpoints=[]
    for seq,h in anchors:
        if type(seq) is not int or seq<1 or not isinstance(h,str) or not re.fullmatch('[0-9a-f]{64}',h):
            raise ValueError('Invalid checkpoint; expected seq:64-lowercase-hex')
        observed=events[seq-1]['hash'] if seq<=len(events) else None
        checkpoints.append({'seq':seq,'expected':h,'observed':observed,'match':h==observed})
    failed=sum(x['status']!='REPRODUCED' for x in checked)
    if failed or any(not x['match'] for x in checkpoints): status='BLOCKED'
    elif not checked: status='REGISTRATION_ONLY'
    else: status='ARCHIVES_REPRODUCED'
    return {'schema':1,'status':status,'engine_sha256':engine_sha(),'protocol_version':PROTOCOL['version'],
            'event_count':len(events),'head_sha256':events[-1]['hash'],'registration_match':None if registration is None else True,
            'source_events':len(checked),'source_events_reproduced':len(checked)-failed,'source_events_failed':failed,
            'sources':checked,'checkpoints':checkpoints,'independent_timestamp_verified':False,
            'warning':'Local semantic/hash verification and archive reproduction. Supplied checkpoints are compared, not independently authenticated. No proof of publication time or market investability.'}


def parse_anchor(s):
    seq,sep,h=s.partition(':')
    if not sep or not seq.isdecimal() or not re.fullmatch('[0-9a-f]{64}',h):
        raise argparse.ArgumentTypeError('Use SEQ:SHA256')
    return int(seq),h


def main():
    root=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--receipt',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--anchor',action='append',type=parse_anchor,default=[]);p.add_argument('--output',type=Path);a=p.parse_args()
    try:
        if a.receipt.stat().st_size>50_000_000:raise ValueError('Ledger too large')
        receipt=json.loads(a.receipt.read_text());genesis=json.loads((root/'data/prospective-registration.json').read_text())['events'][0]
        result=audit(receipt['events'],a.archive,a.anchor,registration=genesis)
    except Exception as exc:
        result={'status':'BLOCKED','error':safe_error(exc),'independent_timestamp_verified':False}
    s=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if a.output:a.output.write_text(s,encoding='utf-8')
    print(s,end='');return int(result['status']=='BLOCKED')

if __name__=='__main__':raise SystemExit(main())
