import io,unittest,threading
from programs import ProgramSession
class Device:
    def __init__(self):self.calls=[]
    def command(self,op,a,b):
        self.calls.append((op,a,b))
        if op in (0x81,0x83):return (a+b)%256
        if op==0x84:return (a-b)%256
        if op==0x85:return 0 if a==b else (255 if a<b else 1)
        if op in (0x82,0x86,0x87,0x88):return a
        raise ValueError(op)
class ProgramTests(unittest.TestCase):
    def test_upload_replace_and_device_execution(self):
        c=Device();v=ProgramSession(c,io.StringIO())
        v.upload(b'\1\xff\1');self.assertEqual(v.execute(),0)
        v.upload(b'\1\x25\x63');self.assertEqual(v.execute(),136)
        self.assertEqual(c.calls,[(0x81,255,1),(0x81,37,99)])
        self.assertEqual(v.generation,2)
    def test_malformed_rejected_before_usb(self):
        c=Device();v=ProgramSession(c,io.StringIO())
        for p in (b'',b'\1',b'\1\2\3\4',b'\2\3\4'):
            with self.assertRaises(ValueError):v.upload(p)
        self.assertEqual(c.calls,[])
        with self.assertRaises(RuntimeError):v.execute()
    def test_v2_state_survives_replacement(self):
        c=Device();v=ProgramSession(c,io.StringIO())
        v.upload(bytes([2,250,0,3,12,0,6,15,0,8,0,0]),2)
        self.assertEqual(v.execute(),6)
        v.upload(bytes([7,15,0,4,7,0,5,255,0,8,0,0]),2)
        self.assertEqual(v.execute(),0)
        self.assertEqual(v.memory[15],6)
        self.assertEqual(c.calls[4],(0x87,6,15))
    def test_v2_bounds_and_reserved_fields(self):
        c=Device();v=ProgramSession(c,io.StringIO())
        cases=[b'',bytes([8,0]),bytes([8,0,0])*17,bytes([9,0,0,8,0,0]),bytes([2,1,1,8,0,0]),bytes([6,16,0,8,0,0]),bytes([7,255,0,8,0,0]),bytes([8,0,0,2,1,0]),bytes([2,1,0]),bytes([8,1,0])]
        for program in cases:
            with self.subTest(program=program.hex()),self.assertRaises(ValueError):v.upload(program,2)
        self.assertEqual(c.calls,[])
    def test_invalid_upload_preserves_previous_program(self):
        v=ProgramSession(Device(),io.StringIO());v.upload(b'\1\2\3')
        with self.assertRaises(ValueError):v.upload(bytes([6,16,0,8,0,0]),2)
        self.assertEqual(v.execute(),5);self.assertEqual(v.generation,1)
    def test_partial_failure_does_not_commit_host_memory(self):
        c=Device();v=ProgramSession(c,io.StringIO());v.upload(bytes([2,37,0,6,0,0,8,0,0]),2)
        original=c.command
        def failing(op,a,b):
            if op==0x88:raise TimeoutError('simulated missing response')
            return original(op,a,b)
        c.command=failing
        with self.assertRaises(TimeoutError):v.execute()
        self.assertEqual(v.memory,bytearray(16))
        with self.assertRaises(RuntimeError):v.execute()
        with self.assertRaises(RuntimeError):v.upload(b'\1\2\3')
    def test_final_log_failure_does_not_commit(self):
        class BrokenLog(io.StringIO):
            def write(self,text):
                if '"event": "execution"' in text:raise OSError('simulated full disk')
                return super().write(text)
        v=ProgramSession(Device(),BrokenLog());v.upload(bytes([2,37,0,6,0,0,8,0,0]),2)
        with self.assertRaises(OSError):v.execute()
        self.assertEqual(v.memory,bytearray(16));self.assertTrue(v.failed)
    def test_other_thread_rejected_before_usb(self):
        c=Device();v=ProgramSession(c,io.StringIO());v.upload(b'\1\2\3');errors=[]
        def other():
            try:v.execute()
            except RuntimeError as e:errors.append(str(e))
        t=threading.Thread(target=other);t.start();t.join()
        self.assertEqual(len(errors),1);self.assertEqual(c.calls,[])
if __name__=='__main__':unittest.main()
