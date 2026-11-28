"""Validate or run a bounded host-backed program session.

The program and 16-byte state live on the host; no adapter SRAM is allocated.
No firmware, network configuration, or arbitrary device memory is modified.
"""
import argparse
import io
import json
import re
import sys
from pathlib import Path
from programs import ProgramSession

MAX_INPUT=8192
MAX_ACTIONS=32

def _object(pairs):
    out={}
    for key,value in pairs:
        if key in out: raise ValueError(f'duplicate JSON key: {key}')
        out[key]=value
    return out

def validate_bytes(raw):
    if len(raw)>MAX_INPUT: raise ValueError('session exceeds 8192 bytes')
    try: obj=json.loads(raw.decode('utf-8'),object_pairs_hook=_object)
    except (UnicodeDecodeError,json.JSONDecodeError) as exc: raise ValueError('invalid UTF-8 JSON') from exc
    if not isinstance(obj,dict) or set(obj)!={'actions'}: raise ValueError('root must contain only actions')
    actions=obj['actions']
    if not isinstance(actions,list) or not 1<=len(actions)<=MAX_ACTIONS: raise ValueError('actions must contain 1..32 entries')
    validator=ProgramSession(None,io.StringIO()); normalized=[]; uploaded=False
    for action in actions:
        if not isinstance(action,dict) or not isinstance(action.get('action'),str): raise ValueError('each action must be an object with an action name')
        kind=action['action']
        if kind=='upload':
            if set(action)!={'action','version','hex'} or type(action['version']) is not int or action['version'] not in (1,2): raise ValueError('upload requires version 1 or 2 and hex')
            value=action['hex']
            if not isinstance(value,str) or not value or not re.fullmatch(r'(?:[0-9a-fA-F]{2})+',value): raise ValueError('hex must contain complete bytes without separators')
            program=bytes.fromhex(value);validator.upload(program,action['version']);uploaded=True
            normalized.append({'action':kind,'version':action['version'],'hex':program.hex()})
        elif kind in ('run','host-memory'):
            if set(action)!={'action'}: raise ValueError(f'{kind} accepts no arguments')
            if kind=='run' and not uploaded: raise ValueError('run requires a preceding upload')
            normalized.append({'action':kind})
        else: raise ValueError(f'unknown action: {kind}')
    return normalized

def read_session(path):
    with path.open('rb') as f: raw=f.read(MAX_INPUT+1)
    return validate_bytes(raw)

def execute(actions,out):
    # Validate before creating the directory, loading the Linux-only client,
    # opening USB, or sending anything to the adapter.
    actions=validate_bytes(json.dumps({'actions':actions}).encode())
    out.mkdir(parents=False,exist_ok=False)
    from unified_client import UnifiedClient
    client=UnifiedClient(out/'transport')
    try:
        if client.command(1)!=5: raise RuntimeError('Unexpected firmware protocol; unified v2 PING 5 required')
        with (out/'programs.jsonl').open('x',encoding='utf-8') as log, (out/'actions.jsonl').open('x',encoding='utf-8') as results:
            session=ProgramSession(client,log)
            for index,action in enumerate(actions):
                kind=action['action']
                if kind=='upload': value={'generation':session.upload(bytes.fromhex(action['hex']),action['version'])}
                elif kind=='run': value={'result':session.execute()}
                else: value={'host_memory':session.memory.hex(),'storage':'host RAM','adapter_sram_bytes':0}
                record={'index':index,'action':kind,**value}
                results.write(json.dumps(record)+'\n');results.flush();print(json.dumps(record),flush=True)
    finally:
        client.close()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('session',type=Path);ap.add_argument('--execute',action='store_true');ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    if args.execute and args.out is None: ap.error('--execute requires --out with a new directory')
    if not args.execute and args.out is not None: ap.error('--out is only used with --execute')
    try:
        actions=read_session(args.session)
        if args.execute: execute(actions,args.out)
        else: print(json.dumps({'valid':True,'actions':len(actions),'execution':False,'storage':'host RAM','adapter_sram_bytes':0}))
    except (OSError,ValueError,RuntimeError,TimeoutError) as exc:
        print(f'error: {exc}',file=sys.stderr);return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
