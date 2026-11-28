"""Bounded native H2C client and stock C2H event collector for this experiment.

The kernel helper owns H2C synchronization through rtl92c_fill_h2c_cmd.
Userspace owns C2H collection because the inspected rtl8192cu has no C2H
handler. Every event is recorded before its stock acknowledgement is sent.
No application SRAM or dynamic program storage is exposed by this profile.
"""
import ctypes as c
from contextlib import ExitStack
import fcntl
import functools
import json
from pathlib import Path
import queue
import secrets
import threading
import time

H2C=Path('/sys/kernel/debug/edimax_native_extension/h2c')

def xor(data):
    return functools.reduce(int.__xor__,data,0xa7)

class Transport:
    def __init__(self):
        self.lib=c.CDLL('libusb-1.0.so.0')
        self.lib.libusb_init.argtypes=[c.POINTER(c.c_void_p)]
        self.lib.libusb_open_device_with_vid_pid.argtypes=[c.c_void_p,c.c_uint16,c.c_uint16]
        self.lib.libusb_open_device_with_vid_pid.restype=c.c_void_p
        self.lib.libusb_control_transfer.argtypes=[c.c_void_p,c.c_uint8,c.c_uint8,c.c_uint16,c.c_uint16,c.c_void_p,c.c_uint16,c.c_uint]
        self.lib.libusb_close.argtypes=[c.c_void_p]
        self.lib.libusb_exit.argtypes=[c.c_void_p]
        self.context=c.c_void_p()
        self.handle=None
        self._initialized=False
        if self.lib.libusb_init(c.byref(self.context)): raise RuntimeError('libusb initialization failed')
        self._initialized=True
        try:
            self.handle=self.lib.libusb_open_device_with_vid_pid(self.context,0x7392,0x7811)
            if not self.handle: raise RuntimeError('Edimax 7392:7811 unavailable')
        except BaseException:
            self.close()
            raise
    def read(self,addr,size):
        if not ((addr,size) in ((0x80,4),(0x1af,1),(0x1c4,2)) or addr==0x1a0 and 2<=size<=15):
            raise ValueError('Read outside bounded status/event interface')
        buf=(c.c_uint8*size)()
        n=self.lib.libusb_control_transfer(self.handle,0xc0,5,addr,0,buf,size,1000)
        if n!=size: raise RuntimeError(f'USB read {addr:#x}: {n}/{size}')
        return bytes(buf)
    def acknowledge(self):
        # Only the documented HOST_CLOSE event acknowledgement, never a payload write.
        buf=(c.c_uint8*1)(0)
        n=self.lib.libusb_control_transfer(self.handle,0x40,5,0x1af,0,buf,1,1000)
        if n!=1: raise RuntimeError(f'C2H acknowledgement failed: {n}')
    def close(self):
        try:
            if self.handle:
                handle,self.handle=self.handle,None
                self.lib.libusb_close(handle)
        finally:
            if self._initialized:
                self._initialized=False
                self.lib.libusb_exit(self.context)

