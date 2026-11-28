"""Single-flight, bounded retry client for stateless unified firmware commands.

No exactly-once guarantee: only documented idempotent operations are retried.
All firmware events still pass through the base collector and are ACKed there.
"""
import json
from pathlib import Path
import queue
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'native-extension'))
from native_client import NativeClient, H2C, xor

RETRYABLE=frozenset((1,2,6,*range(0x81,0x89)))

class UnifiedClient(NativeClient):
    def __init__(self,folder):
        super().__init__(folder)
        try:self.attempts=self._resources.enter_context((Path(folder)/'attempts.jsonl').open('x',encoding='utf8'))
        except Exception:
            super().close();raise
        self.owner=threading.get_ident();self.quarantined=set();self.failed=False
        self.max_attempts=3;self.timeout=2.;self.backoff=.25

    def _log_attempt(self,**record):
        self.attempts.write(json.dumps({'time':time.time(),**record})+'\n');self.attempts.flush()

    def _nonce(self):
        for _ in range(256):
            self.nonce=(self.nonce+1)&255
            if self.nonce not in self.quarantined:return self.nonce
        raise RuntimeError('All 256 nonces quarantined; new session required')

    def _check(self):
        if self._closed:raise RuntimeError('Unified client is closed')
        if self.error:raise self.error
        if self.sequence_gaps:raise RuntimeError('C2H sequence gap; session stopped')

    def _pending(self):
        while True:
            try:event=self.received.get_nowait()
            except queue.Empty:return
            response=bytes.fromhex(event['frame']);nonce=response[3]
            if nonce not in self.quarantined:raise RuntimeError(f'Unexpected queued response nonce {nonce:#x}')
            self._log_attempt(event='quarantined_late',nonce=nonce,response=event['frame'])

    def command(self,op,a=0,b=0,*,bad_crc=False,expected_marker=0xd5):
        if threading.get_ident()!=self.owner:raise RuntimeError('Unified client is confined to its creating thread')
        if self.failed:raise RuntimeError('Unified client failed; new session required')
        if not all(type(x) is int and 0<=x<=255 for x in (op,a,b)):raise ValueError('Byte operand out of bounds')
        attempts=self.max_attempts if op in RETRYABLE and not bad_crc and expected_marker==0xd5 else 1
        try:
            self._check();self._pending()
            for attempt in range(1,attempts+1):
                nonce=self._nonce()
                data=bytes([op,nonce,a,b]);data+=bytes([xor(data)^(1 if bad_crc else 0)])
                started=time.monotonic()
                try:
                    with H2C.open('wb',buffering=0) as h2c:
                        if h2c.write(data)!=5:raise RuntimeError('Incomplete H2C submission')
                except Exception as exc:
                    self._log_attempt(event='submission_error_unknown',attempt=attempt,nonce=nonce,error=str(exc))
                    raise
                self._log_attempt(event='submitted_unknown',attempt=attempt,nonce=nonce,request=data.hex())
                deadline=started+self.timeout
                while True:
                    self._check();remaining=deadline-time.monotonic()
                    if remaining<=0:break
                    try:event=self.received.get(timeout=min(.05,remaining))
                    except queue.Empty:continue
                    self._check()
                    response=bytes.fromhex(event['frame']);got=response[3]
                    if got in self.quarantined:
                        self._log_attempt(event='quarantined_late',nonce=got,response=event['frame']);continue
                    if got!=nonce or response[2]!=expected_marker:
                        raise RuntimeError(f'Unexpected nonce/status: {response.hex()}')
                    record={'time':time.time(),'request':data.hex(),'response':response.hex(),
                            'duration_ms':(time.monotonic()-started)*1000,'event_sequence':event['sequence']}
                    self.transactions.write(json.dumps(record)+'\n');self.transactions.flush()
                    self._log_attempt(event='response',attempt=attempt,nonce=nonce,response=event['frame'])
                    return response[4]
                self.quarantined.add(nonce)
                self._log_attempt(event='timeout_quarantined',attempt=attempt,nonce=nonce)
                if attempt<attempts:
                    time.sleep(self.backoff);self._check();self._pending()
            raise TimeoutError(f'No response after {attempts} attempt(s); session stopped')
        except Exception:
            self.failed=True
            raise
