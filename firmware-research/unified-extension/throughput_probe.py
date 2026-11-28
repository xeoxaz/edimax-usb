"""Opt-in scoped probe; importing this module performs no I/O or network access."""
import concurrent.futures
import hashlib
import ipaddress
import json
import shlex
import signal
import socket
import subprocess
import time
from pathlib import Path

HOST, PEER, PORT = '192.0.2.3', '192.0.2.6', 53521
SIZE = 2 * 1024 * 1024
BLOCK = bytes(range(256)) * 256
EXPECTED = hashlib.sha256(BLOCK * (SIZE // len(BLOCK))).hexdigest()
RATE_BYTES = 250000  # 2 megabits per second, payload only
MAX_SECONDS, MAX_CALLBACKS = 45, 200

def _diagnostics(out, phase):
    for name, args in [('station', ['iw', 'dev', 'wlu1', 'station', 'dump']),
                       ('link', ['ip', '-s', 'link', 'show', 'dev', 'wlu1']),
                       ('neighbors', ['ip', '-j', 'neigh', 'show', 'dev', 'wlu1']),
                       ('route', ['ip', '-j', 'route', 'get', PEER, 'from', HOST, 'oif', 'wlu1']),
                       ('tcp', ['ss', '-tin', 'src', HOST])]:
        try:
            r = subprocess.run(args, capture_output=True, text=True, timeout=5)
            text = f'exit={r.returncode}\n{r.stdout}{r.stderr}'
        except (OSError, subprocess.TimeoutExpired) as exc:
            text = f'error={exc}\n'
        (out / f'{phase}-{name}.txt').write_text(text, encoding='utf8')

def _gateway():
    r = subprocess.run(['dhcpcd', '-4', '-U', 'wlu1'], capture_output=True, text=True, timeout=5, check=True)
    for line in r.stdout.splitlines():
        if line.startswith('routers='):
            values = shlex.split(line.split('=', 1)[1])
            if values:
                return str(ipaddress.IPv4Address(values[0].split()[0]))
    raise RuntimeError('No DHCP router for wlu1')

def _transfer(paced, started):
    begin = time.monotonic()
    wall = time.time()
    sent = 0
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(15)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, b'wlu1\0')
        sock.bind((HOST, 0))
        sock.connect((PEER, PORT))
        started.set()
        for _ in range(SIZE // len(BLOCK)):
            if time.monotonic() - begin > MAX_SECONDS:
                raise TimeoutError('transfer deadline exceeded')
            if paced:
                delay = begin + (sent + len(BLOCK)) / RATE_BYTES - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
            sock.sendall(BLOCK)
            sent += len(BLOCK)
        response = b''
        while b'\n' not in response:
            if time.monotonic() - begin > MAX_SECONDS:
                raise TimeoutError('receiver response deadline exceeded')
            part = sock.recv(4096)
            if not part or len(response) + len(part) > 4096:
                raise RuntimeError('invalid receiver response')
            response += part
    result = json.loads(response)
    if result.get('bytes') != SIZE or result.get('sha256') != EXPECTED:
        raise RuntimeError('receiver payload verification failed')
    result.update({'client_started': wall, 'client_elapsed': time.monotonic() - begin,
                   'source': HOST, 'interface': 'wlu1', 'peer': PEER, 'paced': paced})
    return result

def probe(profile, out, callback=None):
    """Two sequential uploads; optional no-argument callback runs serially in caller.

    The callback must itself have a finite timeout. It is invoked at most 200 times
    per condition while the transfer is active, no faster than once per 0.1 seconds.
    A callback exception aborts the condition after the bounded socket operation exits.
    """
    import threading
    if profile not in ('stock', 'unified'):
        raise ValueError('profile must be stock or unified')
    if profile == 'stock' and callback is not None:
        raise ValueError('stock condition cannot send custom commands')
    root = Path(out) / profile
    root.mkdir(parents=True, exist_ok=False)
    gateway = _gateway()
    results = []
    for paced in (False, True):
        cond = root / ('paced' if paced else 'burst')
        cond.mkdir()
        _diagnostics(cond, 'before')
        ping = subprocess.Popen(['ping', '-n', '-I', 'wlu1', '-i', '0.2', '-W', '2', '-w', '45', gateway], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        calls = 0
        started = threading.Event()
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(_transfer, paced, started)
                while not future.done():
                    if callback is not None and started.is_set() and calls < MAX_CALLBACKS:
                        callback()
                        calls += 1
                    time.sleep(0.1)
                result = future.result()
        except Exception as exc:
            (cond / 'error.json').write_text(json.dumps({'error': str(exc), 'type': type(exc).__name__, 'callback_count': calls}, indent=2), encoding='utf8')
            raise
        finally:
            if ping.poll() is None:
                ping.send_signal(signal.SIGINT)
            try:
                ping_text, _ = ping.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                ping.kill()
                ping_text, _ = ping.communicate()
            (cond / 'ping.txt').write_text(ping_text, encoding='utf8')
            _diagnostics(cond, 'after')
        result['callback_count'] = calls
        result['gateway'] = gateway
        result['ping_exit'] = ping.returncode
        (cond / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf8')
        results.append(result)
    return results
