"""Compare preserved receiver and client records; never accesses network or USB."""
import argparse,hashlib,json,re
from pathlib import Path
r=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('server_directory');a=p.parse_args()
run=r/('hardware-'+a.label);server=Path(a.server_directory)
if not server.is_absolute():server=r/server
records=[json.loads(s) for s in (server/'server-transfers.jsonl').read_text().splitlines()]
if not (len(records) == 4 and all(('error' not in x for x in records))):
    raise AssertionError()
if not (server / 'cleanup.txt').exists():
    raise AssertionError()
supervisor_note=None
if (server/'host-error.txt').exists():
    # Windows PowerShell returned a blank process ExitCode for this completed
    # redirected process. Do not label it exit 0: verify all independent outputs.
    if not (server / 'host-error.txt').read_text().strip() == 'Sink exited with':
        raise AssertionError()
    if not not (server / 'stderr.txt').read_text().strip():
        raise AssertionError()
    supervisor_note='Supervisor reported an unavailable/blank ExitCode; four receiver records, payload hashes, empty stderr and endpoint cleanup verified separately'
expected=hashlib.sha256(bytes(range(256))*8192).hexdigest();summary={};index=0
def ping(path):
    text=path.read_text()
    counts=re.search(r'(\d+) packets transmitted, (\d+) received, (.*?)% packet loss',text)
    timing=re.search(r'rtt min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)',text)
    if not counts:
        raise AssertionError()
    return {'sent':int(counts[1]),'received':int(counts[2]),'loss_percent':float(counts[3]),'rtt_mean_ms':float(timing[2]) if timing else None}
def station(path):
    text=path.read_text();d={}
    for name in ('tx packets','rx packets','tx retries','tx failed','rx drop misc','beacon loss'):
        m=re.search(re.escape(name)+r':\s+(\d+)',text)
        if m:d[name]=int(m[1])
    signal=re.search(r'\bsignal:\s+(-?\d+) dBm',text)
    if signal:d['signal_dbm']=int(signal[1])
    return d
for profile,peer_profile in [('stock','stock'),('native','unified')]:
    d=run/f'{profile}-association';res=json.loads((d/'result.json').read_text())
    for key in ('association', 'dhcp', 'connected_after_workload', 'reconnected', 'disconnection_verified', 'default_route_unchanged', 'dns_unchanged'):
        if not res[key]:
            raise AssertionError()
    if not res['mixed_workload_seconds'] >= 119:
        raise AssertionError()
    addresses=json.loads((d/'reconnected-address.json').read_text())
    if not any((x['local'] == '192.0.2.3' for e in addresses for x in e['addr_info'])):
        raise AssertionError()
    entry={'association_seconds':res['association_seconds'],'mixed_seconds':res['mixed_workload_seconds'],
           'mixed_ping':ping(d/'ping.txt'),'reconnect_wpa_seconds':res['reconnect_seconds'],
           'reconnect_ipv4_seconds':res['reconnect_ipv4_seconds'],'reconnected_ping':ping(d/'reconnected-ping.txt'),
           'cpu_seconds':res['client_cpu_seconds'],'elapsed_seconds':res['elapsed_seconds'],'tcp':{}}
    for condition in ('burst','paced'):
        c=d/f'tcp/{peer_profile}/{condition}';t=json.loads((c/'result.json').read_text());s=records[index];index+=1
        if not (all((t[k] == v for k, v in s.items())) and t['bytes'] == 2097152 and (t['sha256'] == expected)):
            raise AssertionError()
        if not (t['interface'] == 'wlu1' and t['source'] == '192.0.2.3' and (t['peer'] == '192.0.2.6')):
            raise AssertionError()
        if not (t['paced'] == (condition == 'paced') and t['bytes'] * 8 / t['seconds'] / 1000000.0 == t['mbps']):
            raise AssertionError()
        before=station(c/'before-station.txt');after=station(c/'after-station.txt')
        delta={k:after[k]-v for k,v in before.items() if k in after and k!='signal_dbm'}
        entry['tcp'][condition]={'receiver_mbps':t['mbps'],'client_elapsed':t['client_elapsed'],'bytes':t['bytes'],
              'sha256':t['sha256'],'program_callbacks':t['callback_count'],'ping':ping(c/'ping.txt'),
              'station_before':before,'station_after':after,'station_delta':delta}
    if profile=='native':
        entry.update({'transactions':res['transactions'],'program_replacements':res['program_replacements'],
          'median_command_ms':res['median_ms'],'maximum_command_ms':res['maximum_ms'],
          'host_retention_idle_seconds':res['host_retention_idle_seconds'],'host_memory_bytes':res['host_memory_bytes'],
          'adapter_sram_bytes':res['adapter_application_sram_bytes']})
    summary[profile]=entry
summary['scope']='One paired two-minute mixed workload, reconnection and four 2MiB uploads; no causal or production-stability claim'
summary['tx_counter_limit']='This rtlwifi USB completion path sets ACK status; zero retries/failures do not prove RF cleanliness'
summary['server_directory']=server.name
summary['supervisor_exit_observation']=supervisor_note
(run/'network-verification.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
