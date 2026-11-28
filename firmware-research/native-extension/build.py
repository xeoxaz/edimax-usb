"""Build traceable experimental profiles without modifying historical artifacts."""
from pathlib import Path
import argparse,json
from core import build,parse_ihex,ORIGINAL_SHA256,APPEND_BASE

r=Path(__file__).resolve().parent; root=r.parent
original=root/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin'
profiles={
 'legacy-v1':(root/'live-experiments/mailbox.ihx',[(0x5136,bytes.fromhex('24c69001c4f07450a3f0'),bytes.fromhex('027ede00000000000000')),(0x5f33,bytes.fromhex('d310'),bytes.fromhex('e422'))]),
 'legacy-v2':(root/'live-experiments/mailbox_vm.ihx',[(0x5136,bytes.fromhex('24c69001c4f07450a3f0'),bytes.fromhex('027ede00000000000000')),(0x5f33,bytes.fromhex('d310'),bytes.fromhex('e422'))]),
}
p=argparse.ArgumentParser();p.add_argument('profile',choices=[*profiles,'native','native-wait']);args=p.parse_args()
if args.profile in ('native','native-wait'):
 descriptor=json.loads((r/'firmware/build-descriptor.json').read_text())
 if descriptor['origin_sha256']!=ORIGINAL_SHA256 or int(descriptor['append_start'],0)!=APPEND_BASE or descriptor['stock_sender_unchanged'] is not True: raise ValueError('native descriptor mismatch')
 ihx=r/('firmware/native_wait.ihx' if args.profile=='native-wait' else 'firmware/native.ihx')
 patches=[(int(x['code_address'],0),bytes.fromhex(x['from']),bytes.fromhex(x['to'])) for x in descriptor['patches']]
else: ihx,patches=profiles[args.profile]
data,manifest=build(original.read_bytes(),patches,parse_ihex(ihx.read_text()),args.profile)
if args.profile in ('native','native-wait'):
 source=original.read_bytes(); sender=32+0x5f33-0x4000
 if data[sender:32+0x5fa4-0x4000] != source[sender:32+0x5fa4-0x4000]: raise ValueError('stock C2H sender changed')
out=r/'manifests';out.mkdir(exist_ok=True)
(out/(args.profile+'.bin')).write_bytes(data)
(out/(args.profile+'.json')).write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
print(json.dumps(manifest,indent=2))
