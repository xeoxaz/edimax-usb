"""Full dispatcher simulation; explicit ROM substitutions, no hardware timing proof."""
import argparse,functools,json,os,pty,re,select,subprocess,time
from pathlib import Path
r=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('profile',choices=['unified-v1','unified-v2']);args=p.parse_args()
image=(r/f'manifests/{args.profile}.bin').read_bytes()
mem={0x4000+i:b for i,b in enumerate(image[32:])}
for a,data in [(0x29d9,'bb0004e9f8e6228a838982e022'),(0x3754,'22')]:
    for i,b in enumerate(bytes.fromhex(data)):mem[a+i]=b
lines=[];addresses=sorted(mem);i=0
while i<len(addresses):
    a=addresses[i];data=[mem[a]];i+=1
    while i<len(addresses) and addresses[i]==a+len(data) and len(data)<16:data.append(mem[addresses[i]]);i+=1
    b=bytes([len(data),a>>8,a&255,0,*data]);lines.append(':'+b.hex().upper()+f'{-sum(b)&255:02X}')
path=r/f'firmware/SIM_ONLY_{args.profile}.ihex';path.write_text('\n'.join(lines+[':00000001FF','']))
master,slave=pty.openpty();proc=subprocess.Popen(['s51','-q','-c','-','-p','READYXYZ',str(path)],stdin=slave,stdout=slave,stderr=slave);os.close(slave);transcript=[]
def prompt():
    buf=b'';deadline=time.monotonic()+10
    while b'READYXYZ' not in buf:
        left=deadline-time.monotonic()
        if left<=0 or not select.select([master],[],[],left)[0]:raise TimeoutError(buf[-500:])
        buf+=os.read(master,65536)
    return buf.decode(errors='replace')
def command(s):
    os.write(master,(s+'\n').encode());v=prompt();transcript.append('> '+s+'\n'+v);return v
def setmem(kind,a,data):command(f'set memory {kind} {a:#x} '+' '.join(hex(x) for x in data))
def dump(a,b):
    v=command(f'dump xram {a:#x} {b:#x}');buf=[]
    for line in v.splitlines():
        m=re.match(r'^0x[0-9a-f]+\s+((?:[0-9a-f]{2}\s+)+)',line)
        if m:buf.extend(bytes.fromhex(m[1]))
    if not len(buf) == b - a + 1:
        raise AssertionError((a, b, v))
    return bytes(buf)
cases=[('ping',1,0,0,4 if args.profile=='unified-v1' else 5,0xd5,False),('info',2,0,0,88,0xd5,False)]
for a,b in [(0,0),(255,1),(250,12),(255,255),(37,99),(128,128)]:
    cases.append((f'legacy_add_{a}_{b}',0x81,a,b,(a+b)%256,0xd5,False))
cases.extend([('badcrc',0x81,1,2,0,0xd6,True),('badop',0xff,1,2,0,0xd7,False)])
if args.profile=='unified-v2':
    for a in [0,1,127,128,255]:
        for b in [0,1,127,128,255]:
            cases.extend([(f'add_{a}_{b}',0x83,a,b,(a+b)%256,0xd5,False),(f'sub_{a}_{b}',0x84,a,b,(a-b)%256,0xd5,False),(f'cmp_{a}_{b}',0x85,a,b,0 if a==b else (255 if a<b else 1),0xd5,False)])
    for op in [0x82,0x86,0x87,0x88]:
        for a in [0,37,255]:cases.append((f'identity_{op}_{a}',op,a,0,a,0xd5,False))
    for op in [0x86,0x87]:
        cases.extend([(f'index15_{op}',op,77,15,77,0xd5,False),(f'index16_{op}',op,77,16,0,0xd7,False)])
    for op in [0x82,0x88]:cases.append((f'reserved_{op}',op,77,1,0,0xd7,False))
results=[]
try:
    prompt()
    for name,op,a,b,expected,marker,bad in cases:
        nonce=0x12;crc=functools.reduce(int.__xor__,[op,nonce,a,b],0xa7)^(1 if bad else 0)
        setmem('sfr',0x81,[0xc3]);setmem('iram',0xc2,[0x4e,0x51]);setmem('sfr',0xa8,[0x80]);setmem('sfr',0xd0,[0])
        for addr,data in [(0x1cc,[1]),(0x8b51,[0]),(0x8b53,[0x23]),(0x1c6,[0]),(0x1cb,[0]),(0x1d0,[0xfe,a,b,crc]),(0x88,[op,nonce]),(0x1a0,[0]*16)]:setmem('xram',addr,data)
        stopped = command('run 0x5559 0x514e')
        if not 'SP 0xc1' in stopped:
            raise AssertionError()
        response=dump(0x1a0,0x1af)
        if not response[:5] == bytes([79, 35, marker, nonce, expected]):
            raise AssertionError((name, response.hex(), expected))
        if not (functools.reduce(int.__xor__, response[2:6], 0) == 167 and response[-1] == 255):
            raise AssertionError()
        if not (dump(35665, 35665) == b'\x01' and dump(35667, 35667) == b'$'):
            raise AssertionError()
        results.append({'case':name,'passed':True,'response':response[:6].hex()})
    (r/f'firmware/{args.profile}-simulation.json').write_text(json.dumps({'cases':results,'hardware_evidence':False,'limitations':'ROM read/delay modeled; USB timing, W1C and full asynchronous interrupts not modeled'},indent=2)+'\n')
    print(f'PASS: {len(results)} full-dispatch model cases; no hardware access')
finally:
    (r/f'firmware/{args.profile}-simulation.txt').write_text('\n'.join(transcript));proc.terminate();proc.wait(timeout=5);os.close(master)
