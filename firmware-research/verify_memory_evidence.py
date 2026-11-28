"""Validate the bounded memory experiments without accessing a device."""
import json
from pathlib import Path

root=Path(__file__).resolve().parent/'memory-experiments'
for name, wanted in [('stack',{'c6c1','c7c1'}),('roundtrip-c6',{'f3c6','f3c7'}),('roundtrip-96',{'f396','f397'}),('post-stack',{'c6c1','c7c1'})]:
    for phase in ['experiment','restored']:
        rows=[json.loads(x) for x in (root/f'{name}-evidence'/f'{phase}-status.jsonl').read_text().splitlines()]
        if not (rows[0]['checksum_bit'] and rows[0]['init_ready_bit']):
            raise AssertionError()
        values=[r['diagnostic_hex'] for r in rows if 'diagnostic_hex' in r]
        if not len(values) == 250:
            raise AssertionError()
        expected=wanted if phase=='experiment' else {'c650','c750'}
        matched=sum(v in expected for v in values)
        # 0xf2/0x60 is the stock interrupt-handler diagnostic, not a failed read.
        if not (matched >= 249 and set(values) <= expected | {'f260'}):
            raise AssertionError()
        if not expected <= set(values):
            raise AssertionError()
        print(name,phase,rows[-1]['counts'])
print('Passed: one transient stack byte, four patterns; idle SP c1 before/after; original restored.')
print('No maximum scratch capacity or normal Wi-Fi workload capacity established.')
