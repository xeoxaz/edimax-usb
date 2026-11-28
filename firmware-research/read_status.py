"""Read-only RTL8188CU status sampler; no interface claim or USB OUT requests."""
import ctypes as c
import json
import time
from collections import Counter

lib = c.CDLL('libusb-1.0.so.0')
lib.libusb_init.argtypes = [c.POINTER(c.c_void_p)]
lib.libusb_open_device_with_vid_pid.argtypes = [c.c_void_p, c.c_uint16, c.c_uint16]
lib.libusb_open_device_with_vid_pid.restype = c.c_void_p
lib.libusb_control_transfer.argtypes = [c.c_void_p,c.c_uint8,c.c_uint8,c.c_uint16,c.c_uint16,c.c_void_p,c.c_uint16,c.c_uint]
lib.libusb_close.argtypes = [c.c_void_p]
lib.libusb_exit.argtypes = [c.c_void_p]
ctx=c.c_void_p()
if not lib.libusb_init(c.byref(ctx)) == 0:
    raise AssertionError()
handle=lib.libusb_open_device_with_vid_pid(ctx,0x7392,0x7811)
if not handle:
    raise AssertionError('Expected adapter not accessible')
def read(addr, size):
    if not (addr, size) in [(128, 4), (452, 2)]:
        raise AssertionError()
    buf=(c.c_ubyte*size)()
    rc=lib.libusb_control_transfer(handle,0xc0,0x05,addr,0,buf,size,1000)
    if rc != size: raise RuntimeError(f'read {addr:#x}: {rc}')
    return bytes(buf)
try:
    status=read(0x80,4)
    print(json.dumps({'fw_status_hex':status.hex(),'checksum_bit':bool(status[0]&4),'init_ready_bit':bool(status[0]&64)}),flush=True)
    counts=Counter()
    for _ in range(250):
        value=read(0x1c4,2).hex(); counts[value]+=1
        print(json.dumps({'time':time.time(),'diagnostic_hex':value}),flush=True)
        time.sleep(.02)
    print(json.dumps({'counts':dict(counts)}))
finally:
    lib.libusb_close(handle); lib.libusb_exit(ctx)
