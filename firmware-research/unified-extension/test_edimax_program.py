import json,tempfile,types,unittest,sys
from pathlib import Path
from unittest.mock import patch
import edimax_program as c

def encoded(actions): return json.dumps({'actions':actions}).encode()

class ValidationTests(unittest.TestCase):
    def test_example(self):
        actions=c.read_session(Path(__file__).with_name('example-session.json'))
        self.assertEqual(len(actions),5)
    def test_invalid_actions(self):
        bad=[[],[{'action':'run'}],[{'action':'nope'}],
             [{'action':'host-memory','extra':1}],
             [{'action':'upload','version':True,'hex':'010102'}],
             [{'action':'upload','version':2,'hex':'060f000800'}],
             [{'action':'upload','version':2,'hex':'061000080000'}],
             [{'action':'upload','version':1,'hex':'01 0102'}],
             [{'action':'host-memory'}]*33]
        for actions in bad:
            with self.subTest(actions=actions),self.assertRaises(ValueError): c.validate_bytes(encoded(actions))
    def test_size_and_duplicate_keys(self):
        with self.assertRaises(ValueError):c.validate_bytes(b' '*8193)
        with self.assertRaises(ValueError):c.validate_bytes(b'{"actions":[],"actions":[]}')
    def test_execution_revalidates_before_directory_or_import(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'not-created'
            with self.assertRaises(ValueError):c.execute([{'action':'run'}],out)
            self.assertFalse(out.exists())
    def test_validation_only_never_imports_client_or_opens_usb(self):
        with patch('sys.argv',['edimax_program.py',str(Path(__file__).with_name('example-session.json'))]), patch.object(c,'execute',side_effect=AssertionError('hardware access')):
            self.assertEqual(c.main(),0)
    def test_execute_requires_expected_ping_and_closes(self):
        calls=[]
        class Fake:
            def __init__(self,folder):calls.append(('init',folder))
            def command(self,*args):calls.append(args);return 4
            def close(self):calls.append(('close',))
        with tempfile.TemporaryDirectory() as d, patch.dict(sys.modules,{'unified_client':types.SimpleNamespace(UnifiedClient=Fake)}):
            with self.assertRaisesRegex(RuntimeError,'PING 5'):c.execute([{'action':'host-memory'}],Path(d)/'new')
        self.assertEqual(calls[1:],[(1,),('close',)])
    def test_existing_directory_refuses_opening_client(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError):c.execute([{'action':'host-memory'}],Path(d))

if __name__=='__main__':unittest.main()