class NativeClient:
    def __init__(self,folder):
        self.folder=Path(folder); self.folder.mkdir(parents=True,exist_ok=True)
        self._resources=ExitStack()
        self._closed=False
        self.thread=None
        self.stop=threading.Event(); self.error=None
        try:
            self.lock=self._resources.enter_context(open('/run/lock/edimax-native.lock','w'))
            fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.usb=Transport()
            self._resources.callback(self.usb.close)
            status=self.usb.read(0x80,4)
            if status[0]&0x44!=0x44: raise RuntimeError('Firmware not checksum/init ready')
            self.events=self._resources.enter_context((self.folder/'events.jsonl').open('x'))
            self.transactions=self._resources.enter_context((self.folder/'transactions.jsonl').open('x'))
            self.received=queue.Queue(maxsize=32)
            self.nonce=secrets.randbelow(256)
            self.last_sequence=None; self.native_count=0;self.custom_count=0
            self.sequence_gaps=[]
            self.thread=threading.Thread(target=self._pump,name='stock-c2h-collector',daemon=True)
            self.thread.start()
        except BaseException:
            # A started collector must finish before its USB handle or logs close.
            self.close()
            raise
    def _pump(self):
        try:
            while not self.stop.is_set():
                flag=self.usb.read(0x1af,1)[0]
                if flag==0: self.stop.wait(.002); continue
                if flag!=255: raise RuntimeError(f'Non-native C2H ownership flag {flag:#x}')
                header=self.usb.read(0x1a0,2)
                size=2+(header[0]>>4)
                if size>15: raise RuntimeError(f'C2H length exceeds register payload bounds: {size}')
                frame=self.usb.read(0x1a0,size)
                second=self.usb.read(0x1a0,size)
                if frame[:2]!=header or second!=frame or self.usb.read(0x1af,1)!=b'\xff':
                    raise RuntimeError('Native C2H frame changed before acknowledgement')
                event_id=frame[0]&15; sequence=frame[1]
                custom=event_id==15 and size==6 and frame[2] in (0xd5,0xd6,0xd7)
                if custom and xor(frame[2:])!=0: raise RuntimeError('Custom C2H payload integrity failure')
                record={'time':time.time(),'monotonic_ns':time.monotonic_ns(),'frame':frame.hex(),
                        'second_read':second.hex(),'event_id':event_id,'sequence':sequence,'custom':custom}
                if self.last_sequence is not None and sequence!=(self.last_sequence+1)&255:
                    self.sequence_gaps.append({'previous':self.last_sequence,'current':sequence})
                    record['sequence_gap']=True
                self.last_sequence=sequence
                # Preserve every native event, including unrecognized IDs, before ACK.
                self.events.write(json.dumps(record)+'\n');self.events.flush()
                if custom and self.received.full(): raise RuntimeError('Custom response queue full; refusing silent drop')
                self.usb.acknowledge()
                if custom: self.custom_count+=1;self.received.put_nowait(record)
                else: self.native_count+=1
        except Exception as exc:
            self.error=exc;self.stop.set()
    def command(self,op,a=0,b=0,*,bad_crc=False,expected_marker=0xd5):
        if self._closed: raise RuntimeError('Native client is closed')
        if not all(isinstance(x,int) and 0<=x<=255 for x in (op,a,b)): raise ValueError('Byte operand out of bounds')
        if self.error: raise self.error
        if not self.received.empty(): raise RuntimeError('Unconsumed custom event before command')
        self.nonce=(self.nonce+1)&255
        payload=bytes([op,self.nonce,a,b]);payload+=bytes([xor(payload)^(1 if bad_crc else 0)])
        started=time.monotonic()
        with H2C.open('wb',buffering=0) as h2c:
            if h2c.write(payload)!=5: raise RuntimeError('Incomplete native H2C submission')
        deadline=started+2
        while True:
            if self.error: raise self.error
            remaining=deadline-time.monotonic()
            if remaining<=0: raise TimeoutError('No custom response; native sender may have declined a busy mailbox')
            try: event=self.received.get(timeout=min(.05,remaining));break
            except queue.Empty: pass
        response=bytes.fromhex(event['frame'])
        if response[3]!=self.nonce or response[2]!=expected_marker:
            raise RuntimeError(f'Unexpected nonce/status: {response.hex()}')
        record={'time':time.time(),'request':payload.hex(),'response':response.hex(),
                'duration_ms':(time.monotonic()-started)*1000,'event_sequence':event['sequence']}
        self.transactions.write(json.dumps(record)+'\n');self.transactions.flush()
        return response[4]
    def close(self):
        if self._closed: return
        self.stop.set()
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=3)
            if self.thread.is_alive(): raise RuntimeError('C2H collector did not stop; resources retained')
        try:
            self._resources.close()
        finally:
            self._closed=True
        if self.error: raise self.error
