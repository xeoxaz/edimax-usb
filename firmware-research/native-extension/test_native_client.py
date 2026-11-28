"""Offline C2H collector tests; never opens a USB device."""
import io,json,queue,threading,unittest
from contextlib import contextmanager
from pathlib import Path
import tempfile
from unittest.mock import Mock, patch
import native_client as n

class RecordingLog(io.StringIO):
    def __init__(self, order): super().__init__(); self.order=order
    def flush(self): self.order.append('log-flush'); super().flush()

class FakeUSB:
    def __init__(self, events, order):
        self.events=list(events); self.order=order; self.reads=[]; self.acked=0; self.owner=None
    def read(self,addr,size):
        self.reads.append((addr,size)); frame=self.events[0]
        if addr==0x1af:return bytes([frame if isinstance(frame,int) else 255])
        return frame[:size]
    def acknowledge(self):
        self.order.append('ack'); self.acked+=1; self.events.pop(0)
        if not self.events: self.owner.stop.set()

def make_client(frames):
    c=object.__new__(n.NativeClient); order=[]; c.stop=threading.Event(); c.error=None
    c.usb=FakeUSB(frames,order);c.usb.owner=c;c.events=RecordingLog(order)
    c.received=queue.Queue(maxsize=32);c.last_sequence=None;c.native_count=0;c.custom_count=0;c.sequence_gaps=[]
    return c,order


@contextmanager
def construction():
    """Real temporary log files, fake lock, USB, and thread; no device I/O."""
    with tempfile.TemporaryDirectory() as folder:
        lock=io.StringIO()
        usb=Mock()
        usb.read.return_value=b'\x44\x00\x00\x00'
        thread=Mock()
        thread.is_alive.return_value=False
        logs=[]
        original_open=Path.open
        def record_open(path,*args,**kwargs):
            result=original_open(path,*args,**kwargs)
            logs.append(result)
            return result
        with patch.object(n,'open',return_value=lock,create=True), \
             patch.object(n.fcntl,'flock') as flock, \
             patch.object(n,'Transport',return_value=usb) as transport, \
             patch.object(n.threading,'Thread',return_value=thread), \
             patch.object(Path,'open',record_open):
            yield Path(folder),lock,usb,thread,logs,flock,transport


