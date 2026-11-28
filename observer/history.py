"""Read stored sensory records without changing the database."""
import argparse, json, sqlite3
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--db',type=Path,default=Path(__file__).resolve().parent/'data'/'observations.sqlite3')
p.add_argument('--since',default='0000',help='UTC ISO 8601 lower bound')
p.add_argument('--source',help='device, network, or inventory')
p.add_argument('--limit',type=int,default=100)
a=p.parse_args()
with sqlite3.connect(f'file:{a.db.resolve().as_posix()}?mode=ro',uri=True) as db:
    db.row_factory=sqlite3.Row
    for row in db.execute('SELECT timestamp,source,name,value_json,unit,validity,latency_ms,fresh_for_s FROM sensory_observations WHERE timestamp>=? AND (? IS NULL OR source=?) ORDER BY timestamp DESC LIMIT ?', (a.since,a.source,a.source,max(1,min(a.limit,10000)))):
        d=dict(row);d['value']=json.loads(d.pop('value_json'));print(json.dumps(d,ensure_ascii=False))
