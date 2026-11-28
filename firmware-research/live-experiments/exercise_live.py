"""Fail-fast hardware protocol tests. Called only by the recovery harness."""
import fcntl
import json
from pathlib import Path
import statistics
import sys
import time
from edimaxctl import Client, USB

out = Path(sys.argv[1])
version = int(sys.argv[2]) if len(sys.argv)>2 else 1
with open('/run/lock/edimax-experiment.lock','w') as lock, (out/'transactions.jsonl').open('x') as log:
    fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
    usb = USB()
    records = []
    try:
        client = Client(usb,log)
        def command(op,data=b'',**kw):
            time.sleep(.003)  # Allow USBmon readers to drain between transactions.
            r = client.exchange(op,data,**kw)
            records.append(r)
            return bytes.fromhex(r['data'])
        if not command(2) == bytes([version, 4, 88, 2]):
            raise AssertionError()
        command(5)
        if not command(4) == b'\x00' * 4:
            raise AssertionError()
        for i in range(100):
            pattern = bytes(((i*29+j*73+17)&255) for j in range(4))
            command(3,pattern)
            if not command(4, b'\xff' * 4, length=0) == pattern:
                raise AssertionError()
            if not command(1) == pattern:
                raise AssertionError()
        retained = bytes.fromhex('3c96a55a')
        command(3,retained)
        before_idle = time.time()
        time.sleep(20)
        after_idle = time.time()
        if not command(4) == retained:
            raise AssertionError()
        command(3,b'\xff'*4,corrupt=True,expect_status=1)
        if not command(4) == retained:
            raise AssertionError()
        command(3,b'\xff'*4,length=3,expect_status=1)
        if not command(4) == retained:
            raise AssertionError()
        command(0x77,expect_status=2)
        if not command(4) == retained:
            raise AssertionError()
        for _ in range(200):
            if not command(1) == retained:
                raise AssertionError()
        program_results = []
        if version == 2:
            for left,right,padding in [(2,3,0),(250,12,0),(255,255,0),(127,128,0),(29,73,255)]:
                program = bytes([1,left,right,padding])
                command(3,program)
                if not command(4) == program:
                    raise AssertionError()
                result = command(6)
                if not result == bytes([left + right & 255, 0, 0, 0]):
                    raise AssertionError()
                if not command(4) == program:
                    raise AssertionError()
                program_results.append({'program':program.hex(),'result':result.hex()})
            command(3,bytes([0x77,1,2,3]))
            command(6,expect_status=2)
            command(6,length=1,expect_status=1)
        command(5)
        if not command(4) == b'\x00' * 4:
            raise AssertionError()
        result = {'transactions':len(records),'malformed_or_mismatched_responses':0,
                  'timeouts':0,'verified_mailbox_storage_bytes':4,'verified_general_sram_bytes':0,
                  'idle_seconds':after_idle-before_idle,'median_ms':statistics.median(r['duration_ms'] for r in records),
                  'max_ms':max(r['duration_ms'] for r in records),'sequence_wraps':sum(records[i]['sequence']<records[i-1]['sequence'] for i in range(1,len(records))),
                  'expected_rejections':sum(r['status']!=0 for r in records),'dynamic_program_execution':version==2,
                  'execution_kind':'one ADD8 bytecode instruction; no native runtime code upload' if version==2 else None,
                  'program_results':program_results}
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result),flush=True)
    finally:
        usb.close()
