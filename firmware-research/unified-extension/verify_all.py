"""Offline artifact/regression verification. It never loads a driver or opens USB."""
import hashlib,json,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parent;checks=[]
def run(args):
    p=subprocess.run(args,cwd=r,capture_output=True,text=True)
    checks.append({'command':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    if p.returncode:raise RuntimeError(f'Failed offline check: {args}')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
try:
    run([sys.executable,'-m','unittest','discover','-s',str(r),'-p','test_*.py','-v'])
    for profile in ('unified-v1','unified-v2'):
        image=r/f'manifests/{profile}.bin';manifest=r/f'manifests/{profile}.json'
        before=(digest(image),manifest.read_bytes())
        run([sys.executable,str(r/'build.py'),profile,'--check'])
        if not (digest(image), manifest.read_bytes()) == before:
            raise AssertionError('Non-deterministic rebuild')
        # Bind the preserved simulation input to the exact rebuilt code payload.
        mem={}
        for line in (r/f'firmware/SIM_ONLY_{profile}.ihex').read_text().splitlines():
            data = bytes.fromhex(line[1:])
            if not sum(data) % 256 == 0:
                raise AssertionError()
            if data[3]==0:
                address=data[1]*256+data[2]
                mem.update({address+i:v for i,v in enumerate(data[4:-1])})
        payload=image.read_bytes()[32:]
        if not bytes((mem[16384 + i] for i in range(len(payload)))) == payload:
            raise AssertionError()
        sim=json.loads((r/f'firmware/{profile}-simulation.json').read_text())
        if not (all((x['passed'] for x in sim['cases'])) and len(sim['cases']) == (10 if profile == 'unified-v1' else 103)):
            raise AssertionError()
        checks.append({'profile':profile,'sha256':digest(image),'byte_identical_rebuild':True,'preserved_model_cases':len(sim['cases']),'simulation_is_hardware_evidence':False})
    run([sys.executable,str(r/'verify_hardware.py'),'v1-01'])
    run([sys.executable,str(r/'verify_hardware.py'),'v2-02','--partial'])
    run([sys.executable,str(r/'verify_hardware.py'),'v2-04','--partial'])
    run([sys.executable,str(r/'verify_hardware.py'),'v2-05'])
    run([sys.executable,str(r/'verify_network.py'),'v2-05','throughput-host-475ccc0285114b2ea2610cf6a3a36c9c'])
    previous=r.parent/'native-extension'
    inventory=json.loads((previous/'ARTIFACT-SHA256.json').read_text())
    for entry in inventory['files']:
        if not digest(previous / entry['path']) == entry['sha256']:
            raise AssertionError(entry['path'])
    checks.append({'prior_native_artifacts_unchanged':len(inventory['files'])})
    run([sys.executable,str(previous/'regression.py')])
    status={'offline_verification_passed':True,'checks':checks,'scope':'Builds, host tests and recorded evidence; not a claim that every hardware workload passed'}
except Exception as e:
    status={'offline_verification_passed':False,'error':str(e),'checks':checks}
    (r/'offline-verification.json').write_text(json.dumps(status,indent=2)+'\n')
    raise
(r/'offline-verification.json').write_text(json.dumps(status,indent=2)+'\n')
print('PASS: host tests, exact rebuilds, model/image linkage, physical bytecode evidence, preserved original regressions')
