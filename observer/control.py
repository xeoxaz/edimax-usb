"""Explicit Windows Wi-Fi commands for the project's Edimax USB adapter."""
import argparse
import ctypes as c
import getpass
import json
import math
import subprocess
import sys
import time
from xml.sax.saxutils import escape

from telemetry import native_devices, select_interface
from wlan import DWORD, ENUM, GUID, SSID, NativeWifi, api_error, query_interface


MAPPING = r'''$ErrorActionPreference='Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$a=@(Get-CimInstance Win32_NetworkAdapter | Where-Object {$_.PNPDeviceID -match '^USB\\VID_7392&PID_7811(\\|&)'})
[pscustomobject]@{adapters=@($a | ForEach-Object {@{device_id=$_.PNPDeviceID; interface_guid=$_.GUID; name=$_.NetConnectionID}})} | ConvertTo-Json -Depth 3 -Compress
'''


def resolve_target():
    devices = native_devices()
    ids = devices.get('device_ids', [])
    if devices.get('device_count') != 1 or len(ids) != 1:
        raise ValueError('Connect exactly one Edimax USB adapter (7392:7811).')
    result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', MAPPING],
                            capture_output=True, encoding='utf-8', errors='replace', timeout=15, check=True)
    rows = json.loads(result.stdout)['adapters']
    guid = select_interface(ids[0], rows)
    row = next(row for row in rows if row['device_id'].casefold() == ids[0].casefold())
    if not isinstance(row.get('name'), str) or not row['name']:
        raise ValueError('The USB adapter has no Windows network interface name.')
    return {'device_id': ids[0], 'guid': guid, 'name': row['name']}


def verify_target(target):
    current = resolve_target()
    if current != target:
        raise ValueError('USB adapter identity changed; retry the command.')


def validate_ssid(ssid):
    raw = ssid.encode('utf-8')
    if not 1 <= len(raw) <= 32 or any(ord(ch) < 32 for ch in ssid):
        raise ValueError('SSID must contain 1–32 UTF-8 bytes and no control characters.')
    return raw


def profile_xml(ssid, password=None, hidden=False):
    raw = validate_ssid(ssid)
    security = '<authentication>open</authentication><encryption>none</encryption><useOneX>false</useOneX>'
    key = ''
    if password is not None:
        if not 8 <= len(password) <= 63 or any(not 32 <= ord(ch) <= 126 for ch in password):
            raise ValueError('WPA2 passphrase must be 8–63 printable ASCII characters.')
        security = '<authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX>'
        key = ('<sharedKey><keyType>passPhrase</keyType><protected>false</protected>'
               f'<keyMaterial>{escape(password)}</keyMaterial></sharedKey>')
    return (f'<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">'
            f'<name>Dongle temporary connection</name><SSIDConfig><SSID><hex>{raw.hex()}</hex>'
            f'<name>{escape(ssid)}</name></SSID><nonBroadcast>{str(hidden).lower()}</nonBroadcast>'
            '</SSIDConfig><connectionType>ESS</connectionType><connectionMode>manual</connectionMode>'
            f'<MSM><security><authEncryption>{security}</authEncryption>{key}</security></MSM></WLANProfile>')


class ConnectionParameters(c.Structure):
    # https://learn.microsoft.com/windows/win32/api/wlanapi/ns-wlanapi-wlan_connection_parameters
    _fields_ = [('mode', ENUM), ('profile', c.c_wchar_p), ('ssid', c.POINTER(SSID)),
                ('bssids', c.c_void_p), ('bss_type', ENUM), ('flags', DWORD)]


class WifiControl(NativeWifi):
    def connect(self, guid, ssid, profile=None, xml=None):
        raw = validate_ssid(ssid)
        identifier = GUID.from_string(guid)
        network = SSID()
        network.length = len(raw)
        network.data[:len(raw)] = raw
        params = ConnectionParameters(1 if xml else 0, xml or profile or ssid,
                                      c.pointer(network), None, 1, 0)
        fn = self.api.WlanConnect
        fn.argtypes = [c.c_void_p, c.POINTER(GUID), c.POINTER(ConnectionParameters), c.c_void_p]
        fn.restype = DWORD
        code = fn(self.handle, c.byref(identifier), c.byref(params), None)
        if code:
            raise api_error('WlanConnect', code)

    def disconnect(self, guid):
        identifier = GUID.from_string(guid)
        fn = self.api.WlanDisconnect
        fn.argtypes = [c.c_void_p, c.POINTER(GUID), c.c_void_p]
        fn.restype = DWORD
        code = fn(self.handle, c.byref(identifier), None)
        if code:
            raise api_error('WlanDisconnect', code)

    def scan(self, guid):
        identifier = GUID.from_string(guid)
        fn = self.api.WlanScan
        fn.argtypes = [c.c_void_p, c.POINTER(GUID), c.c_void_p, c.c_void_p, c.c_void_p]
        fn.restype = DWORD
        code = fn(self.handle, c.byref(identifier), None, None, None)
        if code:
            raise api_error('WlanScan', code)


