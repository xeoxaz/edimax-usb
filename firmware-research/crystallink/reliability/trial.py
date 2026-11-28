"""One bounded matched Wi-Fi trial. Firmware loading/restoration belongs to caller.

Only the authorized Edimax interface is configured. No firmware/register writes
except the existing stock C2H acknowledgement performed by NativeClient.
"""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'native-extension'))
from native_client import NativeClient
from metrics import ping_metrics,signal_metrics


def run(args,timeout=10):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    return {'command':args,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}


def checked(args):
    r=run(args)
    if r['returncode']:raise RuntimeError(f'Command failed: {args}: {r["stderr"]}')
    return r['stdout']


def routes():return json.loads(checked(['ip','-j','route','show','default']))
def dns():return hashlib.sha256(Path('/etc/resolv.conf').read_bytes()).hexdigest()


def wait_association(wpa,client,log,timeout=40,query=run,clock=time.monotonic,sleep=time.sleep):
    """A live supplicant may not yet have created its control socket."""
    deadline=clock()+timeout
    while clock()<deadline:
        if wpa.poll() is not None:raise RuntimeError(f'Supplicant exited {wpa.returncode}')
        if client.error:raise client.error
        response=query(['wpa_cli','-i','wlu1','status'])
        log.write(json.dumps({'time':time.time(),**response})+'\n');log.flush()
        status=response['stdout']
        if response['returncode']==0 and 'wpa_state=COMPLETED' in status and 'ssid=REDACTED_NETWORK\n' in status:
            return status
        sleep(.25)
    raise TimeoutError('Association timeout; see association-readiness.jsonl')


