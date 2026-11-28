from pathlib import Path
import re,json
p=Path('/mnt/c/Lab/edimax-usb/firmware-research/native-extension/build-environment/layout-evidence'); results={}
for f in sorted(p.glob('*-runtime.txt')):
 t=f.name[:-12]; o=p/(t+'-object.txt')
 def spans(x):
  rows=[]
  for l in x.read_text().splitlines():
   if ';' not in l: continue
   m=re.search(r'/\*\s*(\d+(?::\s*\d+)?)\s+(\d+)\s*\*/',l)
   if m: rows.append((m.group(1).replace(' ',''),m.group(2)))
  return rows
 a,b=spans(f),spans(o); results[t]={'runtime_count':len(a),'object_count':len(b),'offset_size_sequences_match':a==b}
(p/'whole-type-offsets.json').write_text(json.dumps(results,indent=2)); print(json.dumps(results,indent=2))
