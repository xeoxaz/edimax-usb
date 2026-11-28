from pathlib import Path
import hashlib,struct,json,argparse
r=Path(__file__).resolve().parent; root=r.parent
parser=argparse.ArgumentParser(); parser.add_argument('--vm',action='store_true'); args=parser.parse_args()
stem='mailbox_vm' if args.vm else 'mailbox'
manifest='offline-manifest-vm.json' if args.vm else 'offline-manifest.json'
orig=(root/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin').read_bytes()
if not hashlib.sha256(orig).hexdigest() == 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286':
    raise AssertionError()
code={}
for line in (r/(stem+'.ihx')).read_text().splitlines():
 b = bytes.fromhex(line[1:])
 if not sum(b) % 256 == 0:
     raise AssertionError()
 if b[3]==0:
  for i,v in enumerate(b[4:4+b[0]]):code[(b[1]<<8|b[2])+i]=v
if not (code and min(code) == 32478 and (set(code) == set(range(min(code), max(code) + 1)))):
    raise AssertionError()
addon=bytes(code[i] for i in sorted(code)); data=bytearray(orig)
def off(addr):return 32+addr-0x4000
if not data[off(20790):off(20800)] == bytes.fromhex('24c69001c4f07450a3f0'):
    raise AssertionError()
if not data[off(24371):off(24373)] == bytes.fromhex('d310'):
    raise AssertionError()
data[off(0x5136):off(0x5140)]=bytes.fromhex('027ede00000000000000')
data[off(0x5f33):off(0x5f35)]=bytes.fromhex('e422')
data.extend(addon)
if (len(data)-32)%2:data.append(0)
data.extend(b'\0\0')
if not len(data) <= 16384:
    raise AssertionError()
struct.pack_into('<H',data,12,len(data)-32)
x=0
for (w,) in struct.iter_unpack('<H',data[32:]):x^=w
struct.pack_into('<H',data,len(data)-2,x)
if not not __import__('functools').reduce(int.__xor__, (x[0] for x in struct.iter_unpack('<H', data[32:])), 0):
    raise AssertionError()
allowed=set(range(12,14))|set(range(off(0x5136),off(0x5140)))|set(range(off(0x5f33),off(0x5f35)))
changed={i for i in range(len(orig)) if orig[i]!=data[i]}
if not changed <= allowed:
    raise AssertionError(sorted(changed - allowed))
if not data[off(20790):off(20793)] == bytes.fromhex('027ede'):
    raise AssertionError()
if not data[off(24371):off(24373)] == bytes.fromhex('e422'):
    raise AssertionError()
(r/('OFFLINE_ONLY_'+stem+'.bin')).write_bytes(data)
lines=[]
for i in range(0,len(data)-32,16):
 c=data[32+i:32+i+16]; addr=0x4000+i; rec=bytes((len(c),addr>>8,addr&255,0))+c;lines.append(':'+rec.hex().upper()+f'{-sum(rec)&255:02X}')
(r/('OFFLINE_ONLY_'+stem+'.ihex')).write_text('\n'.join(lines+[':00000001FF','']))
meta={'original_sha256':hashlib.sha256(orig).hexdigest(),'experimental_sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'code_start':hex(min(code)),'code_end':hex(max(code)),'code_bytes':len(addon),'hardware_approved':False}
(r/manifest).write_text(json.dumps(meta,indent=2)+'\n');print(meta)
