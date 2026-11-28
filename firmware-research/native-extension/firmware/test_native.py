"""Full H2C-dispatch path in uCsim, with an explicitly modeled ROM helper.

Does not model USB interrupts or W1C MMIO semantics. No hardware access.
"""
from pathlib import Path
import functools,json,os,pty,re,select,subprocess,time

root=Path(__file__).resolve().parent
subprocess.run(['python',str(root/'build_sim.py')],check=True,capture_output=True)
master,slave=pty.openpty()
proc=subprocess.Popen(['s51','-q','-c','-','-p','READYXYZ',str(root/'SIM_ONLY_native_combined.ihex')],stdin=slave,stdout=slave,stderr=slave)
os.close(slave)
transcript=[]
def prompt():
    data=b'';deadline=time.monotonic()+10
    while b'READYXYZ' not in data:
        left=deadline-time.monotonic()
        if left<=0: raise TimeoutError(data[-1000:])
        ready,_,_=select.select([master],[],[],left)
        if not ready: raise TimeoutError(data[-1000:])
        data+=os.read(master,65536)
    return data.decode(errors='replace')
def command(text):
    os.write(master,(text+'\n').encode());out=prompt();transcript.append('> '+text+'\n'+out);return out
def setmem(kind,addr,values):
    return command(f'set memory {kind} {addr:#x} '+' '.join(hex(v) for v in values))
def dump(addr,end):
    out=command(f'dump xram {addr:#x} {end:#x}');data=[]
    for line in out.splitlines():
        m=re.match(r'^0x[0-9a-f]+\s+((?:[0-9a-f]{2}\s+)+)',line)
        if m:data.extend(bytes.fromhex(m.group(1)))
    if not len(data) == end - addr + 1:
        raise AssertionError((out, data))
    return bytes(data)
cases=[('ping',0xfe,1,3,4,False,0,0xd5,3),
       ('info',0xfe,2,0,0,False,0,0xd5,88),
       ('add',0xfe,6,250,12,False,0,0xd5,6),
       ('bad_crc',0xfe,3,1,2,True,0,0xd6,0),
       ('bad_op',0xfe,3,1,2,False,0,0xd7,0),
       ('busy_native',0xfe,1,0,0,False,255,None,None),
       ('unknown_stock_id',0xfd,1,0,0,False,0,None,None),
       ('unextended_custom',0x7e,1,0,0,False,0,None,None)]
results=[]
try:
    prompt()
    for name,raw,op,a,b,bad,flag,marker,value in cases:
        nonce=0x12;payload=[op,nonce,a,b];crc=functools.reduce(int.__xor__,payload,0xa7)^(1 if bad else 0)
        setmem('sfr',0x81,[0xc3]);setmem('iram',0xc2,[0x4e,0x51])
        setmem('sfr',0xa8,[0x80]);setmem('sfr',0xd0,[0])
        setmem('xram',0x1cc,[1]);setmem('xram',0x8b51,[0]);setmem('xram',0x8b53,[0x23])
        setmem('xram',0x1c6,[0]);setmem('xram',0x1cb,[0])
        setmem('xram',0x1d0,[raw,a,b,crc]);setmem('xram',0x88,[op,nonce])
        sentinel=bytes.fromhex('830011223344556677880000000000')
        setmem('xram',0x1a0,sentinel);setmem('xram',0x1af,[flag])
        out=command('run 0x5559 0x514e')
        if not 'SP 0xc1' in out:
            raise AssertionError(out)
        memory=dump(0x1a0,0x1af)
        if marker is not None:
            if not memory[:5] == bytes([79, 35, marker, nonce, value]):
                raise AssertionError((name, memory.hex()))
            if not functools.reduce(int.__xor__, memory[2:6], 0) == 167:
                raise AssertionError()
            if not memory[15] == 255:
                raise AssertionError()
            if not dump(35667, 35667) == b'$':
                raise AssertionError()
            if not dump(459, 459) == b'\x80':
                raise AssertionError()
        else:
            if not (memory[:15] == sentinel and memory[15] == flag):
                raise AssertionError((name, memory.hex()))
            if not dump(35667, 35667) == b'#':
                raise AssertionError()
        if not dump(35665, 35665) == b'\x01':
            raise AssertionError()
        results.append({'case':name,'pass':True,'mailbox':memory.hex()})
    (root/'simulation-results.json').write_text(json.dumps({'cases':results,'ROM_model':'29d9 generic XDATA read; not an actual ROM dump','W1C_modeled':False},indent=2)+'\n')
    print('PASS: full H2C dispatch/stock C2H path, eight cases; ROM helper modeled; no hardware')
finally:
    (root/'simulation-transcript.txt').write_text('\n'.join(transcript))
    proc.terminate();proc.wait(timeout=5);os.close(master)
