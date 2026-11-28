"""Bounded on-air bytecode workload, using existing native event arbitration."""
import concurrent.futures,json,re,statistics,subprocess,time
from pathlib import Path
from programs import ProgramSession

def exercise(client,profile,out,ccx,gateway,firmware_profile,throughput=False):
    if firmware_profile=='unified-v2':return exercise_v2(client,profile,out,ccx,gateway,throughput)
    requests=[];arm=Path('/sys/module/rtl8192cu/parameters/edimax_report_once')
    programs=[bytes([1,0,0]),bytes([1,255,1]),bytes([1,37,99]),bytes([1,250,12]),bytes([1,128,128])]
    with (out/'programs.jsonl').open('x') as log,concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        vm=ProgramSession(client,log)
        ping=pool.submit(subprocess.run,['ping','-n','-I','wlu1','-c','100','-i','0.1','-W','2',gateway],capture_output=True,text=True,timeout=45)
        for i in range(60):
            time.sleep(.15)
            if ccx and i in (10,30,50):
                if not arm.read_text().strip() == '0':
                    raise AssertionError()
                arm.write_text('1\n')
                requests.append({'iteration':i,'time':time.time(),'events_before':client.native_count})
            if profile=='native':
                program=programs[i%len(programs)];vm.upload(program)
                if not vm.execute() == (program[1] + program[2]) % 256:
                    raise AssertionError()
            if client.error:raise client.error
        p=ping.result()
    (out/'ping.txt').write_text(p.stdout+p.stderr)
    result={'ping_exit':p.returncode,'program_replacements':60 if profile=='native' else 0,
            'native_events':client.native_count,'custom_events':client.custom_count,
            'sequence_gaps':client.sequence_gaps,'ccx_report_requests':requests,
            'adapter_application_sram_bytes':0,'program_storage':'host RAM'}
    if not (p.returncode == 0 and (not client.sequence_gaps)):
        raise AssertionError()
    if ccx:
        if not (arm.read_text().strip() == '0' and client.native_count == 3):
            raise AssertionError()
        result['ccx_arm_consumed']=True
    if profile=='native':
        rows=[json.loads(s) for s in (out/'protocol/transactions.jsonl').read_text().splitlines()]
        result.update({'transactions':len(rows),'median_ms':statistics.median(r['duration_ms'] for r in rows),'maximum_ms':max(r['duration_ms'] for r in rows)})
    return result

