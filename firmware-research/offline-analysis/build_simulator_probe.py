"""Build a SIMULATOR-ONLY 8051 probe. Never upload this image to hardware.

The stub occupies interrupt-vector-area bytes; their runtime use is unknown.
This probe demonstrates toolchain control, not hardware-safe execution.
"""
from pathlib import Path
import hashlib
import struct

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin'
OUT = Path(__file__).resolve().parent
EXPECTED = 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286'


def xor16(data):
    if not len(data) % 2 == 0:
        raise AssertionError()
    result = 0
    for (word,) in struct.iter_unpack('<H', data):
        result ^= word
    return result


def ihex(data):
    lines = []
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset + 16]
        address = 0x4000 + offset
        record = bytes((len(chunk), address >> 8, address & 255, 0)) + chunk
        lines.append(':' + record.hex().upper() + f'{-sum(record) & 255:02X}')
    return '\n'.join(lines + [':00000001FF', ''])


original = SOURCE.read_bytes()
if not hashlib.sha256(original).hexdigest() == EXPECTED:
    raise AssertionError()
if not (len(original) == 16126 and struct.unpack_from('<H', original, 12)[0] == len(original) - 32):
    raise AssertionError()
if not xor16(original[32:]) == 0:
    raise AssertionError()
if not original[32:40] == bytes.fromhex('02 46 30 00 00 00 00 00'):
    raise AssertionError()

probe = bytearray(original)
# Entry redirects to the 8051 instruction MOV A,#0xa5 followed by the
# original jump. The bytes used here may be interrupt vectors on hardware.
probe[32:40] = bytes.fromhex('02 40 03 74 a5 02 46 30')
probe[-2:] = b'\0\0'
probe[-2:] = struct.pack('<H', xor16(probe[32:]))
if not (len(probe) == len(original) and probe[:32] == original[:32]):
    raise AssertionError()
if not xor16(probe[32:]) == 0:
    raise AssertionError()
changed = {i for i, (a, b) in enumerate(zip(original, probe)) if a != b}
if not changed <= set(range(32, 40)) | {len(probe) - 2, len(probe) - 1}:
    raise AssertionError()
if not xor16(probe[32:-2] + bytes([probe[-2] ^ 1, probe[-1]])) != 0:
    raise AssertionError()
if not hashlib.sha256(SOURCE.read_bytes()).hexdigest() == EXPECTED:
    raise AssertionError()
(OUT / 'SIMULATOR_ONLY_DO_NOT_UPLOAD.bin').write_bytes(probe)
(OUT / 'SIMULATOR_ONLY_DO_NOT_UPLOAD.ihex').write_text(ihex(probe[32:]), encoding='ascii')
print('Original SHA256:', EXPECTED)
print('Simulator-only SHA256:', hashlib.sha256(probe).hexdigest())
print('Changed file offsets:', ', '.join(hex(i) for i in sorted(changed)))
print('Payload XOR16:', f'{xor16(probe[32:]):04x}')
print('WARNING: interrupt-vector area modified; NEVER load onto hardware')
