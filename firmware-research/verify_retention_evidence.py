"""Verify retained CODE-table evidence; never infer mutable-RAM capacity."""
from pathlib import Path
import json, hashlib, collections
root=Path(__file__).resolve().parent/'retention-experiments'
summary=[]
for size in (16,32):
    for seed in (0,1):
        name=f'code-table-{size}-{seed}'
        meta=json.loads((root/f'{name}.json').read_text())
        if not hashlib.sha256((root / f'{name}.bin').read_bytes()).hexdigest() == meta['sha256']:
            raise AssertionError()
        pattern=bytes.fromhex(meta['pattern']); record={'experiment':name,'capacity_bytes':size,'kind':'loader-initialized CODE data'}
        periods=[]
        for phase in ('early','late'):
            rows=[json.loads(x) for x in (root/f'{name}-evidence'/f'{phase}.jsonl').read_text().splitlines()]
            status = bytes.fromhex(rows[0]['fw_status_hex'])
            if not (status[0] & 4 and status[0] & 64):
                raise AssertionError()
            samples = [r for r in rows if 'raw' in r]
            if not len(samples) == 600:
                raise AssertionError()
            counts=collections.Counter(); invalid=0
            for r in samples:
                value=bytes.fromhex(r['raw']); index=value[0]-0xa0
                ok=0<=index<size and value[1]==pattern[index]
                if not r['matches'] == ok:
                    raise AssertionError()
                if ok: counts[index]+=1
                else: invalid+=1
            if not (set(counts) == set(range(size)) and min(counts.values()) >= 3):
                raise AssertionError()
            record[phase]={'valid':sum(counts.values()),'invalid':invalid,'minimum_samples_per_index':min(counts.values())}
            periods.append((samples[0]['time'],samples[-1]['time']))
        record['idle_gap_seconds']=periods[1][0]-periods[0][1]
        if not record['idle_gap_seconds'] >= 20:
            raise AssertionError()
        rows=[json.loads(x) for x in (root/f'{name}-evidence'/'restored-status.jsonl').read_text().splitlines()]
        if not (rows[0]['checksum_bit'] and rows[0]['init_ready_bit']):
            raise AssertionError()
        values=[r['diagnostic_hex'] for r in rows if 'diagnostic_hex' in r]
        if not (len(values) == 250 and sum((v in ('c650', 'c750') for v in values)) >= 249):
            raise AssertionError()
        record['restoration']=dict(collections.Counter(values)); summary.append(record)
(root/'verified-summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
print('PASS: 16 and 32 bytes retained in loader-initialized CODE tables, two patterns each. No runtime WRITE demonstrated.')
