"""Bounded experimental C2H mailbox client. Linux only; no generic register API.

Requires the matching dedicated-mailbox firmware. It disables stock C2H events.
Storage is four volatile mailbox payload registers, not general-purpose SRAM.
"""
import argparse
import ctypes as c
import fcntl
import functools
import json
import operator
from pathlib import Path
import secrets
import sys
import time

OPS = {'ping': 1, 'info': 2, 'write': 3, 'read': 4, 'clear': 5, 'run': 6}

def checksum(data):
    return functools.reduce(operator.xor, data, 0xa7)

def make_frame(seq, op, data=b'', length=None):
    if len(data) > 4:
        raise ValueError('Payload exceeds four bytes')
    frame = bytes([0xd5, seq]) + data.ljust(4, b'\0') + bytes([op, len(data) if length is None else length, 0])
    return frame + bytes([checksum(frame)])

def validate_response(frame, seq, op):
    if len(frame) != 10 or frame[0] != 0xd5 or checksum(frame) != 0:
        raise RuntimeError('Malformed response: magic, size, or integrity check failed')
    if frame[1] != seq or frame[6] != op or frame[7] != 4:
        raise RuntimeError('Response sequence, command, or length mismatch')
    return {'sequence': frame[1], 'operation': frame[6], 'status': frame[8], 'data': frame[2:6].hex()}

class USB:
    def __init__(self):
        self.lib = c.CDLL('libusb-1.0.so.0')
        self.lib.libusb_init.argtypes = [c.POINTER(c.c_void_p)]
        self.lib.libusb_open_device_with_vid_pid.argtypes = [c.c_void_p,c.c_uint16,c.c_uint16]
        self.lib.libusb_open_device_with_vid_pid.restype = c.c_void_p
        self.lib.libusb_control_transfer.argtypes = [c.c_void_p,c.c_uint8,c.c_uint8,c.c_uint16,c.c_uint16,c.c_void_p,c.c_uint16,c.c_uint]
        self.lib.libusb_close.argtypes = [c.c_void_p]
        self.lib.libusb_exit.argtypes = [c.c_void_p]
        self.ctx = c.c_void_p()
        if self.lib.libusb_init(c.byref(self.ctx)) != 0:
            raise RuntimeError('libusb initialization failed')
        self.handle = self.lib.libusb_open_device_with_vid_pid(self.ctx,0x7392,0x7811)
        if not self.handle:
            self.lib.libusb_exit(self.ctx)
            raise RuntimeError('7392:7811 unavailable; use the isolated WSL test environment')

    def read(self, address, size):
        if (address,size) not in {(0x80,4),(0x1a0,10),(0x1af,1)}:
            raise ValueError('Read outside protocol allowlist')
        buf = (c.c_ubyte * size)()
        rc = self.lib.libusb_control_transfer(self.handle,0xc0,5,address,0,buf,size,1000)
        if rc != size:
            raise RuntimeError(f'USB IN {address:#x}: {rc}, expected {size}')
        return bytes(buf)

    def write(self, address, data):
        if not ((address == 0x1a0 and len(data) == 10) or (address == 0x1af and data == b'\xfe')):
            raise ValueError('Write outside protocol allowlist')
        buf = (c.c_ubyte * len(data)).from_buffer_copy(data)
        rc = self.lib.libusb_control_transfer(self.handle,0x40,5,address,0,buf,len(data),1000)
        if rc != len(data):
            raise RuntimeError(f'USB OUT {address:#x}: {rc}, expected {len(data)}')

    def close(self):
        self.lib.libusb_close(self.handle)
        self.lib.libusb_exit(self.ctx)

