from pathlib import Path
import functools,subprocess,re,os,pty,select,time
root=Path(__file__).resolve().parent
cases=[(op,n,0xd5,0xfe) for op in (3,4) for n in range(256)]+[(4,0,0xd4,0xfe),(4,0,0xd5,0xfd),(4,0,0xd5,0xff)]
master,slave=pty.openpty();p=subprocess.Popen(['s51','-q','-c','-','-p','READYXYZ',str(root/'OFFLINE_ONLY_mailbox.ihex')],stdin=slave,stdout=slave,stderr=slave);os.close(slave)
def readprompt():
 data=b'';deadline=time.monotonic()+10
 while b'READYXYZ' not in data:
  left = deadline - time.monotonic()
  if not left > 0:
      raise AssertionError(repr(data[-500:]))
  ready, _, _ = select.select([master], [], [], left)
  if not ready:
      raise AssertionError(repr(data[-500:]))
  data += os.read(master, 16384)
 return data.decode(errors='replace')
def command(s):os.write(master,(s+'\n').encode());return readprompt()
try:
 readprompt()
 for s in ['set memory sfr 0x81 0xc1','set memory sfr 0xf0 0x6b','set memory sfr 0xd0 0x84','set memory iram 0 0x10 0x21 0x32 0x43 0x54 0x65 0x76 0x87','set memory xram 0x19f 0x4d','set memory xram 0x1ae 0x5e','set memory xram 0x1b0 0x6f','set memory xram 0x1aa 0x11 0x22 0x33 0x44']:command(s)
 for op,n,magic,flag in cases:
  v=[magic,n,0xa1,0xb2,0xc3,0xd4,op,n,0];v+=[functools.reduce(int.__xor__,v,0xa7)]
  command('set memory xram 0x1a0 '+' '.join(hex(x) for x in v));command('set memory xram 0x1af '+hex(flag));command('run 0x5136 0x5140');out=command('dump xram 0x19f 0x1b0');d=[]
  for line in out.splitlines():
   m=re.match(r'^0x[0-9a-f]+\s+((?:[0-9a-f]{2}(?:\s+|$))+)',line)
   if m:d.extend(int(x,16) for x in m.group(1).split())
  if not len(d) == 18:
      raise AssertionError((op, n, out))
  if not (d[0] == 77 and d[15] == 94 and (d[17] == 111)):
      raise AssertionError((op, n, d))
  if flag != 254:
      if not (d[16] == flag and d[1:11] == v):
          raise AssertionError()
  else:
      if not (d[16] == 255 and functools.reduce(int.__xor__, d[1:11], 0) == 167):
          raise AssertionError()
      if not d[9] == (1 if magic != 213 or n != (4 if op == 3 else 0) else 0):
          raise AssertionError((op, n, d))
 print('PASS: 512 length cases, invalid magic, FD/FF idle, adjacent canaries')
finally:
 p.terminate();p.wait(timeout=5);os.close(master)
