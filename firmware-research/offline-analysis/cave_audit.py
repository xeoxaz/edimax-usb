"""Audit candidate padding in the original TMSC image; read-only analysis."""
from pathlib import Path
import hashlib

path = Path(__file__).resolve().parent.parent / 'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin'
image = path.read_bytes()
if not hashlib.sha256(image).hexdigest() == 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286':
    raise AssertionError()
payload = image[32:]
print(f'CODE base hypothesis: 0x4000; image end 0x{0x4000 + len(payload) - 1:04x}')
start = None
for index, byte in enumerate(payload + b'\x01'):
    if byte == 0 and start is None:
        start = index
    elif byte != 0 and start is not None:
        if index - start >= 16:
            print(f'zero run 0x{0x4000 + start:04x}..0x{0x4000 + index - 1:04x}, {index-start} bytes; ownership unverified')
        start = None
if not payload[28810 - 16384:28814 - 16384] == bytes.fromhex('90 41 db 93'):
    raise AssertionError()
print('0x708a: MOV DPTR,#0x41db; MOVC A,@A+DPTR (indexed CODE read)')
if not payload[20722 - 16384:20725 - 16384] == bytes.fromhex('12 72 55'):
    raise AssertionError()
print('0x50f2: LCALL 0x7255; possible hook only after proving storage and side effects')
