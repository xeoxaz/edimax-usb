from pathlib import Path
import functools,subprocess,re
root=Path(__file__).resolve().parent
cmds=['set memory xram 0x1af 0','run 0x5136 0x5140','dump xram 0x1a0 0x1af']
def frame(seq,data,op,n,bad=False):
 a=[0xd5,seq,*data,op,n,0];a.append(functools.reduce(int.__xor__,a,0xa7)^(1 if bad else 0));return a
for seq,data,op,n,bad in [(1,[1,2,3,4],3,4,False),(2,[0,0,0,0],4,0,False),(3,[0,0,0,0],2,0,False),(4,[0,0,0,0],5,0,False),(5,[0,0,0,0],0x77,0,False),(6,[0,0,0,0],1,0,True),(7,[0,0,0,0],1,0,False),(8,[0,0,0,0],4,1,False)]:
 f=frame(seq,data,op,n,bad);cmds+=['set memory xram 0x1a0 '+' '.join(hex(x) for x in f),'set memory xram 0x1af 0xfe','run 0x5136 0x5140','dump xram 0x1a0 0x1af']
cmds+=['quit']
p = subprocess.run(['s51', '-q', '-c', '-', str(root / 'OFFLINE_ONLY_mailbox.ihex')], input='\n'.join(cmds) + '\n', text=True, capture_output=True, timeout=30)
(root / 'simulator-session.txt').write_text(p.stdout + p.stderr)
if not p.returncode == 0:
    raise AssertionError()
lines=p.stdout.splitlines(); dumps=[]
for i,line in enumerate(lines[:-1]):
 m=re.match(r'^0x01a0\s+((?:[0-9a-f]{2}\s+){8})',line); n=re.match(r'^0x01a8\s+((?:[0-9a-f]{2}\s+){8})',lines[i+1])
 if m and n:dumps.append([int(x,16) for x in (m.group(1)+n.group(1)).split()])
if not len(dumps) == 9:
    raise AssertionError(len(dumps))
if not (dumps[0][0] == 213 and dumps[0][15] == 253):
    raise AssertionError()
for d in dumps[1:]:
    if not (d[15] == 255 and functools.reduce(int.__xor__, d[:10], 0) == 167):
        raise AssertionError()
if not dumps[1][10:14] == [1, 2, 3, 4]:
    raise AssertionError()
if not dumps[2][2:6] == [1, 2, 3, 4]:
    raise AssertionError()
if not dumps[3][2:6] == [1, 4, 88, 2]:
    raise AssertionError()
if not dumps[4][10:14] == [0, 0, 0, 0]:
    raise AssertionError()
if not (dumps[5][8] == 2 and dumps[6][8] == 1):
    raise AssertionError()
if not (dumps[7][2:6] == [0, 0, 0, 0] and dumps[7][8] == 0):
    raise AssertionError()
if not dumps[8][8] == 1:
    raise AssertionError()
print('PASS: initialization, write, read, info, clear, unsupported, invalid checksum, ping, invalid length; offline 8051 simulation only')
