"""Offline simulated H2C tests: no USB, network or firmware operations."""
import io,json,queue,threading,unittest
from contextlib import ExitStack
from pathlib import Path
import tempfile
from unittest.mock import Mock, patch
import unified_client as u

def event(nonce,result=3):
    payload=bytes([0xd5,nonce,result]);payload+=bytes([u.xor(payload)])
    return {'frame':(bytes([0x4f,1])+payload).hex(),'sequence':1}

class FakePath:
    def __init__(self,callback):self.callback=callback;self.requests=[]
    def open(self,*args,**kwargs):return self
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def write(self,data):self.requests.append(data);self.callback(self,data);return len(data)

def client():
    c=object.__new__(u.UnifiedClient);c.owner=threading.get_ident();c.quarantined=set();c.failed=False;c._closed=False
    c.nonce=0;c.error=None;c.sequence_gaps=[];c.received=queue.Queue();c.attempts=io.StringIO();c.transactions=io.StringIO()
    c.max_attempts=3;c.timeout=.005;c.backoff=0
    return c

class RetryTests(unittest.TestCase):
    def test_attempt_log_failure_closes_base_resources(self):
        cleanup=Mock()
        def initialize(client,folder):
            client._resources=ExitStack();client._resources.callback(cleanup)
            client._closed=False;client.stop=threading.Event();client.thread=None;client.error=None
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'attempts.jsonl';path.write_text('preserved')
            with patch.object(u.NativeClient,'__init__',initialize):
                with self.assertRaises(FileExistsError):u.UnifiedClient(folder)
            cleanup.assert_called_once()
            self.assertEqual(path.read_text(),'preserved')

    def test_close_closes_attempt_log_and_rejects_new_commands(self):
        cleanup=Mock()
        def initialize(client,folder):
            client._resources=ExitStack();client._resources.callback(cleanup)
            client._closed=False;client.stop=threading.Event();client.thread=None;client.error=None
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(u.NativeClient,'__init__',initialize):c=u.UnifiedClient(folder)
            c.close();c.close()
            self.assertTrue(c.attempts.closed)
            cleanup.assert_called_once()
            with self.assertRaisesRegex(RuntimeError,'closed'):c.command(1)

    def test_timeout_then_success_and_late_quarantine(self):
        c=client()
        def submit(path,data):
            if len(path.requests)==2:
                c.received.put(event(path.requests[0][1]));c.received.put(event(data[1],9))
        p=FakePath(submit)
        with patch.object(u,'H2C',p):self.assertEqual(c.command(0x81,2,7),9)
        self.assertEqual([x[1] for x in p.requests],[1,2]);self.assertEqual(c.quarantined,{1})
        events=[json.loads(s)['event'] for s in c.attempts.getvalue().splitlines()]
        self.assertIn('timeout_quarantined',events);self.assertIn('quarantined_late',events)
        self.assertEqual(len(c.transactions.getvalue().splitlines()),1)

    def test_nonce_wrap_skips_quarantine_and_exhaustion(self):
        c=client();c.nonce=254;c.quarantined={255,0}
        self.assertEqual(c._nonce(),1)
        c.quarantined=set(range(256))
        with self.assertRaisesRegex(RuntimeError,'256 nonces'):c._nonce()

    def test_exhausted_retry_poison(self):
        c=client();p=FakePath(lambda *_:None)
        with patch.object(u,'H2C',p),self.assertRaises(TimeoutError):c.command(1)
        self.assertEqual(len(p.requests),3);self.assertEqual(c.quarantined,{1,2,3})
        with self.assertRaisesRegex(RuntimeError,'failed'):c.command(1)

    def test_no_retry_unknown_and_bad_crc(self):
        for op,kw in [(0x90,{}),(0x81,{'bad_crc':True}),(0x81,{'expected_marker':0xd7})]:
            c=client();p=FakePath(lambda *_:None)
            with patch.object(u,'H2C',p),self.assertRaises(TimeoutError):c.command(op,**kw)
            self.assertEqual(len(p.requests),1)

    def test_unexpected_nonce_fatal(self):
        c=client();p=FakePath(lambda path,data:c.received.put(event(99)))
        with patch.object(u,'H2C',p),self.assertRaisesRegex(RuntimeError,'Unexpected nonce'):c.command(1)
        self.assertTrue(c.failed);self.assertEqual(len(p.requests),1)

    def test_thread_guard(self):
        c=client();fail=[]
        def worker():
            try:c.command(1)
            except Exception as e:fail.append(str(e))
        t=threading.Thread(target=worker);t.start();t.join()
        self.assertIn('confined',fail[0]);self.assertFalse(c.failed)

    def test_sequence_gap_poison_no_submission(self):
        c=client();c.sequence_gaps=[{'previous':1,'current':3}];p=FakePath(lambda *_:None)
        with patch.object(u,'H2C',p),self.assertRaisesRegex(RuntimeError,'sequence gap'):c.command(1)
        self.assertEqual(p.requests,[]);self.assertTrue(c.failed)

if __name__=='__main__':unittest.main()
