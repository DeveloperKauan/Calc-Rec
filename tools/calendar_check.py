"""Secondary calendar check, independent from the provider's common-day intersection."""
import json,sys,exchange_calendars as xc
from pathlib import Path
data=json.loads(Path(sys.argv[1]).read_text())['research']
dates={r['date'] for r in data['rows']}
sessions=set(xc.get_calendar('BVMF').sessions_in_range(min(dates),max(dates)).strftime('%Y-%m-%d'))
print(json.dumps(dict(version=xc.__version__,calendar='BVMF',dataset=data['sha256'],expected=len(sessions),
                      observed=len(dates),missing=sorted(sessions-dates),unexpected=sorted(dates-sessions)),indent=2))
sys.exit(int(dates!=sessions))
