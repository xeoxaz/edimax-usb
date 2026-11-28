"""Structured sensing tests; no actual Windows or network queries."""
import ctypes as c
import json
import sys
import unittest
from unittest.mock import Mock, patch
import uuid

from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import telemetry
import wlan

DEVICE = r'USB\VID_7392&PID_7811\EXAMPLE'
GUID = '01234567-89ab-cdef-0123-456789abcdef'
OTHER = 'fedcba98-7654-3210-fedc-ba9876543210'


class TelemetryTests(unittest.TestCase):
    def setUp(self):
        telemetry.invalidate_network_identity()

    def tearDown(self):
        telemetry.invalidate_network_identity()

    def test_exact_identity_ignores_localized_or_duplicate_friendly_names(self):
        rows = [{'device_id': DEVICE.lower(), 'interface_guid': '{' + GUID.upper() + '}',
                 'name': 'Adaptador inalámbrico'},
                {'device_id': r'PCI\OTHER', 'interface_guid': OTHER,
                 'name': 'Adaptador inalámbrico'}]
        self.assertEqual(telemetry.select_interface(DEVICE, rows), GUID)

    def test_missing_ambiguous_or_reused_guid_mapping_rejected(self):
        target = {'device_id': DEVICE, 'interface_guid': GUID}
        for rows in ([], [target, target.copy()],
                     [target, {'device_id': 'other', 'interface_guid': GUID}],
                     [{'device_id': DEVICE, 'interface_guid': 'invalid'}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                telemetry.select_interface(DEVICE, rows)

    def test_network_uses_cached_exact_mapping_and_fresh_native_queries(self):
        devices = {'device_count': 1, 'device_ids': [DEVICE]}
        rows = [{'device_id': DEVICE, 'interface_guid': GUID}]
        with patch.object(telemetry, 'native_devices', return_value=devices), \
             patch.object(telemetry, 'adapter_mapping', return_value=rows) as mapping, \
             patch.object(telemetry, 'query_interface', return_value={'state':'disconnected'}) as query, \
             patch.object(telemetry, 'parse_wlan', side_effect=AssertionError('Legacy parser called')):
            for _ in range(2):
                self.assertEqual(telemetry.network(), {'state':'disconnected', 'device_id':DEVICE,
                                                      'interface_guid':GUID, 'network_validity':'valid'})
            self.assertEqual(mapping.call_count, 1)
            self.assertEqual(query.call_count, 2)
            telemetry.invalidate_network_identity()
            telemetry.network()
            self.assertEqual(mapping.call_count, 2)

    def test_absent_device_never_queries_mapping_or_wifi(self):
        with patch.object(telemetry, 'native_devices', return_value={'device_count':0,'device_ids':[]}), \
             patch.object(telemetry, 'adapter_mapping') as mapping, \
             patch.object(telemetry, 'query_interface') as query:
            self.assertEqual(telemetry.network()['network_validity'], 'device absent or ambiguous')
            mapping.assert_not_called()
            query.assert_not_called()

    def test_permission_error_is_explicit_and_invalidates_cache(self):
        devices = {'device_count':1, 'device_ids':[DEVICE]}
        with patch.object(telemetry, 'native_devices', return_value=devices), \
             patch.object(telemetry, 'adapter_mapping', return_value=[{'device_id':DEVICE,'interface_guid':GUID}]) as mapping, \
             patch.object(telemetry, 'query_interface', side_effect=wlan.api_error('WlanQueryInterface',5)):
            result = telemetry.network()
            self.assertIn('access denied', result['network_validity'])
            self.assertEqual(result['interface_guid'], GUID)
            self.assertNotIn('signal', result)
            telemetry.network()
            self.assertEqual(mapping.call_count, 2)

    def test_replacement_or_invalidation_during_query_discards_result(self):
        devices = {'device_count':1, 'device_ids':[DEVICE]}
        replacement = {'device_count':1, 'device_ids':[DEVICE+'2']}
        with patch.object(telemetry, 'native_devices', side_effect=[devices,replacement]), \
             patch.object(telemetry, 'adapter_mapping', return_value=[{'device_id':DEVICE,'interface_guid':GUID}]), \
             patch.object(telemetry, 'query_interface', return_value={'state':'connected','signal':'80%'}):
            self.assertIn('identity changed', telemetry.network()['network_validity'])
        def invalidate(_):
            telemetry.invalidate_network_identity()
            return {'state':'connected','signal':'80%'}
        with patch.object(telemetry, 'native_devices', return_value=devices), \
             patch.object(telemetry, 'adapter_mapping', return_value=[{'device_id':DEVICE,'interface_guid':GUID}]), \
             patch.object(telemetry, 'query_interface', side_effect=invalidate):
            self.assertIn('invalidated', telemetry.network()['network_validity'])

    def test_mapping_reads_structured_json(self):
        rows = [{'device_id':DEVICE, 'interface_guid':GUID}]
        with patch.object(telemetry, 'run', return_value=json.dumps({'adapters':rows})) as command:
            self.assertEqual(telemetry.adapter_mapping(), rows)
            self.assertIn('Win32_NetworkAdapter', command.call_args.args[0][-1])


class NativeWifiTests(unittest.TestCase):
    def api(self, state=4, connection=None, error=0, short=False):
        api = Mock()
        storage = []
        def open_handle(version, reserved, negotiated, handle):
            negotiated._obj.value = 2
            handle._obj.value = 123
            return 0
        def query(handle, guid, opcode, reserved, size, pointer, kind):
            self.assertEqual(bytes(guid._obj), uuid.UUID(GUID).bytes_le)
            value = wlan.ENUM(state) if opcode == 6 else connection
            storage.append(value)
            pointer._obj.value = c.addressof(value)
            size._obj.value = 1 if short else c.sizeof(value)
            return error
        api.WlanOpenHandle.side_effect = open_handle
        api.WlanQueryInterface.side_effect = query
        api.WlanCloseHandle.return_value = 0
        return api

    def test_abi_layout_and_guid(self):
        self.assertEqual(c.sizeof(wlan.GUID), 16)
        self.assertEqual(c.sizeof(wlan.SSID), 36)
        self.assertEqual(c.sizeof(wlan.Association), 68)
        self.assertEqual(c.sizeof(wlan.Connection), 604)
        self.assertEqual(wlan.Association.phy_type.offset, 48)
        self.assertEqual(wlan.Connection.association.offset, 520)
        self.assertEqual(bytes(wlan.GUID.from_string(GUID)), uuid.UUID(GUID).bytes_le)

    def test_disconnected_skips_connection_details_and_releases_resources(self):
        api = self.api()
        with wlan.NativeWifi(api) as client:
            self.assertEqual(client.read(GUID), {'state':'disconnected'})
        self.assertEqual(api.WlanQueryInterface.call_count, 1)
        self.assertEqual(api.WlanFreeMemory.call_count, 1)
        self.assertEqual(api.WlanCloseHandle.call_count, 1)
        client.close()
        self.assertEqual(api.WlanCloseHandle.call_count, 1)

    def connection(self):
        value = wlan.Connection()
        value.state = 1
        ssid = 'réseau'.encode()
        value.association.ssid.length = len(ssid)
        value.association.ssid.data[:len(ssid)] = ssid
        value.association.signal_quality = 75
        value.association.bssid[:] = bytes.fromhex('001122334455')
        return value

    def test_connected_reads_copied_details_and_frees_both_queries(self):
        api = self.api(state=1, connection=self.connection())
        with wlan.NativeWifi(api) as client:
            result = client.read(GUID)
        self.assertEqual(result['signal'], '75%')
        self.assertEqual(result['ssid'], 'réseau')
        self.assertEqual(result['bssid'], '00:11:22:33:44:55')
        self.assertEqual(api.WlanFreeMemory.call_count, 2)
        self.assertEqual(api.WlanCloseHandle.call_count, 1)

    def test_query_error_or_short_buffer_still_frees_and_closes(self):
        for options, error in (({'error':5}, OSError), ({'short':True},ValueError)):
            api = self.api(**options)
            with self.subTest(options=options), self.assertRaises(error):
                with wlan.NativeWifi(api) as client:
                    client.read(GUID)
            self.assertEqual(api.WlanFreeMemory.call_count, 1)
            self.assertEqual(api.WlanCloseHandle.call_count, 1)

    def test_changed_connection_or_bad_signal_never_publishes_details(self):
        for field, value in (('state',4), ('quality',101), ('ssid',33)):
            connection = self.connection()
            if field == 'state': connection.state=value
            elif field == 'quality': connection.association.signal_quality=value
            else: connection.association.ssid.length=value
            api=self.api(state=1,connection=connection)
            with self.subTest(field=field), self.assertRaises(ValueError):
                with wlan.NativeWifi(api) as client: client.read(GUID)
            self.assertEqual(api.WlanFreeMemory.call_count,2)
            self.assertEqual(api.WlanCloseHandle.call_count,1)

    def test_open_error_releases_unexpected_returned_handle(self):
        api=self.api()
        def fail(*args):
            args[-1]._obj.value=123
            return 5
        api.WlanOpenHandle.side_effect=fail
        with self.assertRaises(OSError): wlan.NativeWifi(api)
        api.WlanCloseHandle.assert_called_once()
        api.WlanQueryInterface.assert_not_called()


@unittest.skipUnless(sys.platform == 'win32', 'Windows callback ABI')
class NotificationTests(unittest.TestCase):
    def test_network_callback_passes_guid_and_ignores_other_notification_sources(self):
        from notifications import Notifications, WlanData
        callback=object.__new__(Notifications)
        callback.signal=Mock()
        data=WlanData()
        data.source=8; data.code=21
        data.guid[:]=uuid.UUID(GUID).bytes_le
        callback._network(c.pointer(data),None)
        callback.signal.assert_called_once_with('network','WLAN notification 21',GUID)
        callback.signal.reset_mock()
        data.source=16
        callback._network(c.pointer(data),None)
        callback.signal.assert_not_called()


if __name__ == '__main__':
    unittest.main()
