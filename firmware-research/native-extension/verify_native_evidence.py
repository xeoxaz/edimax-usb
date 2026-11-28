"""Independent USB-trace and arithmetic verification for the native scan run."""
from collections import Counter
from pathlib import Path
import functools,hashlib,json

root=Path(__file__).resolve().parent
folder=root/'hardware-01'
rows=[json.loads(s) for s in (folder/'live/transactions.jsonl').read_text().splitlines()]
events=[json.loads(s) for s in (folder/'live/events.jsonl').read_text().splitlines()]
if not (len(rows) == 215 and len(events) == 215):
    raise AssertionError()
for i,(r,e) in enumerate(zip(rows,events)):
    req=bytes.fromhex(r['request']);resp=bytes.fromhex(r['response'])
    if not (e['frame'] == e['second_read'] == r['response'] and resp[0] == 79):
        raise AssertionError()
    if not (resp[1] == i & 255 and resp[3] == req[1]):
        raise AssertionError()
    if not functools.reduce(int.__xor__, resp[2:], 0) == 167:
        raise AssertionError()
    if functools.reduce(int.__xor__, req, 0) != 167:
        if not resp[2:3] == b'\xd6':
            raise AssertionError()
    elif req[0] not in (1, 2, 6):
        if not resp[2:3] == b'\xd7':
            raise AssertionError()
    else:
        result = {1: 3, 2: 88, 6: req[2] + req[3] & 255}[req[0]]
        if not (resp[2] == 213 and resp[4] == result):
            raise AssertionError()
pending={};captured=Counter();boxes=[bytearray(4) for _ in range(4)];ext=[bytearray(2) for _ in range(4)]
requests=[];slots=[];acks=0;mailbox_payload_writes=[];failed_transfers=[]
for line in (folder/'usbmon.txt').read_text().splitlines():
    p=line.split()
    if len(p)<7:continue
    if p[2]=='S' and p[4]=='s' and len(p)>=11:
        direction,request,address,index,n=(int(x,16) for x in p[5:10])
        if request!=5:continue
        pending[p[0]]=(direction,address,n)
        if direction!=0x40:continue
        data=bytes.fromhex(''.join(p[12:])) if p[11]=='=' else b''
        if address<0x1af and address+n>0x1a0:mailbox_payload_writes.append(line)
        if address == 431:
            if not (n == 1 and data == b'\x00'):
                raise AssertionError()
            acks += 1
        if n==1 and len(data)==1:
            if 0x88<=address<0x90:ext[(address-0x88)//2][(address-0x88)%2]=data[0]
            if 0x1d0<=address<0x1e0:
                slot=(address-0x1d0)//4;offset=(address-0x1d0)%4
                boxes[slot][offset]=data[0]
                if offset==3 and boxes[slot][0]==0xfe:
                    requests.append((bytes(ext[slot])+bytes(boxes[slot][1:])).hex());slots.append(slot)
    elif p[2]=='C' and p[0] in pending:
        direction,address,n=pending.pop(p[0])
        if direction==0xc0 and address==0x1a0 and n==6:
            if not (p[4] == '0' and p[5] == '6' and (p[6] == '=')):
                raise AssertionError()
            captured[bytes.fromhex(''.join(p[7:])).hex()]+=1
if not requests == [r['request'] for r in rows]:
    raise AssertionError()
for frame, n in Counter((r['response'] for r in rows)).items():
    if not captured[frame] == 2 * n:
        raise AssertionError()
if not (acks == len(events) and (not mailbox_payload_writes)):
    raise AssertionError()
before=(folder/'usbmon-statistics-before.txt').read_text().split()
after=(folder/'usbmon-statistics-after.txt').read_text().split()
if not int(after[after.index('text_lost') + 1]) == int(before[before.index('text_lost') + 1]):
    raise AssertionError()
restored=[json.loads(s) for s in (folder/'restored-status.jsonl').read_text().splitlines()]
if not (restored[0]['checksum_bit'] and restored[0]['init_ready_bit']):
    raise AssertionError()
c = restored[-1]['counts']
if not (c.get('c650', 0) > 0 and c.get('c750', 0) > 0 and (not c.get('9650', 0)) and (not c.get('9750', 0))):
    raise AssertionError()
if not (folder / 'experiment-exit-code.txt').read_text().strip() == '0':
    raise AssertionError()
manifest=json.loads((folder/'loaded-manifest.json').read_text())
image=(root/'manifests/native.bin').read_bytes()
if not hashlib.sha256(image).hexdigest() == manifest['image_sha256']:
    raise AssertionError()
original=(root.parent/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin').read_bytes()
offset=lambda a:32+a-0x4000
if not image[offset(24371):offset(24484)] == original[offset(24371):offset(24484)]:
    raise AssertionError()
result={'transactions':len(rows),'h2c_requests_matched':len(requests),'h2c_slots':dict(Counter(slots)),
        'c2h_response_reads_matched':sum(captured.values()),'c2h_acks':acks,'host_c2h_payload_writes':len(mailbox_payload_writes),
        'native_events_observed':sum(not e['custom'] for e in events),'mixed_native_custom_hardware_coexistence_verified':False,
        'stock_sender_bytes_unchanged':True,'stock_restoration_verified':True,'trace_records_lost':0}
(root/'native-verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
