from pathlib import Path
import subprocess,re
r=Path(__file__).resolve().parent; orig=r.parent/'offline-analysis/tmsc-original.ihex'; exp=r/'OFFLINE_ONLY_mailbox.ihex'
for val in (0,1):
 states=[]
 for img in (orig,exp):
  cmds='set memory sfr 0x81 0xc1\nset memory sfr 0xf0 0x6b\nset memory sfr 0xd0 0x84\nset memory sfr 0xe0 '+hex(val)+'\nset memory iram 0 0x10 0x21 0x32 0x43 0x54 0x65 0x76 0x87\nset memory xram 0x1af 0xfd\nrun 0x5136 0x5140\nquit\n'
  p=subprocess.run(['s51','-q','-c','-',str(img)],input=cmds,text=True,capture_output=True,timeout=10);o=p.stdout
  m=re.search(r'R0 R1 R2 R3 R4 R5 R6 R7\s+([0-9a-f ]+)\s+@R0.*?ACC=\s*(0x[0-9a-f]+).*?B=\s*(0x[0-9a-f]+).*?PSW=\s*(0x[0-9a-f]+).*?SP\s+(0x[0-9a-f]+).*?DPTR=\s*(0x[0-9a-f]+)',o,re.S)
  if not m:
      raise AssertionError((img, o[-1500:]))
  states.append(m.groups())
 if not states[0] == states[1]:
     raise AssertionError((val, states))
print('PASS: original/patch posthook registers A=0/1, R0-R7, B, PSW, SP=c1 and DPTR match for idle FD')