def terminate(proc):
    if proc is not None and proc.poll() is None:
        os.killpg(proc.pid,signal.SIGTERM)
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('profile',choices=['stock','patched'])
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    out=args.output;out.mkdir(parents=True,exist_ok=False)
    device=Path('/sys/bus/usb/devices/1-1')
    if not (device / 'idVendor').read_text().strip() == '7392':
        raise AssertionError()
    if not (device / 'idProduct').read_text().strip() == '7811':
        raise AssertionError()
    if not (device / 'bcdDevice').read_text().strip() == '0200':
        raise AssertionError()
    if not Path('/sys/class/net/wlu1/device').resolve() == (device / '1-1:1.0').resolve():
        raise AssertionError()
    if not not Path('/sys/module/rtl8192cu/parameters/edimax_report_once').exists():
        raise AssertionError('Production CU required')
    credential=Path('/root/edimax-native-private/REDACTED_NETWORK.conf')
    if not (credential.is_file() and credential.stat().st_mode & 63 == 0):
        raise AssertionError('Root-only credential required')
    initial=json.loads(checked(['ip','-j','-4','addr','show','dev','wlu1']))
    if not not any((x['addr_info'] for x in initial)):
        raise AssertionError('Refusing existing IPv4 configuration')
    before_routes=routes();before_dns=dns()
    ra=Path('/proc/sys/net/ipv6/conf/wlu1/accept_ra');ra_before=ra.read_text() if ra.exists() else None
    (out/'preconditions.json').write_text(json.dumps({'default_routes':before_routes,'dns_sha256':before_dns,'ipv6_accept_ra':ra_before,'initial_addresses':initial},indent=2)+'\n')
    condition={'count':600,'interval_seconds':0.2,'telemetry_seconds':2,'settle_seconds':5,
               'collector':'original NativeClient','custom_commands':False,'gateway':'192.0.2.2'}
    result={'profile':args.profile,'condition':condition,'started_epoch':time.time(),'association':False}
    client=wpa=dhcp=ping=None;handles=[];error=None;cleanup_errors=[];rows=[]
    started=time.monotonic();cpu=time.process_time()
    try:
        client=NativeClient(out/'protocol')
        if ra_before is not None:ra.write_text('0\n')
        f=(out/'supplicant-console.txt').open('x');handles.append(f)
        wpa=subprocess.Popen(['wpa_supplicant','-D','nl80211','-i','wlu1','-c',str(credential),'-f',str(out/'supplicant.log')],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        with (out/'association-readiness.jsonl').open('x') as readiness:
            status=wait_association(wpa,client,readiness)
        result['association']=True;result['association_seconds']=time.monotonic()-started
        (out/'association-status.txt').write_text(status)
        f=(out/'dhcp.log').open('x');handles.append(f)
        dhcp=subprocess.Popen(['dhcpcd','-B','-4','-G','-C','resolv.conf','-C','hostname','-C','timesyncd.conf','-C','ntp.conf','-C','wpa_supplicant','-O','static_routes','-O','classless_static_routes','-t','25','wlu1'],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        deadline=time.monotonic()+30
        with (out/'dhcp-readiness.jsonl').open('x') as readiness:
            while time.monotonic()<deadline:
                if dhcp.poll() is not None:raise RuntimeError(f'DHCP exited {dhcp.returncode}')
                if client.error:raise client.error
                entries=json.loads(checked(['ip','-j','-4','addr','show','dev','wlu1']))
                addresses=[a['local'] for e in entries for a in e['addr_info'] if a.get('scope')=='global']
                lease_query=run(['dhcpcd','-4','-U','wlu1'])
                route_query=run(['ip','-j','route','get',condition['gateway'],'oif','wlu1'])
                readiness.write(json.dumps({'time':time.time(),'addresses':addresses,'lease':lease_query,'route':route_query})+'\n');readiness.flush()
                lease=lease_query['stdout'];router=[]
                for line in lease.splitlines():
                    if line.startswith('routers='):router=shlex.split(line.split('=',1)[1])[0].split()
                route=json.loads(route_query['stdout']) if route_query['returncode']==0 else []
                if ('192.0.2.3' in addresses and lease_query['returncode']==0 and router and
                    str(ipaddress.IPv4Address(router[0]))==condition['gateway'] and route and
                    route[0].get('dev')=='wlu1' and route[0].get('prefsrc')=='192.0.2.3'):
                    break
                time.sleep(.25)
            else:raise TimeoutError('Expected IPv4 lease and route not ready; see dhcp-readiness.jsonl')
        (out/'dhcp-lease.txt').write_text(lease)
        if not (routes() == before_routes and dns() == before_dns):
            raise AssertionError('Default network changed')
        result['address']='192.0.2.3';result['ipv4_ready_seconds']=time.monotonic()-started
        time.sleep(condition['settle_seconds'])
        pingfile=(out/'ping.txt').open('x');handles.append(pingfile)
        command=['ping','-n','-D','-I','wlu1','-c','600','-i','0.2','-W','2',condition['gateway']]
        result['ping_command']=command;result['measurement_started_epoch']=time.time()
        ping=subprocess.Popen(command,stdout=pingfile,stderr=subprocess.STDOUT,start_new_session=True)
        deadline=time.monotonic()+145;next_sample=time.monotonic()
        with (out/'telemetry.jsonl').open('x') as log:
            while ping.poll() is None:
                if time.monotonic()>deadline:raise TimeoutError('Ping workload exceeded bound')
                if client.error:raise client.error
                if time.monotonic()>=next_sample:
                    row={'time':time.time(),'monotonic_ns':time.monotonic_ns(),
                         'station':run(['iw','dev','wlu1','station','dump']),
                         'link':run(['iw','dev','wlu1','link']),
                         'status':run(['wpa_cli','-i','wlu1','status']),
                         'interface':run(['ip','-s','-j','link','show','dev','wlu1']),
                         'native_events':client.native_count,'custom_events':client.custom_count}
                    rows.append(row);log.write(json.dumps(row)+'\n');log.flush()
                    next_sample+=condition['telemetry_seconds']
                time.sleep(.05)
        pingfile.flush()
        result['measurement_finished_epoch']=time.time();result['ping_exit_code']=ping.returncode
        result['ping']=ping_metrics((out/'ping.txt').read_text())
        if not result['ping']['transmitted'] == 600:
            raise AssertionError('Incomplete ping run')
        result['signal']=signal_metrics(rows)
        result['native_events']=client.native_count;result['custom_events']=client.custom_count
        result['sequence_gaps']=client.sequence_gaps
        final=checked(['wpa_cli','-i','wlu1','status']);(out/'final-status.txt').write_text(final)
        result['connected_after_measurement']='wpa_state=COMPLETED' in final
        result['elapsed_seconds']=time.monotonic()-started;result['client_cpu_seconds']=time.process_time()-cpu
        # Loss or disconnection is a measured outcome, not grounds to discard a trial.
    except Exception as exc:
        error=exc;result['error']={'type':type(exc).__name__,'message':str(exc)}
    finally:
        for proc in (ping,dhcp,wpa):
            try:terminate(proc)
            except Exception as exc:cleanup_errors.append(str(exc))
        for f in handles:f.close()
        r=run(['ip','-4','addr','flush','dev','wlu1'])
        if r['returncode']:cleanup_errors.append('IPv4 cleanup failed: '+r['stderr'])
        if ra_before is not None:
            try:ra.write_text(ra_before)
            except Exception as exc:cleanup_errors.append(str(exc))
        if client:
            try:client.close()
            except Exception as exc:cleanup_errors.append(str(exc))
        try:
            result['cleanup']={'default_route_unchanged':routes()==before_routes,'dns_unchanged':dns()==before_dns,
                               'remaining_ipv4':json.loads(checked(['ip','-j','-4','addr','show','dev','wlu1'])),
                               'interface':json.loads(checked(['ip','-j','link','show','dev','wlu1']))}
            if not (result['cleanup']['default_route_unchanged'] and result['cleanup']['dns_unchanged']):
                raise AssertionError()
            if not not any((x['addr_info'] for x in result['cleanup']['remaining_ipv4'])):
                raise AssertionError()
            if not (len(result['cleanup']['interface']) == 1 and result['cleanup']['interface'][0]['ifname'] == 'wlu1'):
                raise AssertionError()
        except Exception as exc:cleanup_errors.append(str(exc))
        result.setdefault('cleanup',{}).update({'passed':not cleanup_errors,'errors':cleanup_errors})
        result['completed']=error is None and not cleanup_errors
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result),flush=True)
    return 0 if result['completed'] else 2


if __name__=='__main__':raise SystemExit(main())
