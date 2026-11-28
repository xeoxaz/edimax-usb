#!/usr/bin/env python3
import os, subprocess, pathlib, json, platform, hashlib
root=pathlib.Path('/lib/modules')/platform.release()
result={}
for path in sorted(root.rglob('*.ko')):
    proc=subprocess.run(['modprobe','--dump-modversions',str(path)],capture_output=True,text=True)
    if proc.returncode: continue
    for line in proc.stdout.splitlines():
        parts=line.split()
        if len(parts)!=2: continue
        crc,symbol=parts
        result.setdefault(symbol,{}).setdefault(crc,[]).append(str(path))
output={'kernel_release':platform.release(),'provenance':'modprobe --dump-modversions of installed modules; import CRCs only, not exported symbol metadata','symbols':result}
path=pathlib.Path('/root/edimax-native-build/installed-import-crcs.json'); path.write_text(json.dumps(output,sort_keys=True,indent=2))
print('Recorded',len(result),'symbols; conflicting CRCs',sum(len(v)>1 for v in result.values()),'file',path)
