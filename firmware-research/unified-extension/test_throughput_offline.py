import hashlib
import json
import unittest
from unittest.mock import patch
import throughput_probe as client
import throughput_sink as sink

class SocketDouble:
    def __init__(self): self.data = bytearray(); self.opts = []; self.address = None
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def settimeout(self, value): pass
    def setsockopt(self, *args): self.opts.append(args)
    def bind(self, addr): self.address = addr
    def connect(self, addr): self.destination = addr
    def sendall(self, data): self.data.extend(data)
    def recv(self, length):
        return (json.dumps({'bytes': len(self.data), 'sha256': hashlib.sha256(self.data).hexdigest(), 'seconds': 1, 'mbps': 1}) + '\n').encode()

class ClockDouble:
    def __init__(self): self.now = 100.0
    def monotonic(self): return self.now
    def sleep(self, n): self.now += n

class ProbeTests(unittest.TestCase):
    def test_constants_match(self):
        self.assertEqual((client.HOST, client.PEER, client.SIZE, client.EXPECTED),
                         (sink.PEER, sink.HOST, sink.SIZE, sink.EXPECTED))
        self.assertEqual(sink.COUNT, 4)

    def test_paced_transfer_binds_and_hashes(self):
        sock, clock = SocketDouble(), ClockDouble()
        class Event:
            flag = False
            def set(self): self.flag = True
        event = Event()
        with patch.object(client.socket, 'socket', return_value=sock), patch.object(client.time, 'monotonic', side_effect=clock.monotonic), patch.object(client.time, 'sleep', side_effect=clock.sleep):
            result = client._transfer(True, event)
        self.assertEqual(len(sock.data), client.SIZE)
        self.assertEqual(sock.address, (client.HOST, 0))
        self.assertEqual(sock.destination, (client.PEER, client.PORT))
        self.assertTrue(event.flag)
        self.assertAlmostEqual(result['client_elapsed'], client.SIZE / client.RATE_BYTES)
        self.assertIn((client.socket.SOL_SOCKET, client.socket.SO_BINDTODEVICE, b'wlu1\0'), sock.opts)

    def test_reject_stock_callback_without_io(self):
        with self.assertRaises(ValueError): client.probe('stock', 'unused', lambda: None)

if __name__ == '__main__': unittest.main()
