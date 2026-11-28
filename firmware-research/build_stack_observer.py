"""Expose SP through the existing diagnostic high byte; never write SP/RAM."""
from pathlib import Path
import hashlib, struct, json
root=Path(__file__).resolve().parent
src=root/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin'
out=root/'memory-experiments'; out.mkdir(exist_ok=True)
b=src.read_bytes()
if not hashlib.sha256(b).hexdigest() == 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286':
    raise AssertionError()
if not b[4438:4451] == bytes.fromhex('24 c6 90 01 c4 f0 74 50 a3 f0 e5 55 30'):
    raise AssertionError()
p=bytearray(b); p[0x115c:0x115e]=bytes.fromhex('e5 81')
p[-2:]=b'\0\0'
x=0
for (w,) in struct.iter_unpack('<H',p[32:]): x^=w
p[-2:]=struct.pack('<H',x)
if not (p[:32] == b[:32] and len(p) == len(b)):
    raise AssertionError()
if not {i for i in range(len(b)) if b[i] != p[i]} <= {4444, 4445, len(b) - 2, len(b) - 1}:
    raise AssertionError()
(out/'stack-observer.bin').write_bytes(p)
print(json.dumps({'file':'stack-observer.bin','sha256':hashlib.sha256(p).hexdigest()}))
