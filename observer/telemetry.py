"""Read-only OS collectors; no device handles or hardware commands."""
import ctypes as ct
from ctypes import wintypes
from datetime import datetime, timezone
import json, platform, re, subprocess, time
import threading
from wlan import canonical_guid, query_interface

def now(): return datetime.now(timezone.utc).isoformat()

def native_devices():
    cm = ct.WinDLL('cfgmgr32')
    size = wintypes.ULONG()
    prefix = 'USB\\VID_7392&PID_7811'
    flags = 1 | 0x100 # enumerator and present
    rc = cm.CM_Get_Device_ID_List_SizeW(ct.byref(size), prefix, flags)
    if rc: raise OSError(f'CM_Get_Device_ID_List_SizeW: {rc}')
    buf = ct.create_unicode_buffer(size.value)
    rc = cm.CM_Get_Device_ID_ListW(prefix, buf, size.value, flags)
    if rc: raise OSError(f'CM_Get_Device_ID_ListW: {rc}')
    ids = [x for x in buf[:].split('\0') if x]
    result = {'device_count':len(ids), 'device_ids':ids}
    if len(ids) == 1:
        dev = wintypes.ULONG(); status = wintypes.ULONG(); problem = wintypes.ULONG()
        rc = cm.CM_Locate_DevNodeW(ct.byref(dev), ids[0], 0)
        if rc == 0: rc = cm.CM_Get_DevNode_Status(ct.byref(status), ct.byref(problem), dev, 0)
        if rc == 0:
            result.update(pnp_status_bits=status.value, pnp_problem_code=problem.value)
            parent=wintypes.ULONG()
            if cm.CM_Get_Parent(ct.byref(parent),dev,0)==0:
                n=wintypes.ULONG()
                if cm.CM_Get_Device_ID_Size(ct.byref(n),parent,0)==0:
                    b=ct.create_unicode_buffer(n.value+1)
                    if cm.CM_Get_Device_IDW(parent,b,n.value+1,0)==0: result['parent_device_id']=b.value
    return result

def parse_wlan(text, name=None):
    blocks=[]; block={}
    for line in text.splitlines():
        if ':' not in line: continue
        key,value=(x.strip() for x in line.split(':',1))
        if key == 'Name' and block: blocks.append(block); block={}
        block[key]=value
    blocks.append(block)
    matches=[b for b in blocks if (b.get('Name') == name if name else b.get('Description') == '150Mbps Wireless 802.11bgn Nano USB Adapter')]
    if len(matches)!=1: return {}
    return {k.lower().replace(' ','_'):v for k,v in matches[0].items() if k in ('Name','Description','State','SSID','BSSID','Signal','Channel','Radio type','Radio status','Receive rate (Mbps)','Transmit rate (Mbps)')}

def run(command, timeout=12):
    p=subprocess.run(command,capture_output=True,text=True,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),check=True)
    return p.stdout

ADAPTER_MAPPING = r'''$ErrorActionPreference='Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$a=@(Get-CimInstance Win32_NetworkAdapter | Where-Object {$_.PNPDeviceID -match '^USB\\VID_7392&PID_7811(\\|&)'})
[pscustomobject]@{adapters=@($a | ForEach-Object {@{device_id=$_.PNPDeviceID; interface_guid=$_.GUID}})} | ConvertTo-Json -Depth 3 -Compress
'''
_mapping_lock = threading.Lock()
_mapping_generation = 0
_mapping_cache = None
MAPPING_TTL_S = 60.0


def invalidate_network_identity():
    """Cheap callback-safe invalidation; no OS query is performed here."""
    global _mapping_cache, _mapping_generation
    with _mapping_lock:
        _mapping_cache = None
        _mapping_generation += 1


def adapter_mapping():
    # Win32_NetworkAdapter exposes structured GUID and PNPDeviceID properties.
    # https://learn.microsoft.com/windows/win32/cimwin32prov/win32-networkadapter
    output = run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', ADAPTER_MAPPING], 12)
    rows = json.loads(output).get('adapters')
    if not isinstance(rows, list):
        raise ValueError('Adapter mapping returned no structured adapter list')
    return rows


