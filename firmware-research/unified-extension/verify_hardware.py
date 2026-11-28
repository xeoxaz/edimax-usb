"""Offline verification of captured CCX/custom traffic; never accesses hardware."""
from collections import Counter
from functools import reduce
from pathlib import Path
import argparse,hashlib,json,struct

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--partial',action='store_true');args=p.parse_args()
folder=root/('hardware-'+args.label)
manifest=json.loads((folder/'loaded-manifest.json').read_text())
version=4 if manifest['profile']=='unified-v1' else 5
def rows(path):return [json.loads(s) for s in path.read_text().splitlines()]
stock=rows(folder/'stock-association/protocol/events.jsonl')
events=rows(folder/'native-association/protocol/events.jsonl')
transactions=rows(folder/'native-association/protocol/transactions.jsonl')
if not (len(events) > 0 and len(transactions) > 0):
    raise AssertionError()
for group in (stock,events):
    for i,e in enumerate(group):
        frame=bytes.fromhex(e['frame'])
        if not (e['second_read'] == e['frame'] and frame[1] == i % 256):
            raise AssertionError()
        if not frame[0] == (79 if e['custom'] else 131):
            raise AssertionError()
        if not len(frame) == (6 if e['custom'] else 10):
            raise AssertionError()
custom=[e for e in events if e['custom']]
if not len(custom) == len(transactions):
    raise AssertionError()
for r,e in zip(transactions,custom):
    req=bytes.fromhex(r['request']);resp=bytes.fromhex(r['response'])
    if not (r['response'] == e['frame'] and req[1] == resp[3]):
        raise AssertionError()
    if not reduce(int.__xor__, resp[2:], 0) == 167:
        raise AssertionError()
    op,a,b=req[0],req[2],req[3];marker=0xd5
    if reduce(int.__xor__,req,0)!=0xa7:marker=0xd6;expected=0
    elif op in (1,2):expected=version if op==1 else 88
    elif op in (6,0x81,0x83):expected=(a+b)%256
    elif op==0x84:expected=(a-b)%256
    elif op==0x85:expected=0 if a==b else (255 if a<b else 1)
    elif op in (0x82,0x88) and b==0:expected=a
    elif op in (0x86,0x87) and b<16:expected=a
    else:marker=0xd7;expected=0
    if not (resp[2] == marker and resp[4] == expected):
        raise AssertionError()

