"""Stock-only polling control with scoped packet capture; no custom firmware."""
import json,signal,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'native-extension'))
from native_client import NativeClient
from throughput_probe import probe

def exercise(client,profile,out,ccx,gateway,firmware_profile,throughput=False):
    if not (profile == 'stock' and (not ccx)):
        raise AssertionError()
    result={'stock_only':True,'conditions':[]}
    err=(out/'tcpdump.log').open('w')
    capture=subprocess.Popen(['tcpdump','-i','wlu1','-U','-s','128','-w',str(out/'network.pcap'),
        '(icmp and host 192.0.2.2) or (tcp port 53521 and host 192.0.2.6) or (arp and host 192.0.2.6)'],stdout=err,stderr=err)
    try:
        for polling in (False,True):
            name='polling-on' if polling else 'polling-off';folder=out/name;folder.mkdir()
            collector=NativeClient(folder/'protocol') if polling else None
            condition={'polling':polling,'time':time.time()}
            try:
                p=subprocess.run(['ping','-n','-I','wlu1','-c','30','-i','0.2','-W','2',gateway],capture_output=True,text=True,timeout=15)
                (folder/'idle-ping.txt').write_text(p.stdout+p.stderr)
                condition['idle_ping_exit']=p.returncode
                condition['tcp']=probe('stock',folder/'tcp')
            except Exception as e:
                condition['error']=str(e);condition['error_type']=type(e).__name__
            finally:
                if collector:collector.close()
                (folder/'result.json').write_text(json.dumps(condition,indent=2)+'\n')
                result['conditions'].append(condition)
    finally:
        capture.send_signal(signal.SIGINT);capture.wait(timeout=5);err.close()
    result['all_conditions_completed']=all('error' not in x for x in result['conditions'])
    return result