def wait_for(target, ssid=None, timeout=30):
    expected = validate_ssid(ssid).hex() if ssid is not None else None
    deadline = time.monotonic() + timeout
    while True:
        values = query_interface(target['guid'])
        done = (values.get('state') == 'disconnected' if ssid is None else
                values.get('state') == 'connected' and values.get('ssid_hex') == expected)
        if done:
            verify_target(target)
            return values
        if time.monotonic() >= deadline:
            raise TimeoutError('Requested state was not confirmed before timeout; check status. '
                               'Windows may still be processing the request.')
        time.sleep(.5)


def positive_timeout(value):
    value = float(value)
    if not math.isfinite(value) or not 1 <= value <= 300:
        raise argparse.ArgumentTypeError('timeout must be between 1 and 300 seconds')
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('status', help='show the USB adapter and current Wi-Fi state')
    commands.add_parser('scan', help='request a scan and show Windows network results')
    commands.add_parser('profiles', help='list saved profiles for this adapter')
    connect = commands.add_parser('connect', help='connect to an SSID and verify association')
    connect.add_argument('ssid')
    mode = connect.add_mutually_exclusive_group()
    mode.add_argument('--profile', help='saved Windows profile name (default: SSID)')
    mode.add_argument('--ask-password', action='store_true', help='prompt for a WPA2 password; use a temporary profile')
    mode.add_argument('--open', action='store_true', help='use a temporary profile for an open network')
    connect.add_argument('--hidden', action='store_true', help='hidden SSID (temporary profiles only)')
    connect.add_argument('--timeout', type=positive_timeout, default=30)
    disconnect = commands.add_parser('disconnect', help='disconnect this adapter and verify')
    disconnect.add_argument('--timeout', type=positive_timeout, default=15)
    args = parser.parse_args(argv)
    try:
        if sys.platform != 'win32':
            raise OSError('This CLI requires Windows and the Edimax USB adapter.')
        xml = None
        if args.command == 'connect':
            validate_ssid(args.ssid)
            if args.hidden and not (args.ask_password or args.open):
                raise ValueError('--hidden requires --ask-password or --open; saved profiles supply their own settings.')
            if args.ask_password:
                if not sys.stdin.isatty():
                    raise ValueError('Password entry requires an interactive terminal.')
                xml = profile_xml(args.ssid, getpass.getpass('Wi-Fi password: '), args.hidden)
            elif args.open:
                xml = profile_xml(args.ssid, hidden=args.hidden)
        target = resolve_target()
        if args.command == 'status':
            values = query_interface(target['guid'])
            verify_target(target)
            print(json.dumps({'adapter': target['name'], **values}, indent=2, ensure_ascii=False))
        elif args.command in ('scan', 'profiles'):
            if args.command == 'scan':
                with WifiControl() as client:
                    client.scan(target['guid'])
                time.sleep(4)
                verify_target(target)
                print('Windows scan results (scan completion is asynchronous):', flush=True)
            command = ['netsh', 'wlan', 'show', 'networks' if args.command == 'scan' else 'profiles',
                       'interface=' + target['name']]
            if args.command == 'scan':
                command.append('mode=bssid')
            result = subprocess.run(command, timeout=15)
            if result.returncode:
                raise OSError('Windows could not display the requested WLAN information.')
        else:
            verify_target(target)
            with WifiControl() as client:
                if args.command == 'connect':
                    client.connect(target['guid'], args.ssid, args.profile, xml)
                else:
                    client.disconnect(target['guid'])
                values = wait_for(target, args.ssid if args.command == 'connect' else None, args.timeout)
            print(json.dumps({'adapter': target['name'], **values}, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print('Cancelled. Check status if a connection request was already sent.', file=sys.stderr)
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