def exercise_v2(client,profile,out,ccx,gateway,throughput=False):
    arm=Path('/sys/module/rtl8192cu/parameters/edimax_report_once');reports=[]
    start=time.monotonic();native=profile=='native'
    def arm_report(label):
        if ccx:
            if not arm.read_text().strip() == '0':
                raise AssertionError()
            arm.write_text('1\n')
            reports.append({'label':label,'time':time.time(),'events_before':client.native_count})
    with (out/'programs.jsonl').open('x') as log,concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        vm=ProgramSession(client,log)
        def capture_ping():
            p=subprocess.run(['ping','-n','-I','wlu1','-c','600','-i','0.2','-W','2',gateway],capture_output=True,text=True,timeout=145)
            (out/'ping.txt').write_text(p.stdout+p.stderr)
            return p
        ping=pool.submit(capture_ping)
        pattern=bytes((i*17+3)%256 for i in range(16))
        def execute(code,expected,version=2):
            vm.upload(bytes(code), version)
            if not vm.execute() == expected:
                raise AssertionError()
        if native:
            for group in (range(0,7),range(7,14),range(14,16)):
                code=[]
                for i in group:code.extend([2,pattern[i],0,6,i,0])
                code.extend([8,0,0]);execute(code,pattern[group[-1]])
            if not bytes(vm.memory) == pattern:
                raise AssertionError()
        arm_report('retention-start')
        idle_start=time.monotonic();time.sleep(20)
        if native:
            if not bytes(vm.memory) == pattern:
                raise AssertionError()
            for i,value in enumerate(pattern):execute([7,i,0,8,0,0],value)
            # Host validation rejects these before any USB submission.
            for invalid in (bytes([9,0,0,8,0,0]),bytes([6,16,0,8,0,0]),bytes([8,0,0])*17):
                try:vm.upload(invalid,2)
                except ValueError:log.write(json.dumps({'event':'rejected_upload','program':invalid.hex()})+'\n')
                else:raise AssertionError('Malformed program accepted')
            # Firmware validates the independent envelope/op/index boundary too.
            if not client.command(129, 1, 2, bad_crc=True, expected_marker=214) == 0:
                raise AssertionError()
            for op,a,b in [(0x8f,1,2),(0x86,77,16),(0x82,77,1)]:
                if not client.command(op, a, b, expected_marker=215) == 0:
                    raise AssertionError()
        programs=[([1,255,1],0,1),([2,37,0,3,99,0,6,0,0,8,0,0],136,2),
                  ([7,0,0,4,200,0,6,15,0,8,0,0],192,2),([7,15,0,5,192,0,8,0,0],0,2),
                  ([2,250,0,3,12,0,4,7,0,5,255,0,8,0,0],0,2)]
        for i in range(200):
            time.sleep(.3)
            if i in (10,80,150):arm_report(f'program-{i}')
            if native:
                code,value,version=programs[i%5];execute(code,value,version)
            if client.error:raise client.error
        p=ping.result()
        (out/'ping.txt').write_text(p.stdout+p.stderr)
        if not (p.returncode == 0 and (not client.sequence_gaps)):
            raise AssertionError()
        counts=re.search(r'(\d+) packets transmitted, (\d+) received',p.stdout)
        if not counts:
            raise AssertionError()
        observed={'sent':int(counts[1]),'received':int(counts[2]),'profile':profile}
        (out/'mixed-ping-summary.json').write_text(json.dumps(observed,indent=2)+'\n')
        if not native and observed['received']<.98*observed['sent']:
            raise RuntimeError('Stock baseline below 98% gateway delivery; refusing a firmware comparison')
        result={'ping_exit':p.returncode,'program_replacements':vm.generation if native else 0,
                'native_events':client.native_count,'custom_events':client.custom_count,'sequence_gaps':client.sequence_gaps,
                'ccx_report_requests':reports,'program_storage':'host RAM','adapter_application_sram_bytes':0,
                'host_memory_bytes':16,'host_retention_idle_seconds':20,'host_pattern':pattern.hex(),
                'host_memory_final':vm.memory.hex() if native else None,'mixed_workload_seconds':time.monotonic()-start}
        if ccx:
            if not (arm.read_text().strip() == '0' and client.native_count == 4):
                raise AssertionError()
            result['ccx_arm_consumed']=True
        if native:
            rows=[json.loads(s) for s in (out/'protocol/transactions.jsonl').read_text().splitlines()]
            result.update({'transactions':len(rows),'median_ms':statistics.median(x['duration_ms'] for x in rows),'maximum_ms':max(x['duration_ms'] for x in rows),'invalid_programs_rejected':3,'firmware_invalid_requests_rejected':4})
    def command(args):return subprocess.run(args,capture_output=True,text=True,timeout=10)
    if not command(['wpa_cli', '-i', 'wlu1', 'disconnect']).returncode == 0:
        raise AssertionError()
    time.sleep(.5)
    if not 'Not connected' in command(['iw', 'dev', 'wlu1', 'link']).stdout:
        raise AssertionError()
    reconnect_start=time.monotonic()
    if not command(['wpa_cli', '-i', 'wlu1', 'reconnect']).returncode == 0:
        raise AssertionError()
    while time.monotonic()-reconnect_start<40:
        status=command(['wpa_cli','-i','wlu1','status']).stdout
        if 'wpa_state=COMPLETED' in status and 'ssid=REDACTED_NETWORK\n' in status:break
        time.sleep(.25)
    else:raise TimeoutError('Scoped Wi-Fi reconnection failed')
    result['reconnected']=True;result['reconnect_seconds']=time.monotonic()-reconnect_start
    (out/'reconnected-status.txt').write_text(status)
    # dhcpcd removes the address on carrier loss and probes it again after WPA.
    # A completed association does not establish IPv4 readiness.
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        address=command(['ip','-j','-4','addr','show','dev','wlu1'])
        entries=json.loads(address.stdout)
        local=[a['local'] for e in entries for a in e['addr_info'] if a.get('scope')=='global']
        route=command(['ip','-j','route','get',gateway,'oif','wlu1'])
        routes=json.loads(route.stdout) if route.returncode==0 else []
        if '192.0.2.3' in local and any(x.get('dev')=='wlu1' and x.get('prefsrc')=='192.0.2.3' for x in routes):break
        time.sleep(.25)
    else:raise TimeoutError('DHCP address and scoped route did not return after reassociation')
    (out/'reconnected-address.json').write_text(address.stdout)
    (out/'reconnected-route.json').write_text(route.stdout)
    result['reconnect_ipv4_seconds']=time.monotonic()-reconnect_start
    p=subprocess.run(['ping','-n','-I','wlu1','-c','20','-i','0.2','-W','2',gateway],capture_output=True,text=True,timeout=20)
    (out / 'reconnected-ping.txt').write_text(p.stdout + p.stderr)
    if not p.returncode == 0:
        raise AssertionError()
    result['reconnected_ping_exit']=p.returncode
    if native:
        with (out/'programs-after-reconnect.jsonl').open('x') as f:
            # Existing VM state survives link reconnection on the host.
            prior=vm.memory.hex();vm.log=f;vm.upload(bytes([7,15,0,8,0,0]),2)
            if not (vm.execute() == 192 and vm.memory.hex() == prior):
                raise AssertionError()
        result['program_after_reconnection']=True
    # Preserve the independently useful mixed-workload stage even if an optional
    # later network probe fails. This is a checkpoint, not whole-run success.
    if native:
        result['program_replacements']=vm.generation
        result['custom_events']=client.custom_count
        result['native_events']=client.native_count
        result['transactions']=len((out/'protocol/transactions.jsonl').read_text().splitlines())
    (out/'mixed-result.json').write_text(json.dumps(result,indent=2)+'\n')
    if throughput:
        from throughput_probe import probe
        if native:
            with (out/'programs-tcp.jsonl').open('x') as f:
                vm.log=f
                def callback():
                    a=vm.generation%256;b=37
                    vm.upload(bytes([1, a, b]), 1)
                    if not vm.execute() == (a + b) % 256:
                        raise AssertionError()
                result['tcp']=probe('unified',out/'tcp',callback)
        else:result['tcp']=probe('stock',out/'tcp')
    if native:
        result['program_replacements']=vm.generation
        result['custom_events']=client.custom_count
        result['native_events']=client.native_count
        rows=[json.loads(s) for s in (out/'protocol/transactions.jsonl').read_text().splitlines()]
        result.update({'transactions':len(rows),'median_ms':statistics.median(x['duration_ms'] for x in rows),'maximum_ms':max(x['duration_ms'] for x in rows)})
    return result
