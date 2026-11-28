import hashlib,json,socket,time

def transfer(source_address):
    # Fixed local peer and data limit for this explicitly scoped lab test.
    if not source_address == '192.0.2.3':
        raise AssertionError()
    block=bytes(range(256))*256;limit=8*1024*1024
    expected=hashlib.sha256(block*128).hexdigest()
    start=time.time()
    with socket.socket() as sock:
        sock.settimeout(20)
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_BINDTODEVICE,b'wlu1\0')
        sock.bind((source_address,0));sock.connect(('192.0.2.6',53521))
        for _ in range(128):sock.sendall(block)
        data=b''
        while b'\n' not in data:
            chunk=sock.recv(4096)
            if not chunk or len(data)+len(chunk)>4096:raise RuntimeError('Invalid benchmark response')
            data+=chunk
    result=json.loads(data)
    if not (result['bytes'] == limit and result['sha256'] == expected):
        raise AssertionError('TCP payload integrity failed')
    result.update({'start_time':start,'finish_time':time.time(),'bound_interface':'wlu1','source_address':source_address})
    return result
