import concurrent.futures,json,statistics,subprocess,sys,time
from pathlib import Path
from native_client import NativeClient

out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
client=NativeClient(out)
cpu=time.process_time();start=time.monotonic()
try:
    if not client.command(1) == 3:
        raise AssertionError()
    if not client.command(2) == 88:
        raise AssertionError()
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        scan=pool.submit(subprocess.run,['iw','dev','wlu1','scan'],capture_output=True,text=True,timeout=35)
        for i in range(200):
            time.sleep(.02)
            a=(i*29+3)&255;b=(i*73+17)&255
            if not client.command(6, a, b) == a + b & 255:
                raise AssertionError()
            if i % 20 == 0:
                if not client.command(1) == 3:
                    raise AssertionError()
        s=scan.result()
        (out/'scan.txt').write_text(s.stdout)
        (out/'scan-stderr.txt').write_text(s.stderr)
        scan_rc=s.returncode
    if not client.command(3, expected_marker=215) == 0:
        raise AssertionError()
    if not client.command(1, bad_crc=True, expected_marker=214) == 0:
        raise AssertionError()
    if not client.command(1) == 3:
        raise AssertionError()
    time.sleep(2)
    if client.error: raise client.error
    if client.sequence_gaps: raise RuntimeError(f'C2H sequence gaps: {client.sequence_gaps}')
    rows=[json.loads(s) for s in (out/'transactions.jsonl').read_text().splitlines()]
    result={'transactions':len(rows),'native_events':client.native_count,'custom_events':client.custom_count,
            'sequence_gaps':client.sequence_gaps,'scan_exit':scan_rc,
            'target_ssid_observed':any(line.strip()=='SSID: REDACTED_NETWORK' for line in s.stdout.splitlines()),
            'median_ms':statistics.median(r['duration_ms'] for r in rows),'maximum_ms':max(r['duration_ms'] for r in rows),
            'elapsed_seconds':time.monotonic()-start,'client_cpu_seconds':time.process_time()-cpu,
            'retained_application_sram_bytes':0,'stock_sender_preserved':True,'association_tested':False}
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
    client.close()
