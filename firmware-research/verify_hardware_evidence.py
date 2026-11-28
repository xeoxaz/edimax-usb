from pathlib import Path
import json
import hashlib

root=Path(__file__).resolve().parent
for name, allowed in [('original', {'c650','c750'}), ('experiment', {'9650','9750'}), ('restored', {'c650','c750'})]:
    rows=[json.loads(x) for x in (root/'hardware-evidence'/f'{name}-status.jsonl').read_text().splitlines()]
    if not (rows[0]['checksum_bit'] and rows[0]['init_ready_bit']):
        raise AssertionError()
    samples=[r['diagnostic_hex'] for r in rows if 'diagnostic_hex' in r]
    if not (len(samples) == 250 and set(samples) == allowed):
        raise AssertionError()
    print(name, len(samples), rows[-1]['counts'])
original=root/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin'
if not hashlib.sha256(original.read_bytes()).hexdigest() == 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286':
    raise AssertionError()
print('Hardware original / experiment / restored comparison passed; original unchanged.')
