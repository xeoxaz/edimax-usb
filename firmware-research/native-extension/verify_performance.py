"""Check both endpoints of the bounded on-air throughput comparison offline."""
import hashlib,json,re
from pathlib import Path
root=Path(__file__).resolve().parent
folder=root/'hardware-throughput02'
server=[json.loads(s) for s in (root/'throughput-host-03/server-transfers.jsonl').read_text().splitlines()]
if not (len(server) == 2 and (not (root / 'throughput-host-03/host-error.txt').exists())):
    raise AssertionError()
if not (root / 'throughput-host-03/cleanup.txt').exists():
    raise AssertionError()
expected=hashlib.sha256(bytes(range(256))*32768).hexdigest()
result={}
for i,profile in enumerate(('stock','native')):
    d=folder/f'{profile}-association';r=json.loads((d/'result.json').read_text());t=r['tcp_upload']
    for key in ('association', 'dhcp', 'connected_after_workload', 'disconnection_verified', 'default_route_unchanged', 'dns_unchanged'):
        if not r[key]:
            raise AssertionError()
    if not (t['bytes'] == 8388608 and t['sha256'] == expected and (t['bound_interface'] == 'wlu1')):
        raise AssertionError()
    if not all((t[k] == v for k, v in server[i].items())):
        raise AssertionError()
    if not abs(t['mbps'] - t['bytes'] * 8 / t['seconds'] / 1000000.0) < 1e-08:
        raise AssertionError()
    if not (not r['sequence_gaps'] and r['ping_exit'] == 0):
        raise AssertionError()
    ping=(d/'ping.txt').read_text()
    counts=re.search(r'(\d+) packets transmitted, (\d+) received, (.*?)% packet loss',ping)
    timing=re.search(r'rtt min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)',ping)
    if not (counts and timing):
        raise AssertionError()
    result[profile]={'bytes':t['bytes'],'sha256':expected,'server_receive_mbps':t['mbps'],
      'end_to_end_mbps':t['bytes']*8/(t['finish_time']-t['start_time'])/1e6,
      'association_seconds':r['association_seconds'],'ping_sent':int(counts[1]),'ping_received':int(counts[2]),
      'ping_mean_ms':float(timing[2]),'client_cpu_seconds':r['client_cpu_seconds'],'elapsed_seconds':r['elapsed_seconds']}
    if profile=='native':
        rows=[json.loads(s) for s in (d/'protocol/transactions.jsonl').read_text().splitlines()]
        if not len(rows) == r['transactions'] == 201:
            raise AssertionError()
        overlap=sum(t['start_time']<=x['time']<=t['finish_time'] for x in rows)
        if not overlap == r['commands_during_tcp_upload'] == 200:
            raise AssertionError()
        result[profile].update({'commands_during_transfer':overlap,'custom_commands':len(rows),'median_command_ms':r['median_ms'],'maximum_command_ms':r['maximum_ms']})
if not (folder / 'experiment-exit-code.txt').read_text().strip() == '0':
    raise AssertionError()
restored=[json.loads(s) for s in (folder/'restored-status.jsonl').read_text().splitlines()]
if not (restored[0]['checksum_bit'] and restored[0]['init_ready_bit']):
    raise AssertionError()
c = restored[-1]['counts']
if not (c.get('c650', 0) > 0 and c.get('c750', 0) > 0 and (not c.get('9650', 0)) and (not c.get('9750', 0))):
    raise AssertionError()
result['scope']='One 8 MiB upload per profile with packet capture and gateway ping; no statistical performance claim'
result['stock_restoration_verified']=True
(root/'performance-verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