class Client:
    def __init__(self, transport, log=None):
        self.usb, self.log = transport, log
        self.seq = secrets.randbelow(256)
        status = self.usb.read(0x80,4)
        if status[0] & 0x44 != 0x44:
            raise RuntimeError(f'Firmware checksum/readiness absent: {status.hex()}')
        flag = self.usb.read(0x1af,1)[0]
        frame = self.usb.read(0x1a0,10)
        if flag not in (0xfd,0xff) or frame[0] != 0xd5:
            raise RuntimeError(f'Custom mailbox not identified (flag={flag:#x}); no writes performed')
        if flag == 0xff and checksum(frame) != 0:
            raise RuntimeError('Existing response integrity failure; refusing overwrite')

    def exchange(self, op, data=b'', *, length=None, corrupt=False, expect_status=0):
        self.seq = (self.seq + 1) & 255
        frame = make_frame(self.seq,op,data,length)
        if corrupt:
            frame = frame[:-1] + bytes([frame[-1] ^ 1])
        flag = self.usb.read(0x1af,1)[0]
        if flag not in (0xfd,0xff):
            raise RuntimeError(f'Mailbox not host-owned: {flag:#x}')
        started = time.monotonic()
        self.usb.write(0x1a0,frame)
        self.usb.write(0x1af,b'\xfe')  # Publish only after the complete frame.
        deadline = started + 2
        while time.monotonic() < deadline:
            flag = self.usb.read(0x1af,1)[0]
            if flag == 0xff:
                break
            if flag != 0xfe:
                raise RuntimeError(f'Unexpected firmware ownership flag: {flag:#x}')
            time.sleep(.001)
        else:
            raise TimeoutError('No response; no automatic retry or mailbox reset attempted')
        response = self.usb.read(0x1a0,10)
        second = self.usb.read(0x1a0,10)
        flag_after = self.usb.read(0x1af,1)[0]
        record = {'time':time.time(),'duration_ms':(time.monotonic()-started)*1000,'request':frame.hex(),'response':response.hex(),'second_read':second.hex(),'flag_after':flag_after}
        try:
            if response != second or flag_after != 0xff:
                raise RuntimeError('Response changed while host owned it')
            record.update(validate_response(response,self.seq,op))
            if record['status'] != expect_status:
                raise RuntimeError(f'Firmware status {record["status"]}; expected {expect_status}')
            record['valid'] = True
        except Exception as exc:
            record['valid'] = False
            record['error'] = str(exc)
            raise
        finally:
            if self.log:
                self.log.write(json.dumps(record)+'\n'); self.log.flush()
        return record

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command',choices=OPS)
    ap.add_argument('payload',nargs='?')
    ap.add_argument('--log',type=Path)
    args = ap.parse_args()
    data = b''
    if args.command == 'write':
        data = bytes.fromhex(args.payload or '')
        if len(data) != 4: ap.error('write requires exactly four bytes, e.g. 01020304')
    elif args.command == 'run':
        if not args.payload: ap.error('run requires a four-byte program file')
        data = Path(args.payload).read_bytes()
        if len(data) != 4 or data[0] != 1:
            ap.error('Program must be four bytes: 01, left operand, right operand, ignored padding')
    elif args.payload is not None: ap.error('This command takes no payload')
    with open('/run/lock/edimax-experiment.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        usb = USB()
        log = args.log.open('a') if args.log else None
        try:
            client = Client(usb,log)
            info = client.exchange(OPS['info'])
            if info['data'] not in ('01045802','02045802'):
                raise RuntimeError(f'Unexpected firmware protocol identity: {info}')
            if args.command == 'run':
                if info['data'] != '02045802':
                    raise RuntimeError('This firmware does not support the bounded ADD8 interpreter')
                client.exchange(OPS['write'],data)
                result = client.exchange(OPS['run'])
                result['program'] = data.hex()
                result['result_u8'] = bytes.fromhex(result['data'])[0]
            else:
                result = info if args.command == 'info' else client.exchange(OPS[args.command],data)
            print(json.dumps(result))
        finally:
            if log: log.close()
            usb.close()

if __name__ == '__main__':
    try:
        main()
    except (OSError,RuntimeError,ValueError) as exc:
        print(f'edimaxctl: {exc}',file=sys.stderr)
        raise SystemExit(1)
