from pathlib import Path
import hashlib,json
r = Path(__file__).resolve().parent
orig = (r.parents[1] / 'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin').read_bytes()
if not hashlib.sha256(orig).hexdigest() == 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286':
    raise AssertionError()
mem = {16384 + i: b for i, b in enumerate(orig[32:])}
for line in (r/'native.ihx').read_text().splitlines():
 b = bytes.fromhex(line[1:])
 if not sum(b) % 256 == 0:
     raise AssertionError()
 if b[3]==0:
  for i,x in enumerate(b[4:4+b[0]]):mem[(b[1]<<8|b[2])+i]=x
if not bytes((mem[a] for a in (21724, 21725))) == bytes.fromhex('5551'):
    raise AssertionError()
mem[21724] = 126
mem[21725] = 222
if not mem[20791] == 198:
    raise AssertionError()
mem[20791] = 150
# SIMULATOR ONLY: replace unavailable ROM generic-XDATA-read 0x29d9 with modeled MOV DPTR,R2:R1; MOVX A,@DPTR; RET.
for i,b in enumerate(bytes.fromhex('8a838982e022')):mem[0x29d9+i]=b
lines=[]
addresses=sorted(mem); k=0
while k<len(addresses):
 addr=addresses[k]; chunk=[mem[addr]]; k+=1
 while k<len(addresses) and addresses[k]==addr+len(chunk) and len(chunk)<16:
  chunk.append(mem[addresses[k]]); k+=1
 rec=bytes((len(chunk),addr>>8,addr&255,0,*chunk));lines.append(':'+rec.hex().upper()+f'{-sum(rec)&255:02X}')
(r/'SIM_ONLY_native_combined.ihex').write_text('\n'.join(lines+[':00000001FF','']))
d={'origin_sha256':hashlib.sha256(orig).hexdigest(),'patches':[{'code_address':'0x54dc','from':'5551','to':'7ede'},{'code_address':'0x5137','from':'c6','to':'96'}],'append_start':'0x7ede','stock_sender_unchanged':True,'simulator_ROM_stub_at':'0x29d9','hardware_ready':False}
(r/'build-descriptor.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
