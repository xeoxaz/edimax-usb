"""Offline uCsim v2 test; never attaches USB or loads hardware."""
from pathlib import Path
import functools, hashlib, json, re, struct, subprocess

r = Path(__file__).resolve().parent
image = (r/'OFFLINE_ONLY_mailbox_vm.bin').read_bytes()
manifest = json.loads((r/'offline-manifest-vm.json').read_text())
if not (len(image) == 16382 and len(image) <= 16384):
    raise AssertionError()
if not struct.unpack_from('<H', image, 12)[0] == len(image) - 32:
    raise AssertionError()
if not functools.reduce(int.__xor__, (x[0] for x in struct.iter_unpack('<H', image[32:])), 0) == 0:
    raise AssertionError()
if not hashlib.sha256(image).hexdigest() == manifest['experimental_sha256']:
    raise AssertionError()

def frame(seq, data, op, length):
    b = [0xd5,seq,*data,op,length,0]
    return b+[functools.reduce(int.__xor__,b,0xa7)]

requests = [(1,[0,0,0,0],2,0),
            (2,[1,2,3,0],3,4),(3,[0,0,0,0],6,0),
            (4,[1,250,12,0],3,4),(5,[0,0,0,0],6,0),
            (6,[2,2,3,0],3,4),(7,[0,0,0,0],6,0)]
cmd=['set memory xram 0x1af 0','run 0x5136 0x5140','dump xram 0x1a0 0x1af']
for seq,data,op,n in requests:
    cmd += ['set memory xram 0x1a0 '+' '.join(hex(x) for x in frame(seq,data,op,n)),
            'set memory xram 0x1af 0xfe','run 0x5136 0x5140','dump xram 0x1a0 0x1af']
cmd += ['quit']
p=subprocess.run(['s51','-q','-c','-',str(r/'OFFLINE_ONLY_mailbox_vm.ihex')],input='\n'.join(cmd)+'\n',text=True,capture_output=True,timeout=30)
(r/'vm-simulator-session.txt').write_text(p.stdout+p.stderr)
if not p.returncode == 0:
    raise AssertionError()
lines=p.stdout.splitlines(); dumps=[]
for i,line in enumerate(lines[:-1]):
    a=re.match(r'^0x01a0\s+((?:[0-9a-f]{2}\s+){8})',line)
    b=re.match(r'^0x01a8\s+((?:[0-9a-f]{2}\s+){8})',lines[i+1])
    if a and b: dumps.append([int(x,16) for x in (a.group(1)+b.group(1)).split()])
if not len(dumps) == len(requests) + 1:
    raise AssertionError()
for request,d in zip(requests,dumps[1:]):
    if not (d[0] == 213 and d[1] == request[0] and (d[6] == request[2]) and (d[7] == 4) and (d[15] == 255)):
        raise AssertionError()
    if not functools.reduce(int.__xor__, d[:10], 0) == 167:
        raise AssertionError()
if not dumps[1][2:6] == [2, 4, 88, 2]:
    raise AssertionError()
if not (dumps[3][2] == 5 and dumps[3][8] == 0):
    raise AssertionError()
if not (dumps[5][2] == 6 and dumps[5][8] == 0):
    raise AssertionError()
if not (dumps[7][8] == 2 and dumps[7][10:14] == [2, 2, 3, 0]):
    raise AssertionError()
print('PASS: v2 INFO, two ADD8 programs including overflow, invalid opcode; simulator only')