class LifecycleTests(unittest.TestCase):
    def test_transport_open_failure_exits_initialized_context(self):
        for failure in (None, OSError('open failed')):
            with self.subTest(failure=failure):
                lib=Mock()
                lib.libusb_init.return_value=0
                lib.libusb_open_device_with_vid_pid.return_value=None
                lib.libusb_open_device_with_vid_pid.side_effect=failure
                with patch.object(n.c,'CDLL',return_value=lib):
                    with self.assertRaises((RuntimeError,OSError)):
                        n.Transport()
                lib.libusb_exit.assert_called_once()
                lib.libusb_close.assert_not_called()

    def test_failed_libusb_init_does_not_exit_uninitialized_context(self):
        lib=Mock()
        lib.libusb_init.return_value=-1
        with patch.object(n.c,'CDLL',return_value=lib), self.assertRaises(RuntimeError):
            n.Transport()
        lib.libusb_exit.assert_not_called()
        lib.libusb_open_device_with_vid_pid.assert_not_called()

    def test_transport_close_is_idempotent(self):
        lib=Mock()
        lib.libusb_init.return_value=0
        lib.libusb_open_device_with_vid_pid.return_value=123
        with patch.object(n.c,'CDLL',return_value=lib):
            usb=n.Transport()
        usb.close();usb.close()
        lib.libusb_close.assert_called_once_with(123)
        lib.libusb_exit.assert_called_once()

    def test_partial_client_initialization_releases_acquired_resources(self):
        for failure in ('lock','transport','read','readiness','events','transactions','thread'):
            with self.subTest(failure=failure), construction() as fixture:
                folder,lock,usb,thread,logs,flock,transport=fixture
                if failure=='lock':flock.side_effect=BlockingIOError('already locked')
                elif failure=='transport':transport.side_effect=RuntimeError('unavailable')
                elif failure=='read':usb.read.side_effect=OSError('USB read failed')
                elif failure=='readiness':usb.read.return_value=b'\x00'*4
                elif failure in ('events','transactions'):
                    (folder/(failure+'.jsonl')).write_text('preserved')
                elif failure=='thread':thread.start.side_effect=RuntimeError('cannot start')
                with self.assertRaises((OSError,RuntimeError)):
                    n.NativeClient(folder)
                self.assertTrue(lock.closed)
                self.assertTrue(all(log.closed for log in logs))
                if failure in ('lock','transport'):usb.close.assert_not_called()
                else:usb.close.assert_called_once()
                if failure in ('events','transactions'):
                    self.assertEqual((folder/(failure+'.jsonl')).read_text(),'preserved')

    def test_close_retains_resources_until_collector_stops(self):
        with construction() as fixture:
            folder,lock,usb,thread,logs,_,_=fixture
            client=n.NativeClient(folder)
            thread.is_alive.return_value=True
            with self.assertRaisesRegex(RuntimeError,'resources retained'):
                client.close()
            self.assertTrue(client.stop.is_set())
            self.assertFalse(lock.closed)
            self.assertTrue(all(not log.closed for log in logs))
            usb.close.assert_not_called()
            thread.is_alive.return_value=False
            client.close();client.close()
            usb.close.assert_called_once()
            self.assertTrue(lock.closed)
            self.assertTrue(all(log.closed for log in logs))
            with self.assertRaisesRegex(RuntimeError,'closed'):
                client.command(1)

    def test_collector_error_still_closes_every_resource(self):
        with construction() as fixture:
            folder,lock,usb,thread,logs,_,_=fixture
            client=n.NativeClient(folder)
            client.error=RuntimeError('collector failed')
            with self.assertRaisesRegex(RuntimeError,'collector failed'):
                client.close()
            client.close()
            self.assertTrue(lock.closed)
            self.assertTrue(all(log.closed for log in logs))
            usb.close.assert_called_once()

class NativeTests(unittest.TestCase):
    def test_native_then_custom_order_and_two_reads(self):
        payload=bytes([0xd5,0x55,0x11]); payload+=bytes([n.xor(payload)])
        c,order=make_client([bytes([0x23,7,0x11,0x22]),bytes([0x4f,8])+payload])
        c._pump(); self.assertIsNone(c.error)
        self.assertEqual(order,['log-flush','ack','log-flush','ack'])
        records=[json.loads(s) for s in c.events.getvalue().splitlines()]
        self.assertEqual([r['custom'] for r in records],[False,True])
        self.assertEqual((c.native_count,c.custom_count),(1,1))
        self.assertEqual(c.usb.reads.count((0x1a0,4)),2)
        self.assertEqual(c.usb.reads.count((0x1a0,6)),2)
        self.assertEqual(c.received.get_nowait()['sequence'],8)

    def test_bad_custom_checksum_not_acked(self):
        c,_=make_client([bytes([0x4f,1,0xd5,1,2,0])]);c._pump()
        self.assertIn('integrity',str(c.error)); self.assertEqual(c.usb.acked,0)

    def test_unknown_flag_not_acked(self):
        c,_=make_client([0xfe]);c._pump()
        self.assertIn('ownership',str(c.error)); self.assertEqual(c.usb.acked,0)

    def test_torn_frame_not_acked(self):
        c,_=make_client([bytes([0x23,3,4,5])]); original=c.usb.read; seen=[0]
        def read(addr,size):
            value=original(addr,size)
            if addr==0x1a0 and size==4:
                seen[0]+=1
                if seen[0]==2:return value[:-1]+bytes([value[-1]^1])
            return value
        c.usb.read=read;c._pump()
        self.assertIn('changed',str(c.error)); self.assertEqual(c.usb.acked,0)

    def test_bounded_reads_reject_before_usb(self):
        t=object.__new__(n.Transport)
        for address,size in [(0x1aa,4),(0x30,4),(0x1a0,16),(0x1a0,1)]:
            with self.subTest(address=address,size=size),self.assertRaises(ValueError):t.read(address,size)

if __name__=='__main__': unittest.main()
