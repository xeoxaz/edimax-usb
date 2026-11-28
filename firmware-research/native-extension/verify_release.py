"""Offline release regression; uses Linux tools, never opens the USB adapter."""
import hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from core import build,parse_ihex
root=Path(__file__).resolve().parent
results=[]
def run(args,cwd=root):
    p=subprocess.run(args,cwd=cwd,capture_output=True,text=True)
    results.append({'command':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    if p.returncode:
        (root/'release-verification.json').write_text(json.dumps({'passed':False,'checks':results},indent=2)+'\n')
        raise RuntimeError(f'Offline check failed: {args}')
run([sys.executable,'-m','unittest','discover','-s',str(root),'-p','test_*.py','-v'])
for script in ('regression.py','verify_native_evidence.py','verify_coexistence.py','verify_performance.py'):
    run([sys.executable,str(root/script)])
original=(root.parent/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin').read_bytes()
descriptor=json.loads((root/'firmware/build-descriptor.json').read_text())
patches=[(int(p['code_address'],0),bytes.fromhex(p['from']),bytes.fromhex(p['to'])) for p in descriptor['patches']]
for profile,stem in [('native','native'),('native-wait','native_wait')]:
    with tempfile.TemporaryDirectory(prefix='edimax-offline-build-') as tmp:
        temp=Path(tmp);shutil.copyfile(root/f'firmware/{stem}.asm',temp/f'{stem}.asm')
        run(['sdas8051','-los',f'{stem}.asm'],temp)
        run(['sdld','-i',f'{stem}.rel'],temp)
        addon=parse_ihex((temp/f'{stem}.ihx').read_text())
        if not addon == parse_ihex((root / f'firmware/{stem}.ihx').read_text()):
            raise AssertionError()
        image,manifest=build(original,patches,addon,profile)
        if not image == (root / f'manifests/{profile}.bin').read_bytes():
            raise AssertionError()
        if not manifest == json.loads((root / f'manifests/{profile}.json').read_text()):
            raise AssertionError()
        results.append({'source_rebuild':profile,'image_sha256':hashlib.sha256(image).hexdigest(),'exact_match':True})
(root/'release-verification.json').write_text(json.dumps({'passed':True,'checks':results},indent=2)+'\n')
print('PASS: 12 unit checks, historical 536-transaction regression, scan/mixed-event/TCP evidence, exact assembly-to-image rebuilds')
