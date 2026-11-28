"""Authorized REDACTED_NETWORK association; DHCP without replacing the WSL default route.

Credential stays in /root/edimax-native-private, never in the evidence archive.
"""
import concurrent.futures,hashlib,ipaddress,json,os,shlex,signal,statistics,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'native-extension'))
from unified_client import UnifiedClient as NativeClient
from workload import exercise

profile=sys.argv[1];out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
ccx=len(sys.argv)>3 and sys.argv[3]=='ccx'
throughput=len(sys.argv)>4 and sys.argv[4]=='throughput'
arm=Path('/sys/module/rtl8192cu/parameters/edimax_report_once')
if ccx:
    if not (arm.is_file() and arm.read_text().strip() == '0'):
        raise AssertionError()
if not profile in ('stock', 'native'):
    raise AssertionError()
credential=Path('/root/edimax-native-private/REDACTED_NETWORK.conf')
if not (credential.is_file() and credential.stat().st_mode & 63 == 0):
    raise AssertionError('Missing root-only network credential')
def run(args,**kwargs): return subprocess.run(args,capture_output=True,text=True,timeout=kwargs.pop('timeout',10),**kwargs)
def default_routes(): return json.loads(run(['ip','-j','route','show','default']).stdout)
before_routes=default_routes();before_dns=hashlib.sha256(Path('/etc/resolv.conf').read_bytes()).hexdigest()
ra_path=Path('/proc/sys/net/ipv6/conf/wlu1/accept_ra')
ra_before=ra_path.read_text() if ra_path.exists() else None
initial_addresses=json.loads(run(['ip','-j','-4','addr','show','dev','wlu1']).stdout)
if not not any((e['addr_info'] for e in initial_addresses)):
    raise AssertionError('Adapter already has IPv4 configuration; refusing to replace it')
client=NativeClient(out/'protocol')
wpa=dhcp=None;handles=[];result={'profile':profile,'ssid':'REDACTED_NETWORK','association':False,'dhcp':False}
started=time.monotonic();cpu=time.process_time()
try:
    if ra_before is not None:ra_path.write_text('0\n')
    if profile == 'native':
        if not client.command(1) == (4 if sys.argv[5] == 'unified-v1' else 5):
            raise AssertionError()
    if profile=='native' and sys.argv[5]=='unified-v2':
        from submission_probe import run as submission_probe
        result['submission_retry_probe']=submission_probe(client,out)
    f=(out/'supplicant-console.txt').open('w');handles.append(f)
    wpa=subprocess.Popen(['wpa_supplicant','-D','nl80211','-i','wlu1','-c',str(credential),'-f',str(out/'supplicant.log')],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
    deadline=time.monotonic()+40
    while time.monotonic()<deadline:
        if wpa.poll() is not None: raise RuntimeError(f'Supplicant exited: {wpa.returncode}')
        status=run(['wpa_cli','-i','wlu1','status']).stdout
        if 'wpa_state=COMPLETED' in status and 'ssid=REDACTED_NETWORK\n' in status: break
        if client.error: raise client.error
        time.sleep(.25)
    else: raise TimeoutError('Association did not complete in 40 seconds')
    result['association']=True;result['association_seconds']=time.monotonic()-started
    (out/'association-status.txt').write_text(status)
    (out/'associated-link.txt').write_text(run(['iw','dev','wlu1','link']).stdout)
    f=(out/'dhcp.log').open('w');handles.append(f)
    dhcp=subprocess.Popen(['dhcpcd','-B','-4','-G','-C','resolv.conf','-C','hostname','-C','timesyncd.conf','-C','ntp.conf','-C','wpa_supplicant','-O','static_routes','-O','classless_static_routes','-t','25','wlu1'],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
    deadline=time.monotonic()+30;address=None
    while time.monotonic()<deadline:
        entries=json.loads(run(['ip','-j','-4','addr','show','dev','wlu1']).stdout)
        addresses=[a['local'] for e in entries for a in e['addr_info'] if a.get('scope')=='global' and not a['local'].startswith('169.254.')]
        if addresses: address=addresses[0];break
        if dhcp.poll() is not None: raise RuntimeError(f'DHCP client exited: {dhcp.returncode}')
        time.sleep(.25)
    if address is None: raise TimeoutError('No DHCP address acquired')
    result['dhcp']=True;result['address']=address
    if not default_routes() == before_routes:
        raise AssertionError('WSL default route changed')
    if not hashlib.sha256(Path('/etc/resolv.conf').read_bytes()).hexdigest() == before_dns:
        raise AssertionError('WSL DNS changed')
    lease_result=run(['dhcpcd','-4','-U','wlu1'])
    if lease_result.returncode:
        raise RuntimeError(f'IPv4 lease query failed: {lease_result.stderr.strip()}')
    lease=lease_result.stdout
    (out/'dhcp-lease.txt').write_text(lease)
    routers=[]
    for line in lease.splitlines():
        if line.startswith('routers='): routers=shlex.split(line.split('=',1)[1])[0].split()
    if not routers: raise RuntimeError('DHCP supplied no router for scoped packet test')
    gateway=str(ipaddress.IPv4Address(routers[0]));result['gateway']=gateway
    result.update(exercise(client,profile,out,ccx,gateway,sys.argv[5],throughput=throughput))
    status=run(['wpa_cli','-i','wlu1','status']).stdout
    (out/'final-status.txt').write_text(status)
    result['connected_after_workload']='wpa_state=COMPLETED' in status
    if not result['connected_after_workload']:
        raise AssertionError('Connection lost during bytecode workload')
    disconnected=run(['wpa_cli','-i','wlu1','disconnect'])
    time.sleep(.5)
    link=run(['iw','dev','wlu1','link']).stdout
    (out/'disconnected-link.txt').write_text(link)
    result['disconnection_verified']=disconnected.returncode==0 and 'Not connected' in link
    result['elapsed_seconds']=time.monotonic()-started;result['client_cpu_seconds']=time.process_time()-cpu
    result['default_route_unchanged']=default_routes()==before_routes
    result['dns_unchanged']=hashlib.sha256(Path('/etc/resolv.conf').read_bytes()).hexdigest()==before_dns
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
except Exception as failure:
    (out/'failure.json').write_text(json.dumps({'error':str(failure),'type':type(failure).__name__},indent=2)+'\n')
    with (out/'failure-status.jsonl').open('w') as diagnostics:
        subprocess.run([sys.executable,str(Path(__file__).resolve().parent.parent/'read_status.py')],stdout=diagnostics,stderr=subprocess.STDOUT,timeout=10)
    raise
finally:
    if ccx and arm.exists():arm.write_text('0\n')
    for proc in (dhcp,wpa):
        if proc is not None and proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired: os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)
    for f in handles:f.close()
    run(['ip','-4','addr','flush','dev','wlu1'])
    if ra_before is not None:ra_path.write_text(ra_before)
    client.close()
    if not default_routes() == before_routes:
        raise AssertionError('Default route differs after association cleanup')
    if not hashlib.sha256(Path('/etc/resolv.conf').read_bytes()).hexdigest() == before_dns:
        raise AssertionError('DNS differs after association cleanup')
