"""Direct, read-only USB descriptor requests to the exact Edimax; no claim/reset/OUT.

Uses libusb control transfers, not cached sysfs descriptors. PIPE (-9) is retained
as evidence for unsupported requests. Does not infer descriptor writeability.
"""
import ctypes as c
import json
import sys
import time
from pathlib import Path


def capture():
    lib = c.CDLL('libusb-1.0.so.0')
    lib.libusb_init.argtypes = [c.POINTER(c.c_void_p)]
    lib.libusb_open_device_with_vid_pid.argtypes = [c.c_void_p,c.c_uint16,c.c_uint16]
    lib.libusb_open_device_with_vid_pid.restype = c.c_void_p
    lib.libusb_control_transfer.argtypes = [c.c_void_p,c.c_uint8,c.c_uint8,c.c_uint16,c.c_uint16,c.c_void_p,c.c_uint16,c.c_uint]
    lib.libusb_close.argtypes = [c.c_void_p]
    lib.libusb_exit.argtypes = [c.c_void_p]
    ctx = c.c_void_p()
    if not lib.libusb_init(c.byref(ctx)) == 0:
        raise AssertionError()
    handle=lib.libusb_open_device_with_vid_pid(ctx,0x7392,0x7811)
    if not handle:
        raise AssertionError('Expected adapter unavailable')
    result={'time':time.time(),'requests':[],'usb_out_requests':0}
    def read(name,rt,request,value,index,length):
        if not rt & 128:
            raise AssertionError()
        buf=(c.c_ubyte*length)()
        n=lib.libusb_control_transfer(handle,rt,request,value,index,buf,length,1000)
        data=bytes(buf[:max(0,n)])
        result['requests'].append({'name':name,'bmRequestType':rt,'bRequest':request,'wValue':value,'wIndex':index,'wLength':length,'result':n,'hex':data.hex()})
        return data
    try:
        device=read('device',0x80,6,0x0100,0,18)
        if not (len(device) == 18 and device[8:12] == bytes.fromhex('92731178')):
            raise AssertionError()
        head=read('configuration_header',0x80,6,0x0200,0,9)
        if not len(head) == 9:
            raise AssertionError()
        size = int.from_bytes(head[2:4], 'little')
        if not 9 <= size <= 4096:
            raise AssertionError()
        config=read('configuration',0x80,6,0x0200,0,size)
        if not len(config) == size:
            raise AssertionError()
        parts=[];offset=0
        while offset<len(config):
            length = config[offset]
            if not (length >= 2 and offset + length <= len(config)):
                raise AssertionError()
            part=config[offset:offset+length]
            parts.append({'type':part[1],'hex':part.hex()})
            offset+=length
        result['configuration_parts']=parts
        result['endpoints']=[{'address':int(p['hex'][4:6],16),'attributes':int(p['hex'][6:8],16),'max_packet':int.from_bytes(bytes.fromhex(p['hex'])[4:6],'little'),'interval':int(p['hex'][12:14],16)} for p in parts if p['type']==5]
        result['interfaces']=[{'number':d[2],'alternate':d[3],'class':d[5],'subclass':d[6],'protocol':d[7]} for p in parts if p['type']==4 for d in [bytes.fromhex(p['hex'])]]
        lang=read('languages',0x80,6,0x0300,0,255)
        language=int.from_bytes(lang[2:4],'little') if len(lang)>=4 else 0x409
        for idx in sorted(set(device[14:17])-{0}):read(f'string_{idx}',0x80,6,0x0300|idx,language,255)
        read('device_qualifier',0x80,6,0x0600,0,10)
        read('other_speed_configuration',0x80,6,0x0700,0,4096)
        read('get_configuration',0x80,8,0,0,1)
        read('get_interface',0x81,10,0,0,1)
        # GET_DESCRIPTOR(HID/report), IN only; no HID class requests or writes.
        read('hid_descriptor_interface0',0x81,6,0x2100,0,255)
        read('hid_report_interface0',0x81,6,0x2200,0,1024)
        read('firmware_status',0xc0,5,0x80,0,4)
        read('firmware_heartbeat',0xc0,5,0x1c4,0,2)
        return result
    finally:
        lib.libusb_close(handle);lib.libusb_exit(ctx)

if __name__=='__main__':
    out = Path(sys.argv[1])
    if not not out.exists():
        raise AssertionError()
    out.write_text(json.dumps(capture(),indent=2)+'\n')
