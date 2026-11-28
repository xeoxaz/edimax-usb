"""Independent descriptor comparison and USB trace correlation; offline only."""
import json
from pathlib import Path

r=Path(__file__).resolve().parent/'hardware'
files = sorted(r.glob('0[1-5]-*.json'))
if not len(files) == 5:
    raise AssertionError()
captures=[json.loads(p.read_text()) for p in files]
names=['device','configuration','languages','string_1','string_2','string_3','device_qualifier']
reference={x['name']:x['hex'] for x in captures[0]['requests']}
for d in captures:
    by_name={x['name']:x for x in d['requests']}
    if not d['usb_out_requests'] == 0:
        raise AssertionError()
    for name in names:
        if not (by_name[name]['result'] > 0 and by_name[name]['hex'] == reference[name]):
            raise AssertionError()
    if not d['interfaces'] == [{'number': 0, 'alternate': 0, 'class': 255, 'subclass': 255, 'protocol': 255}]:
        raise AssertionError()
    if not [x['address'] for x in d['endpoints']] == [129, 2, 3, 132]:
        raise AssertionError()
    if not [x['attributes'] for x in d['endpoints']] == [2, 2, 2, 3]:
        raise AssertionError()
pending={};transfers=[]
for line in (r/'descriptors-usbmon.txt').read_text().splitlines():
    fields=line.split()
    if len(fields)<6:continue
    if fields[2]=='S' and fields[3]=='Ci:1:002:0' and fields[4]=='s':
        pending[fields[0]]=tuple(int(x,16) for x in fields[5:10])
    elif fields[2]=='C' and fields[0] in pending:
        setup=pending.pop(fields[0]);status=int(fields[4]);length=int(fields[5])
        data=bytes.fromhex(''.join(fields[7:])) if len(fields)>6 and fields[6]=='=' else b''
        transfers.append({'setup':setup,'status':status,'length':length,'prefix':data.hex()})
# usbmon text truncates data at 32 bytes; never claim a full 46-byte wire copy.
for name in names:
    request=next(x for x in captures[0]['requests'] if x['name']==name)
    setup=tuple(request[x] for x in ('bmRequestType','bRequest','wValue','wIndex','wLength'))
    matching=[x for x in transfers if x['setup']==setup and x['status']==0 and x['length']==request['result'] and request['hex'].startswith(x['prefix']) and len(x['prefix'])>=min(32,request['result'])*2]
    if not len(matching) >= 5:
        raise AssertionError((name, len(matching)))
unbound={x['name']:x for x in captures[1]['requests']}
for name in ('hid_descriptor_interface0','hid_report_interface0'):
    request = unbound[name]
    if not request['result'] == -9:
        raise AssertionError()
    setup=tuple(request[x] for x in ('bmRequestType','bRequest','wValue','wIndex','wLength'))
    if not any((x['setup'] == setup and x['status'] == -32 for x in transfers)):
        raise AssertionError()
statuses=[]
for file,d in zip(files,captures):
    fields={x['name']:x for x in d['requests']}
    statuses.append({'capture':file.name,'status':fields['firmware_status']['hex'],'heartbeat':fields['firmware_heartbeat']['hex']})
result={'passed':True,'states_compared':5,'unchanged_descriptor_names':names,
        'interfaces':captures[0]['interfaces'],'endpoints':captures[0]['endpoints'],
        'states':statuses,'unbound_hid_queries_stalled_on_wire':True,
        'bound_hid_queries':'libusb returned IO error; no matching submission identified in an incomplete trace. Cause unverified; not evidence of device STALL.',
        'trace_limit':'Full descriptor bytes are libusb results; USBmon independently corroborates completion length and first 32 bytes.',
        'cold_boot_test':False,'descriptor_mutability_proven':False,'hid_capability_proven':False}
(r/'descriptor-verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
