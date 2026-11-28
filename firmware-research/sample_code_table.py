"""Read only fixed status/diagnostic registers; classify indexed CODE telemetry."""
import argparse, ctypes as c, json, time
from pathlib import Path
from collections import Counter
ap=argparse.ArgumentParser(); ap.add_argument('metadata'); ap.add_argument('--samples',type=int,default=600); args=ap.parse_args()
meta=json.loads(Path(args.metadata).read_text()); pattern=bytes.fromhex(meta['pattern']); n=len(pattern)
if not (n in (16, 32) and args.samples == 600):
    raise AssertionError()
lib=c.CDLL('libusb-1.0.so.0'); lib.libusb_init.argtypes=[c.POINTER(c.c_void_p)]
lib.libusb_open_device_with_vid_pid.argtypes=[c.c_void_p,c.c_uint16,c.c_uint16]; lib.libusb_open_device_with_vid_pid.restype=c.c_void_p
lib.libusb_control_transfer.argtypes=[c.c_void_p,c.c_uint8,c.c_uint8,c.c_uint16,c.c_uint16,c.c_void_p,c.c_uint16,c.c_uint]
lib.libusb_close.argtypes=[c.c_void_p]; lib.libusb_exit.argtypes=[c.c_void_p]
ctx = c.c_void_p()
if not lib.libusb_init(c.byref(ctx)) == 0:
    raise AssertionError()
h = lib.libusb_open_device_with_vid_pid(ctx, 29586, 30737)
if not h:
    raise AssertionError()
def read(addr,size):
    if not (addr, size) in ((128, 4), (452, 2)):
        raise AssertionError()
    b=(c.c_ubyte*size)(); rc=lib.libusb_control_transfer(h,0xc0,5,addr,0,b,size,1000)
    if rc!=size: raise RuntimeError((addr,rc))
    return bytes(b)
try:
    status=read(0x80,4); print(json.dumps({'time':time.time(),'fw_status_hex':status.hex()}),flush=True)
    if not (status[0] & 4 and status[0] & 64):
        raise AssertionError()
    good=Counter(); invalid=Counter()
    for _ in range(args.samples):
        b=read(0x1c4,2); i=b[0]-0xa0
        valid=0<=i<n and b[1]==pattern[i]
        if valid: good[i]+=1
        else: invalid[b.hex()]+=1
        print(json.dumps({'time':time.time(),'raw':b.hex(),'index':i,'matches':valid}),flush=True)
        time.sleep(.007)
    print(json.dumps({'counts':dict(good),'invalid':dict(invalid),'coverage':len(good),'size':n}),flush=True)
    # Non-atomic registers/interrupt writers can produce invalid pairs.
    # Coverage is evidence; discarded pairs are retained, not concealed.
    if not (len(good) == n and min(good.values()) >= 3):
        raise AssertionError('Insufficient table coverage')
finally:
    lib.libusb_close(h); lib.libusb_exit(ctx)
