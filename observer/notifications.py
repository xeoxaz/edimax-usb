"""Read-only Windows PnP and WLAN notifications. Callbacks only signal workers."""
import ctypes as c
from ctypes import wintypes as w
import uuid

class Filter(c.Structure):
    _fields_=[('size',w.DWORD),('flags',w.DWORD),('kind',w.DWORD),('reserved',w.DWORD),('instance',w.WCHAR*200)]
class WlanData(c.Structure):
    _fields_=[('source',w.DWORD),('code',w.DWORD),('guid',c.c_ubyte*16),('length',w.DWORD),('data',c.c_void_p)]
CM_CALLBACK=c.WINFUNCTYPE(w.DWORD,c.c_void_p,c.c_void_p,w.DWORD,c.c_void_p,w.DWORD)
WLAN_CALLBACK=c.WINFUNCTYPE(None,c.POINTER(WlanData),c.c_void_p)

class Notifications:
    def __init__(self,signal):
        self.signal=signal; self.cm=c.WinDLL('cfgmgr32'); self.wlan=c.WinDLL('wlanapi'); self.device_handle=c.c_void_p(); self.wlan_handle=c.c_void_p(); self.status={}
        self.cm.CM_Register_Notification.argtypes=[c.POINTER(Filter),c.c_void_p,CM_CALLBACK,c.POINTER(c.c_void_p)]
        self.cm.CM_Unregister_Notification.argtypes=[c.c_void_p]
        self.wlan.WlanOpenHandle.argtypes=[w.DWORD,c.c_void_p,c.POINTER(w.DWORD),c.POINTER(c.c_void_p)]
        self.wlan.WlanRegisterNotification.argtypes=[c.c_void_p,w.DWORD,w.BOOL,WLAN_CALLBACK,c.c_void_p,c.c_void_p,c.POINTER(w.DWORD)]
        self.wlan.WlanCloseHandle.argtypes=[c.c_void_p,c.c_void_p]
        self.cm_cb=CM_CALLBACK(self._device); self.wlan_cb=WLAN_CALLBACK(self._network)
    def start(self):
        f=Filter();f.size=c.sizeof(f);f.flags=2;f.kind=2
        rc=self.cm.CM_Register_Notification(c.byref(f),None,self.cm_cb,c.byref(self.device_handle))
        self.status['device']='registered' if rc==0 else f'error {rc}'
        ver=w.DWORD(); rc=self.wlan.WlanOpenHandle(2,None,c.byref(ver),c.byref(self.wlan_handle))
        if rc==0:
            previous=w.DWORD();rc=self.wlan.WlanRegisterNotification(self.wlan_handle,8,True,self.wlan_cb,None,None,c.byref(previous))
        self.status['network']='registered' if rc==0 else f'error {rc}'
        return dict(self.status)
    def _device(self,handle,context,action,data,size):
        try:
            if data and size>=10 and action in (7,8,9):
                # CM_NOTIFY_EVENT_DATA device-instance string starts after two DWORDs.
                length=(size-8)//2
                ident=c.wstring_at(data+8,length).split('\0',1)[0]
                if ident.upper().startswith('USB\\VID_7392&PID_7811\\'):
                    self.signal('device',f'PnP instance notification {action}', ident)
        except Exception: pass
        return 0
    def _network(self,data,context):
        try:
            # Parent scopes this identity to the mapped device; callbacks do no queries.
            if data and data.contents.source & 8 and data.contents.code in (10,11,13,14,21):
                identity=str(uuid.UUID(bytes_le=bytes(data.contents.guid)))
                self.signal('network',f'WLAN notification {data.contents.code}',identity)
        except Exception: pass
    def close(self):
        if self.device_handle: self.cm.CM_Unregister_Notification(self.device_handle); self.device_handle=c.c_void_p()
        if self.wlan_handle: self.wlan.WlanCloseHandle(self.wlan_handle,None); self.wlan_handle=c.c_void_p()
