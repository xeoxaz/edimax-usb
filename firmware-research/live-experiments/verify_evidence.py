"""Recheck saved transactions against USBmon bus captures and restoration."""
from pathlib import Path
from collections import Counter
import functools
import hashlib
import json
import re

root=Path(__file__).resolve().parent
summaries=[]
for folder in sorted(root.glob('hardware-*')):
    if not (folder/'result.json').exists():
        raise RuntimeError(f'Incomplete experiment: {folder}')
    records=[json.loads(s) for s in (folder/'transactions.jsonl').read_text().splitlines()]
    result=json.loads((folder/'result.json').read_text())
    if not len(records) == result['transactions']:
        raise AssertionError()
    storage=None
    for i,r in enumerate(records):
        req,resp=bytes.fromhex(r['request']),bytes.fromhex(r['response'])
        if not (r['valid'] and r['response'] == r['second_read'] and (r['flag_after'] == 255)):
            raise AssertionError()
        if not (resp[0] == 213 and resp[1] == req[1] and (resp[6] == req[6]) and (resp[7] == 4)):
            raise AssertionError()
        if not functools.reduce(int.__xor__, resp, 0) == 167:
            raise AssertionError()
        if i:
            if not resp[1] == records[i - 1]['sequence'] + 1 & 255:
                raise AssertionError()
        valid_request=req[0]==213 and functools.reduce(int.__xor__,req,0)==167
        valid_request=valid_request and req[7]==(4 if req[6]==3 else 0)
        if not valid_request:
            if not resp[8] == 1:
                raise AssertionError()
            continue
        if req[6] == 3:
            if not resp[8] == 0:
                raise AssertionError()
            storage = req[2:6]
        elif req[6] == 5:
            if not resp[8] == 0:
                raise AssertionError()
            storage = b'\x00' * 4
        elif req[6] in (1, 4):
            if not (storage is not None and resp[2:6] == storage and (resp[8] == 0)):
                raise AssertionError()
        elif req[6] == 2:
            if not resp[2:6] == bytes([2 if result['dynamic_program_execution'] else 1, 4, 88, 2]):
                raise AssertionError()
        elif req[6] == 6:
            if not storage is not None:
                raise AssertionError()
            if storage[0] == 1:
                if not (resp[8] == 0 and resp[2] == storage[1] + storage[2] & 255):
                    raise AssertionError()
            elif not resp[8] == 2:
                raise AssertionError()
        elif not resp[8] == 2:
            raise AssertionError()
    pending={}; outs=[]; ins=[]; unexpected=[]; store_writes=[]; broken_pairs=0; writes=[]; frame_times=[]
    for line in (folder/'usbmon.txt').read_text().splitlines():
        parts=line.split()
        if len(parts)<7: continue
        if parts[2]=='S' and parts[4]=='s' and len(parts)>=11:
            direction,request,address,index,length=(int(x,16) for x in parts[5:10])
            if request!=5: continue
            pending[parts[0]]=(direction,address,length)
            if direction==0x40: writes.append((int(parts[1]),address,length))
            if direction==0x40 and address<0x1b0 and address+length>0x1a0:
                data=bytes.fromhex(''.join(parts[12:])) if parts[11]=='=' else b''
                if address<0x1ae and address+length>0x1aa: store_writes.append(line)
                if (address,length)==(0x1a0,10): outs.append(data.hex());frame_times.append(int(parts[1]))
                elif (address,length,data)!=(0x1af,1,b'\xfe'): unexpected.append(line)
        elif parts[2]=='C' and parts[0] in pending:
            direction,address,length=pending.pop(parts[0])
            if direction==0xc0 and address==0x1a0 and length==10:
                if parts[4]=='0' and parts[5]=='10' and parts[6]=='=':
                    ins.append(bytes.fromhex(''.join(parts[7:])).hex())
                else: broken_pairs+=1  # Text USBmon can drop individual records.
    if not not store_writes:
        raise AssertionError(store_writes[:3])
    if not not unexpected:
        raise AssertionError(unexpected[:3])
    expected_out=[r['request'] for r in records]
    cursor=0
    for frame in outs:
        cursor=expected_out.index(frame,cursor)+1
    captured=Counter(ins)
    missing_reads=sum(max(0,2*n-captured[frame]) for frame,n in Counter(r['response'] for r in records).items())
    complete=outs==expected_out and missing_reads==0 and broken_pairs==0
    if folder.name != 'hardware-01':
        if not complete:
            raise AssertionError('Native-filesystem USB capture incomplete')
    loader_writes=[(t,a,n) for t,a,n in writes if frame_times[0]<=t<=frame_times[-1] and
                   ((a<0x2000 and a+n>0x1000) or (a<0x84 and a+n>0x80))]
    if not not loader_writes:
        raise AssertionError('Firmware loader used during request/response session')
    restored=[json.loads(s) for s in (folder/'restored-status.jsonl').read_text().splitlines()]
    if not (restored[0]['checksum_bit'] and restored[0]['init_ready_bit']):
        raise AssertionError()
    counts=restored[-1]['counts']
    if not (counts.get('c650', 0) > 0 and counts.get('c750', 0) > 0):
        raise AssertionError()
    if not (not counts.get('9650', 0) and (not counts.get('9750', 0))):
        raise AssertionError()
    if not (folder / 'experiment-exit-code.txt').read_text().strip() == '0':
        raise AssertionError()
    manifest=json.loads((folder/'loaded-manifest.json').read_text())
    name='OFFLINE_ONLY_mailbox_vm.bin' if result['dynamic_program_execution'] else 'OFFLINE_ONLY_mailbox.bin'
    if not hashlib.sha256((root / name).read_bytes()).hexdigest() == manifest['experimental_sha256']:
        raise AssertionError()
    summary={'experiment':folder.name,**result,'usb_out_frames_matched':len(outs),
             'usb_in_frames_captured':len(ins),'host_writes_to_storage':len(store_writes),
             'unexpected_mailbox_writes':len(unexpected),'stock_restoration_verified':True,
             'usb_capture_complete':complete,'missing_request_records':len(records)-len(outs),
             'missing_response_records':missing_reads,'broken_urb_pairs':broken_pairs,
             'firmware_download_writes_during_session':len(loader_writes)}
    summaries.append(summary)
if not summaries:
    raise AssertionError('No complete hardware evidence found')
(root/'verified-evidence.json').write_text(json.dumps(summaries,indent=2)+'\n')
print(json.dumps(summaries,indent=2))
