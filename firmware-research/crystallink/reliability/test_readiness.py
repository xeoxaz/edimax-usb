import io
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from trial import wait_association


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.wpa=SimpleNamespace(poll=lambda:None,returncode=None)
        self.client=SimpleNamespace(error=None)
        self.log=io.StringIO()
    def sleep(self,seconds):self.now+=seconds
    def call(self,query,timeout=1):
        return wait_association(self.wpa,self.client,self.log,timeout=timeout,query=query,clock=lambda:self.now,sleep=self.sleep)
    def test_control_socket_creation_race(self):
        query=Mock(side_effect=[{'returncode':255,'stdout':'','stderr':'Failed to connect to non-global ctrl_ifname: wlu1'},
                               {'returncode':0,'stdout':'wpa_state=ASSOCIATING\n','stderr':''},
                               {'returncode':0,'stdout':'wpa_state=COMPLETED\nssid=REDACTED_NETWORK\n','stderr':''}])
        self.assertIn('COMPLETED',self.call(query));self.assertEqual(query.call_count,3)
        self.assertEqual(len(self.log.getvalue().splitlines()),3)
    def test_missing_control_socket_is_bounded(self):
        query=Mock(return_value={'returncode':255,'stdout':'','stderr':'no socket'})
        with self.assertRaises(TimeoutError):self.call(query)
        self.assertEqual(query.call_count,4)
    def test_exited_supplicant_fails_immediately(self):
        self.wpa.poll=lambda:1;self.wpa.returncode=1;query=Mock()
        with self.assertRaises(RuntimeError):self.call(query)
        query.assert_not_called()
    def test_wrong_ssid_never_ready(self):
        query=Mock(return_value={'returncode':0,'stdout':'wpa_state=COMPLETED\nssid=other\n','stderr':''})
        with self.assertRaises(TimeoutError):self.call(query)

if __name__=='__main__':unittest.main()