def select_interface(device_id, rows):
    """Require exactly one matching PnP instance and one unambiguous GUID."""
    if not isinstance(device_id, str) or not device_id:
        raise ValueError('Missing target device identity')
    matches = [row for row in rows if isinstance(row, dict)
               and str(row.get('device_id', '')).casefold() == device_id.casefold()]
    if len(matches) != 1:
        raise ValueError('Target device interface mapping is absent or ambiguous')
    guid = canonical_guid(matches[0].get('interface_guid'))
    for row in rows:
        if row is matches[0] or not isinstance(row, dict):
            continue
        try:
            other = canonical_guid(row.get('interface_guid'))
        except (ValueError, AttributeError):
            continue
        if other == guid:
            raise ValueError('Interface GUID is shared by ambiguous device mappings')
    return guid


def mapped_interface(device_id):
    global _mapping_cache
    with _mapping_lock:
        cache, generation = _mapping_cache, _mapping_generation
    if cache and cache[0].casefold() == device_id.casefold() and time.monotonic() < cache[2]:
        return cache[1]
    guid = select_interface(device_id, adapter_mapping())
    with _mapping_lock:
        if generation != _mapping_generation:
            raise ValueError('Device identity changed during interface mapping')
        _mapping_cache = (device_id, guid, time.monotonic() + MAPPING_TTL_S)
    return guid


def network():
    """Fresh WLAN state for the exact present USB instance, never a name guess."""
    identity = {}
    try:
        devices = native_devices()
        ids = devices.get('device_ids', [])
        if devices.get('device_count') != 1 or len(ids) != 1:
            invalidate_network_identity()
            return {'network_validity':'device absent or ambiguous'}
        identity['device_id'] = ids[0]
        identity['interface_guid'] = mapped_interface(ids[0])
        with _mapping_lock:
            generation = _mapping_generation
        values = query_interface(identity['interface_guid'])
        # Reject a result collected across unplug/replacement or invalidation.
        after = native_devices()
        if after.get('device_count') != 1 or after.get('device_ids') != ids:
            raise ValueError('Device identity changed during WLAN observation')
        with _mapping_lock:
            if (_mapping_generation != generation or _mapping_cache is None
                    or _mapping_cache[:2] != (ids[0], identity['interface_guid'])):
                raise ValueError('Device mapping invalidated during WLAN observation')
        return {**values, **identity, 'network_validity':'valid'}
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        invalidate_network_identity()
        return {**identity, 'network_validity':f'WLAN unavailable: {exc}'}

INVENTORY = r'''$ErrorActionPreference='Stop'
$d=@(Get-CimInstance Win32_PnPSignedDriver | Where-Object {$_.DeviceID -match '^USB\\VID_7392&PID_7811(\\|&)'})
$p=@(Get-CimInstance Win32_PnPEntity | Where-Object {$_.PNPDeviceID -match '^USB\\VID_7392&PID_7811(\\|&)'})
[pscustomobject]@{hardware=@($p | ForEach-Object {@{id=$_.PNPDeviceID; hardware_ids=@($_.HardwareID); service=$_.Service}}); drivers=@($d | ForEach-Object {@{version=$_.DriverVersion; provider=$_.DriverProviderName; inf=$_.InfName; id=$_.DeviceID}}); os=[System.Environment]::OSVersion.VersionString} | ConvertTo-Json -Depth 4 -Compress
'''
def inventory(): return json.loads(run(['powershell.exe','-NoProfile','-NonInteractive','-Command',INVENTORY],20))

# Legacy collector preserved for comparison and callers.
SCRIPT = r'''$ErrorActionPreference = 'Stop'
$d = @(Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match '^USB\\VID_7392&PID_7811(\\|&)' })
$a = @(Get-NetAdapter -IncludeHidden | Where-Object { $_.InterfaceDescription -eq '150Mbps Wireless 802.11bgn Nano USB Adapter' })
[pscustomobject]@{devices=@($d | ForEach-Object { @{name=$_.FriendlyName; status=$_.Status; id=$_.InstanceId} }); adapters=@($a | ForEach-Object { @{name=$_.Name; status=$_.Status; description=$_.InterfaceDescription} })} | ConvertTo-Json -Depth 4 -Compress
'''
def collect():
    timestamp=now(); data=json.loads(run(['powershell.exe','-NoProfile','-NonInteractive','-Command',SCRIPT]))
    devices=data.get('devices') or []; adapters=data.get('adapters') or []
    adapter=adapters[0] if len(adapters)==1 and len(devices)==1 else None
    wlan=parse_wlan(run(['netsh','wlan','show','interfaces'],8),adapter['name']) if adapter else {}
    return {'timestamp':timestamp,'devices':devices,'adapter':adapter,'wlan':wlan}
