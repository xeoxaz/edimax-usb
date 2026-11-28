"""Offline CLI regressions; every Windows API and network operation is mocked."""
from contextlib import redirect_stdout, redirect_stderr
import ctypes as c
from io import StringIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import uuid
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).parent))
import control

GUID = '01234567-89ab-cdef-0123-456789abcdef'
DEVICE = r'USB\VID_7392&PID_7811\EXAMPLE'
TARGET = {'device_id':DEVICE, 'guid':GUID, 'name':'Wi-Fi USB'}
NS = {'w':'http://www.microsoft.com/networking/WLAN/profile/v1'}


class ProfileTests(unittest.TestCase):
    def test_ssid_limit_counts_utf8_bytes_and_rejects_controls(self):
        self.assertEqual(control.validate_ssid('é'*16), ('é'*16).encode())
        self.assertEqual(control.validate_ssid('x'*32), b'x'*32)
        for name in ('', 'x'*33, 'é'*17, 'line\nbreak', 'tab\tname', 'nul\0name'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                control.validate_ssid(name)

    def test_profile_escapes_ssid_and_secret_and_preserves_exact_bytes(self):
        name = 'café <&> "network"'
        password = 'secret<&>"123'
        root = ET.fromstring(control.profile_xml(name,password,hidden=True))
        self.assertEqual(root.find('w:SSIDConfig/w:SSID/w:name',NS).text,name)
        self.assertEqual(root.find('w:SSIDConfig/w:SSID/w:hex',NS).text,name.encode().hex())
        self.assertEqual(root.find('w:SSIDConfig/w:nonBroadcast',NS).text,'true')
        self.assertEqual(root.find('w:MSM/w:security/w:sharedKey/w:keyMaterial',NS).text,password)
        self.assertEqual(root.find('w:MSM/w:security/w:authEncryption/w:authentication',NS).text,'WPA2PSK')
        self.assertEqual(root.find('w:connectionMode',NS).text,'manual')

    def test_password_bounds_and_open_profile_has_no_secret(self):
        for password in ('x'*8, 'x'*63):
            ET.fromstring(control.profile_xml('network',password))
        for password in ('', 'x'*7, 'x'*64, 'password\n', 'passwörd', 'password\x7f'):
            with self.subTest(password=password), self.assertRaises(ValueError):
                control.profile_xml('network',password)
        root = ET.fromstring(control.profile_xml('network'))
        self.assertIsNone(root.find('w:MSM/w:security/w:sharedKey',NS))
        self.assertEqual(root.find('w:MSM/w:security/w:authEncryption/w:authentication',NS).text,'open')


class IdentityTests(unittest.TestCase):
    def test_absent_or_ambiguous_target_never_runs_mapping_command(self):
        for count, ids in ((0,[]), (2,[DEVICE,DEVICE+'2']), (1,[])):
            with self.subTest(count=count,ids=ids), \
                 patch.object(control,'native_devices',return_value={'device_count':count,'device_ids':ids}), \
                 patch.object(control.subprocess,'run') as run:
                with self.assertRaises(ValueError): control.resolve_target()
                run.assert_not_called()

    def test_mapping_uses_exact_identity_not_localized_friendly_name(self):
        rows = [{'device_id':DEVICE.lower(),'interface_guid':'{'+GUID.upper()+'}', 'name':'Adaptador inalámbrico'},
                {'device_id':'PCI\\OTHER','interface_guid':'fedcba98-7654-3210-fedc-ba9876543210','name':'Adaptador inalámbrico'}]
        with patch.object(control,'native_devices',return_value={'device_count':1,'device_ids':[DEVICE]}), \
             patch.object(control.subprocess,'run',return_value=SimpleNamespace(stdout=json.dumps({'adapters':rows}))):
            self.assertEqual(control.resolve_target(),dict(TARGET,name='Adaptador inalámbrico'))
            rows.append(rows[0].copy())
        with patch.object(control,'native_devices',return_value={'device_count':1,'device_ids':[DEVICE]}), \
             patch.object(control.subprocess,'run',return_value=SimpleNamespace(stdout=json.dumps({'adapters':rows}))):
            with self.assertRaises(ValueError): control.resolve_target()

    def test_replaced_device_or_interface_is_rejected(self):
        for changed in (dict(TARGET,device_id=DEVICE+'2'),dict(TARGET,guid='fedcba98-7654-3210-fedc-ba9876543210')):
            with self.subTest(changed=changed), patch.object(control,'resolve_target',return_value=changed):
                with self.assertRaisesRegex(ValueError,'identity changed'): control.verify_target(TARGET)


class VerificationTests(unittest.TestCase):
    def test_wrong_ssid_is_not_success_and_timeout_is_explicit(self):
        with patch.object(control,'query_interface',return_value={'state':'connected','ssid':'other','ssid_hex':b'other'.hex()}) as query, \
             patch.object(control.time,'monotonic',side_effect=[0,0,1]), \
             patch.object(control.time,'sleep'), patch.object(control,'verify_target') as verify:
            with self.assertRaisesRegex(TimeoutError,'not confirmed'):
                control.wait_for(TARGET,'wanted',timeout=1)
            self.assertEqual(query.call_count,2)
            query.assert_called_with(GUID)
            verify.assert_not_called()

    def test_connected_requires_exact_ssid_bytes_and_rechecks_identity(self):
        expected = {'state':'connected','ssid':'é','ssid_hex':'é'.encode().hex()}
        wrong_bytes = dict(expected,ssid_hex='e9')
        with patch.object(control,'query_interface',side_effect=[wrong_bytes,expected]), \
             patch.object(control.time,'monotonic',return_value=0), \
             patch.object(control.time,'sleep') as sleep, patch.object(control,'verify_target') as verify:
            self.assertEqual(control.wait_for(TARGET,'é'),expected)
            sleep.assert_called_once()
            verify.assert_called_once_with(TARGET)

    def test_disconnect_waits_for_disconnected_and_rejects_target_replacement(self):
        with patch.object(control,'query_interface',side_effect=[{'state':'disconnecting'},{'state':'disconnected'}]), \
             patch.object(control.time,'monotonic',return_value=0), patch.object(control.time,'sleep'), \
             patch.object(control,'verify_target',side_effect=ValueError('identity changed')):
            with self.assertRaisesRegex(ValueError,'identity changed'): control.wait_for(TARGET)


class NativeControlTests(unittest.TestCase):
    def test_connect_passes_exact_guid_ssid_mode_profile_and_reports_api_failure(self):
        captured = []
        def call(handle, identifier, parameters, reserved):
            guid = c.cast(identifier,c.POINTER(control.GUID)).contents
            params = c.cast(parameters,c.POINTER(control.ConnectionParameters)).contents
            ssid = params.ssid.contents
            captured.append((str(uuid.UUID(bytes_le=bytes(guid))), bytes(ssid.data[:ssid.length]),
                             params.mode, params.profile, params.bss_type, params.flags))
            return 0
        client = control.WifiControl.__new__(control.WifiControl)
        client.handle = c.c_void_p(123)
        client.api = SimpleNamespace(WlanConnect=Mock(side_effect=call))
        client.connect(GUID,'café',profile='Saved profile')
        client.connect(GUID,'café',xml='<temporary/>')
        self.assertEqual(captured,[(GUID,'café'.encode(),0,'Saved profile',1,0),
                                   (GUID,'café'.encode(),1,'<temporary/>',1,0)])
        client.api.WlanConnect.side_effect = None
        client.api.WlanConnect.return_value = 5
        with self.assertRaisesRegex(OSError,'WlanConnect.*access denied'):
            client.connect(GUID,'café')


class CommandTests(unittest.TestCase):
    def test_status_queries_only_and_never_constructs_mutating_client(self):
        output = StringIO()
        with patch.object(control.sys,'platform','win32'), patch.object(control,'resolve_target',return_value=TARGET) as resolve, \
             patch.object(control,'query_interface',return_value={'state':'disconnected'}) as query, \
             patch.object(control,'WifiControl') as client, redirect_stdout(output):
            self.assertEqual(control.main(['status']),0)
            self.assertEqual(resolve.call_count,2)
            query.assert_called_once_with(GUID)
            client.assert_not_called()
        self.assertEqual(json.loads(output.getvalue()),{'adapter':TARGET['name'],'state':'disconnected'})

    def test_connect_identity_change_refuses_mutation(self):
        error = StringIO()
        with patch.object(control.sys,'platform','win32'), \
             patch.object(control,'resolve_target',side_effect=[TARGET,dict(TARGET,device_id=DEVICE+'2')]), \
             patch.object(control,'WifiControl') as client, patch.object(control,'wait_for') as wait, redirect_stderr(error):
            self.assertEqual(control.main(['connect','network']),1)
            client.assert_not_called()
            wait.assert_not_called()
        self.assertIn('identity changed',error.getvalue())

    def test_invalid_password_never_resolves_target_or_prints_secret(self):
        secret = 'short'
        error = StringIO()
        with patch.object(control.sys,'platform','win32'), patch.object(control.sys.stdin,'isatty',return_value=True), \
             patch.object(control.getpass,'getpass',return_value=secret), patch.object(control,'resolve_target') as resolve, \
             patch.object(control,'WifiControl') as client, redirect_stderr(error):
            self.assertEqual(control.main(['connect','network','--ask-password']),1)
            resolve.assert_not_called()
            client.assert_not_called()
        self.assertNotIn(secret,error.getvalue())


if __name__ == '__main__':
    unittest.main()
