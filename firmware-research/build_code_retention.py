"""Bounded experiment: loader-initialized CODE table, NOT runtime-writeable RAM.

Append within the rtl8192cu file limit, retain the old checksum bytes, and
replace only the previously tested diagnostic hook. No new XDATA writes.
"""
from pathlib import Path
import hashlib, json, struct, argparse

ap=argparse.ArgumentParser(); ap.add_argument('--size',type=int,choices=[16,32],default=16); ap.add_argument('--seed',type=int,choices=[0,1],default=0); args=ap.parse_args()
root=Path(__file__).resolve().parent
original=(root/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin').read_bytes()
if not hashlib.sha256(original).hexdigest() == 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286':
    raise AssertionError()
if not original[4438:4448] == bytes.fromhex('24 c6 90 01 c4 f0 74 50 a3 f0'):
    raise AssertionError()
entry=0x4000+len(original)-32
# Preserve ADD flags; preserve B using the previously tested one-byte frame.
# The existing debug byte is an unreliable cursor: bound it on every use.
routine=bytearray.fromhex('24 c6 c0 f0 90 01 c4 e0 04 54 0f f5 f0 90 00 00 93 90 01 c5 f0 90 01 c4 e5 f0 44 a0 f0 d0 f0 90 01 c5 74 50 02 51 40')
routine[10]=args.size-1
table=entry+len(routine)
routine[14:16]=table.to_bytes(2,'big')
pattern=bytes(((i*73+19+(args.seed*101))&255) for i in range(args.size))
if not len(set(pattern)) == args.size:
    raise AssertionError()
candidate=bytearray(original)
candidate[0x1156:0x1160]=bytes([2,entry>>8,entry&255])+b'\0'*7
candidate.extend(routine+pattern)
if len(candidate)%2: candidate.append(0)
candidate.extend(b'\0\0')
struct.pack_into('<H',candidate,12,len(candidate)-32)
x=0
for (w,) in struct.iter_unpack('<H',candidate[32:]): x^=w
candidate[-2:]=struct.pack('<H',x)
if not len(candidate) <= 16384:
    raise AssertionError()
if not candidate[len(original):len(original) + len(routine)] == routine:
    raise AssertionError()
if not candidate[32:4438] == original[32:4438]:
    raise AssertionError()
if not candidate[4448:len(original)] == original[4448:]:
    raise AssertionError()
if not {i for i in range(32) if candidate[i] != original[i]} <= {12, 13}:
    raise AssertionError()
if not table + args.size < 32768:
    raise AssertionError()
out=root/'retention-experiments'; out.mkdir(exist_ok=True)
name=f'code-table-{args.size}-{args.seed}'
(out/f'{name}.bin').write_bytes(candidate)
meta={'name':name,'size':args.size,'seed':args.seed,'entry':hex(entry),'table':hex(table),'bytes':len(candidate),'sha256':hashlib.sha256(candidate).hexdigest(),'pattern':pattern.hex(),'scope':'Loader-initialized CODE constants; not runtime writable data RAM'}
(out/f'{name}.json').write_text(json.dumps(meta,indent=2))
lines=[]
for i in range(0,len(candidate)-32,16):
    data=candidate[32+i:32+i+16]; a=0x4000+i
    rec=bytes([len(data),a>>8,a&255,0])+data
    lines.append(':'+rec.hex()+f'{-sum(rec)&255:02x}')
(out/f'{name}.ihex').write_bytes(('\n'.join(lines+[':00000001FF',''])).encode())
print(json.dumps(meta))
