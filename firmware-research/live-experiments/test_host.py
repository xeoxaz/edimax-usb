"""Offline client guard tests. No USB device is opened."""
import unittest
import edimaxctl as e


class FakeUSB:
    def __init__(self, flag=0xfd, torn=False):
        self.flag, self.torn = flag, torn
        self.frame = bytes.fromhex('d5000000000000000000')
        self.writes = []
        self.read_count = 0

    def read(self, address, size):
        if address == 0x80:
            return bytes.fromhex('44000000')
        if address == 0x1af:
            return bytes([self.flag])
        if address == 0x1a0:
            self.read_count += 1
            if self.torn and self.read_count >= 3:
                return self.frame[:-1] + bytes([self.frame[-1] ^ 1])
            return self.frame
        raise AssertionError('unexpected read')

    def write(self, address, data):
        self.writes.append((address, data))
        if address == 0x1a0:
            self.frame = data
        elif address == 0x1af:
            request = self.frame
            response = bytearray(request)
            response[7] = 4
            response[-1] = e.checksum(response[:-1])
            self.frame = bytes(response)
            self.flag = 0xff


class TestHost(unittest.TestCase):
    def test_outside_allowlist_refused_before_usb(self):
        usb = object.__new__(e.USB)
        for addr, payload in [(0x1aa,b'1234'), (0x1af,b'\0'), (0x30,b'1')]:
            with self.assertRaises(ValueError): usb.write(addr,payload)
        for addr,size in [(0x1aa,4),(0x30,4),(0x1a0,11)]:
            with self.assertRaises(ValueError): usb.read(addr,size)

    def test_invalid_initial_flag_refuses_writes(self):
        usb = FakeUSB(0x00)
        with self.assertRaises(RuntimeError): e.Client(usb)
        self.assertEqual(usb.writes, [])

    def test_unknown_flag_between_transactions_refuses_writes(self):
        usb = FakeUSB()
        client = e.Client(usb)
        usb.flag = 0x22
        with self.assertRaises(RuntimeError): client.exchange(1)
        self.assertEqual(usb.writes, [])

    def test_torn_response_fails_without_retry(self):
        usb = FakeUSB(torn=True)
        client = e.Client(usb)
        with self.assertRaisesRegex(RuntimeError, 'Response changed'):
            client.exchange(1)
        self.assertEqual([x[0] for x in usb.writes], [0x1a0,0x1af])

    def test_valid_response(self):
        usb = FakeUSB()
        client = e.Client(usb)
        result = client.exchange(1)
        self.assertTrue(result['valid'])
        self.assertEqual([x[0] for x in usb.writes], [0x1a0,0x1af])

    def test_response_validation(self):
        frame = e.make_frame(12, 2, b'abcd')
        self.assertEqual(e.validate_response(frame,12,2)['data'], '61626364')
        for wrongseq, wrongop in [(13,2),(12,3)]:
            with self.assertRaises(RuntimeError): e.validate_response(frame,wrongseq,wrongop)
        with self.assertRaises(RuntimeError): e.validate_response(frame[:-1]+b'\0',12,2)

if __name__ == '__main__':
    unittest.main()
