"""Reproducible unified profile; imports the already tested pure firmware builder."""
import argparse,json,subprocess,sys,tempfile,shutil,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent
sys.path.insert(0,str(r.parent/'native-extension'))
from core import build,parse_ihex
p=argparse.ArgumentParser();p.add_argument('profile',choices=['unified-v1','unified-v2']);p.add_argument('--check',action='store_true');args=p.parse_args()
stem=args.profile.replace('-','_')
original=(r.parent/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin').read_bytes()
with tempfile.TemporaryDirectory(prefix='edimax-unified-build-') as tmp:
    t=Path(tmp);shutil.copyfile(r/f'firmware/{stem}.asm',t/f'{stem}.asm')
    for cmd in (['sdas8051','-los',f'{stem}.asm'],['sdld','-i',f'{stem}.rel']):subprocess.run(cmd,cwd=t,check=True)
    appendix=parse_ihex((t/f'{stem}.ihx').read_text())
    data,m=build(original,[(0x54dc,bytes.fromhex('5551'),bytes.fromhex('7ede')),(0x5137,b'\xc6',b'\x96')],appendix,args.profile)
    for a,b in [(0x5f33,0x5fa4),(0x5559,0x56a2),(0x60f2,0x62b0)]:
        start,end=32+a-0x4000,32+b-0x4000
        if not data[start:end] == original[start:end]:
            raise AssertionError()
    for suffix in ('ihx','lst','sym'):
        if not args.check:shutil.copyfile(t/f'{stem}.{suffix}',r/f'firmware/{stem}.{suffix}')
m['program_storage']='host RAM only; one synchronous instruction in device H2C scratch'
m['application_sram_verified_bytes']=0
m['source_sha256']=hashlib.sha256((r/f'firmware/{stem}.asm').read_bytes()).hexdigest()
if args.check:
    if not (r / f'manifests/{args.profile}.bin').read_bytes() == data:
        raise AssertionError()
    if not json.loads((r / f'manifests/{args.profile}.json').read_text()) == m:
        raise AssertionError()
else:
    (r/f'manifests/{args.profile}.bin').write_bytes(data)
    (r/f'manifests/{args.profile}.json').write_text(json.dumps(m,indent=2)+'\n')
print(json.dumps(m,indent=2))
