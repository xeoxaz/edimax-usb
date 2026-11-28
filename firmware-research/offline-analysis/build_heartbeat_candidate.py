"""Build the hardware-tested TMSC diagnostic-heartbeat experiment."""
from pathlib import Path
import hashlib
import struct

root = Path(__file__).resolve().parent.parent
source = root / 'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin'
output = root / 'offline-analysis' / 'heartbeat-tested.bin'
expected = 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286'

def xor16(data):
    if not len(data) % 2 == 0:
        raise AssertionError()
    v = 0
    for (x,) in struct.iter_unpack('<H', data):
        v ^= x
    return v

original = source.read_bytes()
if not hashlib.sha256(original).hexdigest() == expected:
    raise AssertionError()
if not (len(original) == 16126 and original[4438:4449] == bytes.fromhex('24 c6 90 01 c4 f0 74 50 a3 f0 e5')):
    raise AssertionError()
if not xor16(original[32:]) == 0:
    raise AssertionError()
candidate = bytearray(original)
candidate[0x1157] = 0x96
candidate[-2:] = b'\0\0'
candidate[-2:] = struct.pack('<H', xor16(candidate[32:]))
if not (candidate[:32] == original[:32] and len(candidate) == len(original)):
    raise AssertionError()
if not xor16(candidate[32:]) == 0:
    raise AssertionError()
changed = [i for i, (a,b) in enumerate(zip(candidate, original)) if a != b]
if not set(changed) <= {4439, len(original) - 2, len(original) - 1}:
    raise AssertionError()
if not candidate[4438:4449] == bytes.fromhex('24 96 90 01 c4 f0 74 50 a3 f0 e5'):
    raise AssertionError()
if not [a + 198 & 255 for a in (0, 1)] == [198, 199]:
    raise AssertionError()
if not [a + 150 & 255 for a in (0, 1)] == [150, 151]:
    raise AssertionError()
def add_flags(a, b):
    result = (a + b) & 255
    carry = int(a + b > 255)
    auxiliary = int((a & 15) + (b & 15) > 15)
    overflow = int(bool((~(a ^ b) & (a ^ result)) & 0x80))
    parity = result.bit_count() % 2
    return carry, auxiliary, overflow, parity
if not all((add_flags(a, 198) == add_flags(a, 150) for a in (0, 1))):
    raise AssertionError()
if not hashlib.sha256(source.read_bytes()).hexdigest() == expected:
    raise AssertionError()
output.write_bytes(candidate)
ihex = []
for i in range(0, len(candidate) - 32, 16):
    chunk = candidate[32+i:32+i+16]
    address = 0x4000 + i
    record = bytes((len(chunk), address >> 8, address & 255, 0)) + chunk
    ihex.append(':' + record.hex().upper() + f'{-sum(record) & 255:02X}')
output.with_suffix('.ihex').write_text('\n'.join(ihex + [':00000001FF', '']), encoding='ascii')
print('Hardware-tested diagnostic patch; use only with the matching original and recovery harness.')
print('original', expected)
print('candidate', hashlib.sha256(candidate).hexdigest())
print('changed offsets', [hex(x) for x in changed], 'XOR16', hex(xor16(candidate[32:])))
