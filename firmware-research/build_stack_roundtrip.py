"""One-byte transient PUSH/POP experiment, no arbitrary memory addresses.

Original main-loop calls already use at least two stack bytes under the same
interrupt configuration. This experiment adds one, returns SP immediately,
and preserves arithmetic flags and DPTR at the following MOV A,0x55.
It does not establish a persistent allocation or a device RAM capacity.
"""
from pathlib import Path
import hashlib, struct, json
root=Path(__file__).resolve().parent
src=root/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin'
b=src.read_bytes()
if not hashlib.sha256(b).hexdigest() == 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286':
    raise AssertionError()
if not b[4438:4450] == bytes.fromhex('24 c6 90 01 c4 f0 74 50 a3 f0 e5 55'):
    raise AssertionError()
for constant in (0xc6,0x96):
    # ADD A,#pattern; MOV DPTR,#1c5; PUSH ACC; POP ACC; MOVX @DPTR,A
    stub=bytes([0x24,constant,0x90,0x01,0xc5,0xc0,0xe0,0xd0,0xe0,0xf0])
    p=bytearray(b); p[0x1156:0x1160]=stub; p[-2:]=b'\0\0'
    x=0
    for (w,) in struct.iter_unpack('<H',p[32:]): x^=w
    p[-2:]=struct.pack('<H',x)
    if not (p[:32] == b[:32] and len(p) == len(b)):
        raise AssertionError()
    if not {i for i in range(len(b)) if b[i] != p[i]} <= set(range(4438, 4448)) | {len(b) - 2, len(b) - 1}:
        raise AssertionError()
    path=root/f'memory-experiments/stack-roundtrip-{constant:02x}.bin'; path.write_bytes(p)
    lines=[]
    for i in range(0,len(p)-32,16):
        chunk=p[32+i:32+i+16]; a=0x4000+i
        record=bytes([len(chunk),a>>8,a&255,0])+chunk
        lines.append(':'+record.hex()+f'{-sum(record)&255:02x}')
    path.with_suffix('.ihex').write_bytes(('\n'.join(lines+[':00000001FF',''])).encode())
    print(json.dumps({'file':path.name,'sha256':hashlib.sha256(p).hexdigest()}))
