"""Controlled host-side omission, then real stateless ADD retry on the adapter.

Never alters device registers or the kernel helper. Used only by the hardware
harness, not the CLI. Suppression models the observed void-API no-submission case.
"""
import json,time
import unified_client

def run(client,out):
    original=unified_client.H2C;dropped=[];before=set(client.quarantined)
    class OmittedWrite:
        def __enter__(self):return self
        def __exit__(self,*args):return False
        def write(self,payload):
            if not (len(payload) == 5 and payload[0] == 6 and (payload[2:4] == bytes([9, 7]))):
                raise AssertionError()
            dropped.append(payload.hex());return len(payload)
    class DropOnce:
        def open(self,*args,**kwargs):
            if not dropped:return OmittedWrite()
            return original.open(*args,**kwargs)
    started=time.time();unified_client.H2C=DropOnce()
    try:result=client.command(6,9,7)
    finally:unified_client.H2C=original
    if not (len(dropped) == 1 and result == 16):
        raise AssertionError()
    failed_nonce=bytes.fromhex(dropped[0])[1]
    if not (client.quarantined == before | {failed_nonce} and (not client.failed)):
        raise AssertionError()
    record={'suppression':'one request omitted on host; no device-side fault injected','dropped_request':dropped[0],
            'result':result,'quarantined_nonce':failed_nonce,'started':started,'finished':time.time()}
    (out/'submission-drop-probe.json').write_text(json.dumps(record,indent=2)+'\n')
    return record
