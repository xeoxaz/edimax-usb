"""uCsim mailbox-wait model; ROM read/delay are substitutes, not hardware timing."""
from pathlib import Path
import functools,json,os,pty,re,select,subprocess,time
r=Path(__file__).resolve().parent
def parse(path):
    mem={}
    for line in path.read_text().splitlines():
        b = bytes.fromhex(line[1:])
        if not sum(b) % 256 == 0:
            raise AssertionError()
        if b[3]==0:
            for i,v in enumerate(b[4:-1]):mem[(b[1]<<8|b[2])+i]=v
    return mem
mem={a:v for a,v in parse(r/'SIM_ONLY_native_combined.ihex').items() if a<0x7ede}
mem.update(parse(r/'native_wait.ihx'))
# Model Keil generic read for IRAM/XDATA only; delay is an immediate RET.
for start,data in [(0x29d9,'bb0004e9f8e6228a838982e022'),(0x3754,'22')]:
    for i,v in enumerate(bytes.fromhex(data)):mem[start+i]=v
out=[]; keys=sorted(mem);i=0
while i<len(keys):
    a=keys[i];buf=[mem[a]];i+=1
    while i<len(keys) and keys[i]==a+len(buf) and len(buf)<16:buf.append(mem[keys[i]]);i+=1
    row=bytes([len(buf),a>>8,a&255,0,*buf]);out.append(':'+row.hex().upper()+f'{-sum(row)&255:02X}')
img=r/'SIM_ONLY_wait_model.ihex';img.write_text('\n'.join(out+[':00000001FF','']))
master,slave=pty.openpty();p=subprocess.Popen(['s51','-q','-c','-','-p','READYXYZ',str(img)],stdin=slave,stdout=slave,stderr=slave);os.close(slave); transcript=[]
def prompt():
    data=b'';deadline=time.monotonic()+60
    while b'READYXYZ' not in data:
        left=deadline-time.monotonic()
        if left<=0:raise TimeoutError(data[-1000:])
        ready,_,_=select.select([master],[],[],left)
        if not ready:raise TimeoutError(data[-1000:])
        data+=os.read(master,65536)
    return data.decode(errors='replace')
def command(s):
    os.write(master,(s+'\n').encode());out=prompt();transcript.append('> '+s+'\n'+out);return out
def setmem(kind,a,data):return command(f'set memory {kind} {a:#x} '+' '.join(hex(x) for x in data))
def dump(a,b):
    s=command(f'dump xram {a:#x} {b:#x}');data=[]
    for line in s.splitlines():
        m=re.match(r'^0x[0-9a-f]+\s+((?:[0-9a-f]{2}\s+)+)',line)
        if m:data.extend(bytes.fromhex(m.group(1)))
    if not len(data) == b - a + 1:
        raise AssertionError((s, data))
    return bytes(data)
def stack():
    setmem('sfr',0x81,[0xc3]);setmem('iram',0xc2,[0x4e,0x51]);setmem('sfr',0xa8,[0x80]);setmem('sfr',0xd0,[0])
def stock():
    setmem('iram',0x56,bytes.fromhex('1122334455667788'));setmem('xram',0x1af,[0]);setmem('xram',0x8b53,[0x23]);setmem('xram',0x1cb,[0]);setmem('xram',0x1c6,[0]);stack();command('run 0x5fa4 0x514e');v=dump(0x1a0,0x1af)
    if not (v[:10] == bytes.fromhex('83231122334455667788') and v[-1] == 255):
        raise AssertionError()
    return v
def prepare_h2c():
    stack();op,nonce,a,b=1,0x12,3,4;crc=functools.reduce(int.__xor__,[op,nonce,a,b],0xa7)
    setmem('xram',0x1cc,[1]);setmem('xram',0x8b51,[0]);setmem('xram',0x1d0,[0xfe,a,b,crc]);setmem('xram',0x88,[op,nonce])
try:
    prompt();before=stock();prepare_h2c()
    stopped = command('run 0x5559 0x747d')
    if not ('0x00747d' in stopped.lower() or '0x747d' in stopped.lower()):
        raise AssertionError(stopped)
    if not dump(416, 431) == before:
        raise AssertionError()
    command('step 1');command('step 1')  # Modeled ROM RET, one busy iteration.
    setmem('xram',0x1af,[0]);command('run 0x7480 0x514e');reply=dump(0x1a0,0x1af)
    if not (reply[:5] == bytes([79, 36, 213, 18, 3]) and reply[-1] == 255):
        raise AssertionError(reply.hex())
    if not functools.reduce(int.__xor__, reply[2:6], 0) == 167:
        raise AssertionError()
    before2=stock();prepare_h2c();command('run 0x5559 0x514e');timed=dump(0x1a0,0x1af)
    if not timed == before2:
        raise AssertionError((before2.hex(), timed.hex()))
    if not dump(454, 454)[0] & 16:
        raise AssertionError()
    if not dump(35667, 35667) == b'%':
        raise AssertionError()
    result={'stock':before.hex(),'after_ack':reply.hex(),'timeout_preserved':timed.hex(),'timeout_debug_bit':True,'sequence_after_timeout':0x25,'hardware_evidence':False,'limitations':'ROM read and delay stubs are approximations; no USB timing, MMIO side effects, or interrupts modeled'}
    (r/'sender-wait-results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS: modeled stock busy, host ACK releases waiter, timeout preserves native frame; simulator only')
finally:
    (r/'sender-wait-transcript.txt').write_text('\n'.join(transcript));p.terminate();p.wait(timeout=5);os.close(master)
