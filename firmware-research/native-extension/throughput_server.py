"""Temporary fixed-size TCP sink: one whitelisted peer, two transfers, no commands."""
import argparse,hashlib,json,socket,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--host',required=True);p.add_argument('--peer',required=True);p.add_argument('--out',required=True);a=p.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
limit=8*1024*1024;deadline=time.monotonic()+160
with socket.socket() as server, (out/'server-transfers.jsonl').open('x') as log:
    server.bind((a.host,53521));server.listen(2);server.settimeout(2)
    (out/'server-ready.json').write_text(json.dumps({'host':a.host,'port':53521,'peer':a.peer,'bytes_per_transfer':limit}))
    completed=0
    while completed<2 and time.monotonic()<deadline:
        try:conn,peer=server.accept()
        except socket.timeout:continue
        with conn:
            if peer[0]!=a.peer:continue
            conn.settimeout(15);digest=hashlib.sha256();received=0;start=time.monotonic()
            try:
                while received<limit:
                    data=conn.recv(min(65536,limit-received))
                    if not data:raise RuntimeError('Incomplete transfer')
                    digest.update(data);received+=len(data)
                elapsed=time.monotonic()-start
                result={'bytes':received,'sha256':digest.hexdigest(),'seconds':elapsed,'mbps':received*8/elapsed/1e6}
                conn.sendall((json.dumps(result)+'\n').encode())
                log.write(json.dumps(result)+'\n');log.flush();completed+=1
            except (OSError,RuntimeError) as exc:
                log.write(json.dumps({'error':str(exc),'bytes':received})+'\n');log.flush()
    if completed!=2:raise SystemExit('Timed out before completing the two bounded transfers')