pending={};captured=Counter();boxes=[bytearray(4) for _ in range(4)]
ext=[bytearray(2) for _ in range(4)];requests=[];slots=[];acks=0
unacked=[];payload_writes=[];descriptors=[];read_order=[];acks_completed=0
firmware_window_writes=[];custom_request_positions=[]
for position,line in enumerate((folder/'usbmon.txt').read_text().splitlines()):
    p=line.split()
    if len(p)<7:continue
    if p[2]=='S' and p[3].startswith('Bo:') and p[6]=='=':
        data=bytes.fromhex(''.join(p[7:]))
        if len(data)>=32 and struct.unpack_from('<I',data,8)[0]&(1<<19):
            if not reduce(int.__xor__, struct.unpack('<16H', data[:32]), 0) == 0:
                raise AssertionError()
            descriptors.append(data[:32].hex())
    if p[2]=='S' and p[4]=='s' and len(p)>=11:
        direction,request,address,index,n=(int(x,16) for x in p[5:10])
        if request!=5:continue
        pending[p[0]]=(direction,address,n)
        if direction!=0x40:continue
        if address<0x2000 and address+n>0x1000:firmware_window_writes.append(position)
        data=bytes.fromhex(''.join(p[12:])) if p[11]=='=' else b''
        if address<0x1af and address+n>0x1a0:payload_writes.append(line)
        if address==0x1af:
            if not (n == 1 and data == b'\x00'):
                raise AssertionError()
            if not (len(unacked) == 2 and unacked[0] == unacked[1]):
                raise AssertionError(unacked)
            read_order.append(unacked[0]);unacked.clear();acks+=1
        if n==1 and len(data)==1:
            if 0x88<=address<0x90:ext[(address-0x88)//2][(address-0x88)%2]=data[0]
            if 0x1d0<=address<0x1e0:
                slot=(address-0x1d0)//4;offset=(address-0x1d0)%4
                boxes[slot][offset]=data[0]
                if offset==3 and boxes[slot][0]==0xfe:
                    requests.append((bytes(ext[slot])+bytes(boxes[slot][1:])).hex());slots.append(slot)
                    custom_request_positions.append(position)
    elif p[2]=='C' and p[0] in pending:
        direction,address,n=pending.pop(p[0])
        if direction==0xc0 and address==0x1a0 and n in (6,10):
            if not (p[4] == '0' and int(p[5]) == n and (p[6] == '=')):
                raise AssertionError()
            frame=bytes.fromhex(''.join(p[7:])).hex();captured[frame]+=1;unacked.append(frame)
        if direction==0x40 and address==0x1af:
            if not p[4] == '0':
                raise AssertionError()
            acks_completed += 1
if not requests == [r['request'] for r in transactions]:
    raise AssertionError()
if not not any((custom_request_positions[0] < x < custom_request_positions[-1] for x in firmware_window_writes)):
    raise AssertionError('Firmware download during live program session')
retry_evidence=None
probe_path=folder/'native-association/submission-drop-probe.json'
if probe_path.exists():
    probe=json.loads(probe_path.read_text());attempts=rows(folder/'native-association/protocol/attempts.jsonl')
    submissions=[x for x in attempts if x['event']=='submitted_unknown']
    timeouts=[x for x in attempts if x['event']=='timeout_quarantined']
    if not (len(timeouts) == 1 and timeouts[0]['nonce'] == probe['quarantined_nonce']):
        raise AssertionError()
    if not (probe['result'] == 16 and probe['dropped_request'] not in requests):
        raise AssertionError()
    if not [x['request'] for x in submissions if x['request'] != probe['dropped_request']] == requests:
        raise AssertionError()
    cutoff=next(i for i,x in enumerate(attempts) if x['event']=='timeout_quarantined')
    if not not any((x['event'] == 'submitted_unknown' and x['nonce'] == probe['quarantined_nonce'] for x in attempts[cutoff + 1:])):
        raise AssertionError()
    if not len([x for x in attempts if x['event'] == 'response']) == len(transactions):
        raise AssertionError()
    if not not any((x['event'] == 'quarantined_late' for x in attempts)):
        raise AssertionError()
    retry_evidence={'host_omission_verified_in_usb_trace':True,'omitted_request':probe['dropped_request'],
        'hardware_retry_result':16,'quarantined_nonce_never_reused':True,'intentional_timeouts':1,
        'natural_timeouts_in_this_run':0,'late_response_handling_hardware_tested':False}
if not read_order == [e['frame'] for e in stock + events]:
    raise AssertionError()
if not captured == Counter({k: 2 * v for k, v in Counter(read_order).items()}):
    raise AssertionError()
if not (acks == acks_completed == len(stock) + len(events) and (not payload_writes) and (not unacked)):
    raise AssertionError()
if not len(descriptors) == sum((not e['custom'] for e in stock + events)):
    raise AssertionError()
for profile in ('stock','native'):
    result_path=folder/f'{profile}-association/result.json'
    if not result_path.exists():
        if not args.partial:
            raise AssertionError('Missing whole-run result')
        status=folder/f'{profile}-association/reconnected-status.txt'
        if not status.exists():status=folder/f'{profile}-association/association-status.txt'
        if not 'wpa_state=COMPLETED' in status.read_text():
            raise AssertionError()
        continue
    r=json.loads(result_path.read_text())
    for key in ('association', 'dhcp', 'connected_after_workload', 'disconnection_verified', 'default_route_unchanged', 'dns_unchanged'):
        if not r[key]:
            raise AssertionError()
    if r['ccx_report_requests']:
        if not r['ccx_arm_consumed']:
            raise AssertionError()
    if not (r['native_events'] == len(r['ccx_report_requests']) and (not r['sequence_gaps'])):
        raise AssertionError()
    if not r['ping_exit'] == 0:
        raise AssertionError()
before=(folder/'usbmon-statistics-before.txt').read_text().split()
after=(folder/'usbmon-statistics-after.txt').read_text().split()
if not int(after[after.index('text_lost') + 1]) == int(before[before.index('text_lost') + 1]):
    raise AssertionError()
restored=rows(folder/'restored-status.jsonl');c=restored[-1]['counts']
if not (restored[0]['checksum_bit'] and restored[0]['init_ready_bit']):
    raise AssertionError()
if not (c.get('c650', 0) > 0 and c.get('c750', 0) > 0 and (not c.get('9650', 0)) and (not c.get('9750', 0))):
    raise AssertionError()
exit_code=int((folder/'experiment-exit-code.txt').read_text())
if not (exit_code == 0 or (args.partial and exit_code != 90)):
    raise AssertionError()
manifest=json.loads((folder/'loaded-manifest.json').read_text())
image=(root/('manifests/'+manifest['profile']+'.bin')).read_bytes()
if not hashlib.sha256(image).hexdigest() == manifest['image_sha256']:
    raise AssertionError()
original=(root.parent/'backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin').read_bytes()
offset=lambda a:32+a-0x4000
if not image[offset(24371):offset(24484)] == original[offset(24371):offset(24484)]:
    raise AssertionError()
programs=[]
for path in sorted((folder/'native-association').glob('programs*.jsonl')):programs.extend(rows(path))
if version==5:programs.sort(key=lambda x:x.get('time',0))
uploads=[x for x in programs if x['event']=='upload']
executions=[x for x in programs if x['event']=='execution']
if not (len(uploads) == len(executions) or (args.partial and len(uploads) == len(executions) + 1)):
    raise AssertionError()
if version==4:
    if not (len(uploads) == 60 and len(transactions) == 61):
        raise AssertionError()
    for i,(u,e,t) in enumerate(zip(uploads,executions,transactions[1:]),1):
        code=bytes.fromhex(u['program']);request=bytes.fromhex(t['request']);response=bytes.fromhex(t['response'])
        if not (u['generation'] == e['generation'] == i and e['program'] == u['program'] and (code[0] == 1)):
            raise AssertionError()
        if not (request[0] == 129 and request[2:4] == code[1:]):
            raise AssertionError()
        if not response[4] == e['result'] == sum(code[1:]) % 256:
            raise AssertionError()
else:
    steps=[x for x in programs if x['event']=='step']
    wire_steps=[r for r in transactions if 0x81<=bytes.fromhex(r['request'])[0]<=0x88 and bytes.fromhex(r['response'])[2]==0xd5]
    if not len(steps) == len(wire_steps):
        raise AssertionError()
    for step,t in zip(steps,wire_steps):
        req=bytes.fromhex(t['request']);resp=bytes.fromhex(t['response'])
        if not (req[0], req[2], req[3], resp[4]) == (step['wire_op'], step['a'], step['b'], step['result']):
            raise AssertionError()
    memory=bytearray(16);cursor=0
    for i,(u,e) in enumerate(zip(uploads,executions),1):
        if not (u['generation'] == e['generation'] == i and u['program'] == e['program']):
            raise AssertionError()
        code=bytes.fromhex(u['program']);acc=0
        for pc in range(0,len(code),3):
            op,a,b=code[pc:pc+3]
            if op==1:x,y=a,b;expected=(a+b)%256
            elif op==2:x,y=a,0;expected=a
            elif op==3:x,y=acc,a;expected=(acc+a)%256
            elif op==4:x,y=acc,a;expected=(acc-a)%256
            elif op==5:x,y=acc,a;expected=0 if acc==a else (255 if acc<a else 1)
            elif op==6:x,y=acc,a;expected=acc;memory[a]=acc
            elif op==7:x,y=memory[a],a;expected=memory[a]
            elif op==8:x,y=acc,0;expected=acc
            else:raise AssertionError(op)
            step=steps[cursor];cursor+=1
            if not (step['generation'], step['pc'], step['wire_op'], step['a'], step['b'], step['result']) == (i, pc, 128 | op, x, y, expected):
                raise AssertionError()
            acc=expected
        if not (e['result'] == acc and e['host_memory'] == memory.hex() and (e['instructions'] == len(code) // 3)):
            raise AssertionError()
    if not cursor == len(steps):
        raise AssertionError()
result={'custom_transactions':len(transactions),'native_events_stock':len(stock),'native_events_patched':sum(not e['custom'] for e in events),
 'sequence_gaps':0,'h2c_slots':dict(Counter(slots)),'double_read_frames_matched':len(stock)+len(events),
 'successful_acknowledgments_after_matching_reads':acks,'host_c2h_payload_writes':0,
 'one_shot_tx_report_descriptors':len(descriptors),'tx_descriptor_xor_valid':True,
 'descriptor_bytes':descriptors,'native_frames':[e['frame'] for e in events if not e['custom']],
 'trace_records_lost':0,'stock_sender_unchanged':True,'stock_restoration_verified':True,
 'firmware_sha256':manifest['image_sha256'],'program_executions':len(executions),'distinct_programs':len(set(x['program'] for x in uploads)),
 'program_uploads':len(uploads),'incomplete_generations':[x['generation'] for x in uploads[len(executions):]],
 'adapter_application_sram_bytes':0,'firmware_window_writes_between_custom_commands':0,
 'whole_workload_passed':exit_code==0,'experimental_exit_code':exit_code,
 'retry_evidence':retry_evidence,
 'scope':'Captured paired stock/unified workload; host-backed program storage'}
(folder/'independent-verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
