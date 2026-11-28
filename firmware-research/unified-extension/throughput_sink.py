"""Fixed local lab sink; run only under the scoped Windows launcher."""
import argparse
import hashlib
import json
import socket
import time
from pathlib import Path

HOST, PEER, PORT = '192.0.2.6', '192.0.2.3', 53521
SIZE, COUNT, LIFETIME = 2 * 1024 * 1024, 4, 600
BLOCK = bytes(range(256)) * 256
EXPECTED = hashlib.sha256(BLOCK * (SIZE // len(BLOCK))).hexdigest()

def main(out):
    out = Path(out)
    deadline = time.monotonic() + LIFETIME
    with (out / 'server-transfers.jsonl').open('x', encoding='utf8') as log, socket.socket() as server:
        server.bind((HOST, PORT))
        server.listen(1)
        server.settimeout(1)
        (out / 'server-ready.json').write_text(json.dumps({'host': HOST, 'peer': PEER, 'port': PORT, 'count': COUNT, 'bytes': SIZE, 'sha256': EXPECTED}))
        completed = 0
        while completed < COUNT and time.monotonic() < deadline:
            try:
                conn, peer = server.accept()
            except socket.timeout:
                continue
            with conn:
                if peer[0] != PEER:
                    continue
                digest, received, start = hashlib.sha256(), 0, time.monotonic()
                try:
                    while received < SIZE:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError('server lifetime expired')
                        conn.settimeout(min(15, remaining))
                        data = conn.recv(min(65536, SIZE - received))
                        if not data:
                            raise RuntimeError('incomplete transfer')
                        digest.update(data)
                        received += len(data)
                    elapsed = time.monotonic() - start
                    result = {'bytes': received, 'sha256': digest.hexdigest(), 'seconds': elapsed, 'mbps': received * 8 / elapsed / 1e6}
                    if result['sha256'] != EXPECTED:
                        raise ValueError('payload checksum mismatch')
                    conn.sendall((json.dumps(result) + '\n').encode())
                    log.write(json.dumps(result) + '\n')
                    log.flush()
                    completed += 1
                except (OSError, RuntimeError, ValueError) as exc:
                    log.write(json.dumps({'error': str(exc), 'bytes': received}) + '\n')
                    log.flush()
                    raise
        if completed != COUNT:
            raise TimeoutError(f'completed {completed} of {COUNT} transfers')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    main(parser.parse_args().out)
