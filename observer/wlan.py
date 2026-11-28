"""Read-only, GUID-scoped Windows Native Wifi queries.

Layouts and ownership follow Microsoft's wlanapi.h documentation:
https://learn.microsoft.com/windows/win32/api/wlanapi/nf-wlanapi-wlanqueryinterface
https://learn.microsoft.com/windows/win32/api/wlanapi/ns-wlanapi-wlan_connection_attributes
https://learn.microsoft.com/windows/win32/api/wlanapi/ns-wlanapi-wlan_association_attributes
No scan, connect, disconnect, profile, or interface-setting API is imported.
"""
import ctypes as c
import sys
import uuid

DWORD = c.c_uint32
ENUM = c.c_int32
WCHAR = c.c_uint16


class GUID(c.Structure):
    _fields_ = [('data1', DWORD), ('data2', c.c_uint16), ('data3', c.c_uint16),
                ('data4', c.c_ubyte * 8)]

    @classmethod
    def from_string(cls, value):
        return cls.from_buffer_copy(uuid.UUID(str(value)).bytes_le)


class SSID(c.Structure):
    _fields_ = [('length', DWORD), ('data', c.c_ubyte * 32)]


class Association(c.Structure):
    _fields_ = [('ssid', SSID), ('bss_type', ENUM), ('bssid', c.c_ubyte * 6),
                ('phy_type', ENUM), ('phy_index', DWORD), ('signal_quality', DWORD),
                ('rx_rate', DWORD), ('tx_rate', DWORD)]


class Security(c.Structure):
    _fields_ = [('security_enabled', c.c_int32), ('one_x_enabled', c.c_int32),
                ('auth_algorithm', ENUM), ('cipher_algorithm', ENUM)]


class Connection(c.Structure):
    _fields_ = [('state', ENUM), ('mode', ENUM), ('profile', WCHAR * 256),
                ('association', Association), ('security', Security)]


STATES = {0: 'not_ready', 1: 'connected', 2: 'ad_hoc_network_formed',
          3: 'disconnecting', 4: 'disconnected', 5: 'associating',
          6: 'discovering', 7: 'authenticating'}


def canonical_guid(value):
    return str(uuid.UUID(str(value)))


def api_error(operation, code):
    reason = ('access denied; Windows location/privacy permission may be required'
              if code == 5 else f'Windows error {code}')
    return OSError(code, f'{operation}: {reason}')


class NativeWifi:
    def __init__(self, api=None):
        if api is None:
            if sys.platform != 'win32':
                raise OSError('Native Wifi requires Windows')
            api = c.WinDLL('wlanapi')
        self.api = api
        api.WlanOpenHandle.argtypes = [DWORD, c.c_void_p, c.POINTER(DWORD), c.POINTER(c.c_void_p)]
        api.WlanOpenHandle.restype = DWORD
        api.WlanQueryInterface.argtypes = [c.c_void_p, c.POINTER(GUID), ENUM, c.c_void_p,
                                          c.POINTER(DWORD), c.POINTER(c.c_void_p), c.POINTER(ENUM)]
        api.WlanQueryInterface.restype = DWORD
        api.WlanFreeMemory.argtypes = [c.c_void_p]
        api.WlanFreeMemory.restype = None
        api.WlanCloseHandle.argtypes = [c.c_void_p, c.c_void_p]
        api.WlanCloseHandle.restype = DWORD
        self.handle = c.c_void_p()
        version = DWORD()
        code = api.WlanOpenHandle(2, None, c.byref(version), c.byref(self.handle))
        if code:
            if self.handle:
                api.WlanCloseHandle(self.handle, None)
                self.handle = c.c_void_p()
            raise api_error('WlanOpenHandle', code)
        if not self.handle:
            raise OSError('WlanOpenHandle returned no handle')

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            self.close()
        except OSError:
            if exc_type is None:
                raise

    def close(self):
        if self.handle:
            handle, self.handle = self.handle, c.c_void_p()
            code = self.api.WlanCloseHandle(handle, None)
            if code:
                raise api_error('WlanCloseHandle', code)

    def query(self, guid, opcode, result_type):
        if not self.handle:
            raise RuntimeError('Native Wifi handle is closed')
        identifier = GUID.from_string(guid)
        size, pointer, kind = DWORD(), c.c_void_p(), ENUM()
        try:
            code = self.api.WlanQueryInterface(self.handle, c.byref(identifier), opcode,
                                               None, c.byref(size), c.byref(pointer), c.byref(kind))
            if code:
                raise api_error('WlanQueryInterface', code)
            if not pointer or size.value < c.sizeof(result_type):
                raise ValueError('Truncated Native Wifi query response')
            # Copy before WlanFreeMemory; never retain borrowed native pointers.
            return result_type.from_buffer_copy(c.string_at(pointer, c.sizeof(result_type)))
        finally:
            if pointer:
                self.api.WlanFreeMemory(pointer)

    def read(self, guid):
        state = self.query(guid, 6, ENUM).value
        if state not in STATES:
            raise ValueError(f'Unknown WLAN interface state: {state}')
        result = {'state': STATES[state]}
        if state != 1:
            return result
        connection = self.query(guid, 7, Connection)
        # Do not combine state and connection details from different states.
        if connection.state != state:
            raise ValueError('WLAN connection changed during observation')
        association = connection.association
        if association.ssid.length > 32 or association.signal_quality > 100:
            raise ValueError('Invalid WLAN SSID length or signal quality')
        ssid = bytes(association.ssid.data[:association.ssid.length])
        result.update(ssid=ssid.decode('utf8', errors='replace'), ssid_hex=ssid.hex(),
                      bssid=':'.join(f'{value:02x}' for value in association.bssid),
                      signal=f'{association.signal_quality}%',
                      radio_type_code=association.phy_type)
        return result


def query_interface(guid):
    with NativeWifi() as client:
        return client.read(canonical_guid(guid))
