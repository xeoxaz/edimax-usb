"""Read back the recovery archive and both prior immutable research inventories."""
import csv
import hashlib
import json
from pathlib import Path

r=Path(__file__).resolve().parent.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
for name in ('native-extension','unified-extension'):
    folder=r/name
    manifest=json.loads((folder/'ARTIFACT-SHA256.json').read_text())
    for entry in manifest['files']:
        if not sha(folder / entry['path']) == entry['sha256']:
            raise AssertionError(entry['path'])
    checks.append({'folder':name,'files_verified':len(manifest['files']),'unchanged':True})
archive=r/'backups/2026-11-02-windows-baseline'
with (archive/'SHA256.csv').open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
if not len(rows) == 17:
    raise AssertionError()
for row in rows:
    # The original manifest records Windows paths; map only inside this archive.
    suffix=row['Path'].replace('\\','/').split('/backups/2026-11-02-windows-baseline/',1)[1]
    p = (archive / suffix).resolve()
    if not p.is_relative_to(archive.resolve()):
        raise AssertionError()
    if not sha(p).lower() == row['Hash'].lower():
        raise AssertionError(suffix)
checks.append({'folder':'backups/2026-11-02-windows-baseline','files_verified':17,'unchanged':True})
(r/'crystallink/preservation-check.json').write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(checks))
