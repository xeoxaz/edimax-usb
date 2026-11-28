"""Offline arbitration model; ROM generic read is an explicit approximation."""
from pathlib import Path
import functools,json,os,pty,re,select,subprocess,time

r=Path(__file__).resolve().parent
mem={}
for line in (r/'SIM_ONLY_native_combined.ihex').read_text().splitlines():
    b = bytes.fromhex(line[1:])
    if not sum(b) % 256 == 0:
        raise AssertionError()
    if b[3]==0:
        for i,v in enumerate(b[4:-1]):mem[(b[1]<<8|b[2])+i]=v
# Test-only Keil generic read model: tag 0 = indirect IRAM, nonzero = XDATA.
# Actual chip ROM has NOT been dumped; additional tag/flag effects are unknown.
for i,v in enumerate(bytes.fromhex('bb0004e9f8e6228a838982e022')):mem[0x29d9+i]=v
out=[]; addresses=sorted(mem);i=0
while i<len(addresses):
    a=addresses[i];chunk=[mem[a]];i+=1
    while i<len(addresses) and addresses[i]==a+len(chunk) and len(chunk)<16:
        chunk.append(mem[addresses[i]]);i+=1
    q=bytes([len(chunk),a>>8,a&255,0,*chunk]);out.append(':'+q.hex().upper()+f'{-sum(q)&255:02X}')
image=r/'SIM_ONLY_interleave_model.ihex';image.write_text('\n'.join(out+[':00000001FF','']))
master,slave=pty.openpty();p=subprocess.Popen(['s51','-q','-c','-','-p','READYXYZ',str(image)],stdin=slave,stdout=slave,stderr=slave);os.close(slave)
transcript=[]
def prompt():
    data=b'';deadline=time.monotonic()+10
    while b'READYXYZ' not in data:
        left=deadline-time.monotonic()
        if left<=0:raise TimeoutError(data[-1000:])
        ready,_,_=select.select([master],[],[],left)
        if not ready:raise TimeoutError(data[-1000:])
        data+=os.read(master,65536)
    return data.decode(errors='replace')
def command(s):
    os.write(master,(s+'\n').encode());v=prompt();transcript.append('> '+s+'\n'+v);return v
def setmem(kind,a,values):return command(f'set memory {kind} {a:#x} '+' '.join(hex(x) for x in values))
def dump(a,b):
    s=command(f'dump xram {a:#x} {b:#x}');v=[]
    for line in s.splitlines():
        m=re.match(r'^0x[0-9a-f]+\s+((?:[0-9a-f]{2}\s+)+)',line)
        if m:v.extend(bytes.fromhex(m.group(1)))
    if not len(v) == b - a + 1:
        raise AssertionError((s, v))
    return bytes(v)
def stack():
    setmem('sfr',0x81,[0xc3]);setmem('iram',0xc2,[0x4e,0x51]);setmem('sfr',0xa8,[0x80]);setmem('sfr',0xd0,[0])
try:
    prompt();payload=bytes.fromhex('1122334455667788')
    setmem('iram',0x56,payload);setmem('xram',0x1af,[0]);setmem('xram',0x8b53,[0x23]);setmem('xram',0x1cb,[0]);stack()
    command('run 0x5fa4 0x514e');stock=dump(0x1a0,0x1af)
    if not (stock[:10] == bytes([131, 35]) + payload and stock[15] == 255):
        raise AssertionError(stock.hex())
    if not dump(35667, 35667) == b'$':
        raise AssertionError()
    # Submit custom ping while unacknowledged stock event owns the mailbox.
    op,nonce,a,b=1,0x12,3,4; crc=functools.reduce(int.__xor__,[op,nonce,a,b],0xa7)
    def h2c():
        stack();setmem('xram',0x1cc,[1]);setmem('xram',0x8b51,[0]);setmem('xram',0x1d0,[0xfe,a,b,crc]);setmem('xram',0x88,[op,nonce]);command('run 0x5559 0x514e')
    h2c()
    busy = dump(416, 431)
    if not busy == stock:
        raise AssertionError((stock.hex(), busy.hex()))
    if not dump(35667, 35667) == b'$':
        raise AssertionError()
    setmem('xram',0x1af,[0]);h2c();reply=dump(0x1a0,0x1af)
    if not (reply[:5] == bytes([79, 36, 213, nonce, 3]) and reply[15] == 255):
        raise AssertionError(reply.hex())
    if not functools.reduce(int.__xor__, reply[2:6], 0) == 167:
        raise AssertionError()
    (r/'sender-interleave-results.json').write_text(json.dumps({'stock':stock.hex(),'busy':busy.hex(),'response':reply.hex(),'model':'29d9 generic IRAM/XDATA read approximate; no USB, interrupts, MMIO side effects or W1C modeled','hardware_evidence':False},indent=2)+'\n')
    print('PASS modeled stock event, busy preservation, ACK and custom retry; simulator only')
finally:
    (r/'sender-interleave-transcript.txt').write_text('\n'.join(transcript));p.terminate();p.wait(timeout=5);os.close(master)
