"""Pure parsers for recorded ping/iw evidence; never accesses hardware."""
import math
import re
import statistics


def ping_metrics(text):
    match = re.search(r'(\d+) packets transmitted, (\d+) received,.*?([\d.]+)% packet loss', text)
    if not match:
        raise ValueError('Missing complete ping summary')
    sent, received = int(match[1]), int(match[2])
    if not 0 <= received <= sent or not sent:
        raise ValueError('Invalid ping counts')
    rtt = re.search(r'(?:rtt|round-trip) min/avg/max/(?:mdev|stddev) = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms', text)
    return {'transmitted': sent, 'received': received,
            'loss_percent': 100 * (sent-received)/sent,
            'rtt_ms': dict(zip(('minimum','mean','maximum','mdev'), map(float,rtt.groups()))) if rtt else None}


def signal_metrics(rows):
    signals=[]
    for row in rows:
        match=re.search(r'^\s*signal:\s*(-?[\d.]+)', row.get('station',{}).get('stdout',''), re.M)
        if match:signals.append(float(match[1]))
    return {'samples':len(signals),'minimum_dbm':min(signals) if signals else None,
            'maximum_dbm':max(signals) if signals else None,
            'median_dbm':statistics.median(signals) if signals else None}


def summarize_trials(trials):
    if [x['profile'] for x in trials] != ['stock','patched']*3:
        raise ValueError('Expected six ordered stock/patched alternating trials')
    required = {'count':600,'interval_seconds':0.2,'telemetry_seconds':2,'settle_seconds':5,
                'collector':'original NativeClient','custom_commands':False,'gateway':'192.0.2.2'}
    if any(x['condition'] != required or x['ping']['transmitted'] != 600 for x in trials):
        raise ValueError('Trials do not share the declared condition or complete count')
    if any(not x.get('completed') or x.get('error') or not x.get('cleanup',{}).get('passed') for x in trials):
        raise ValueError('Trial did not complete successfully, or cleanup failed')
    pairs=[]
    for i in range(0,6,2):
        a,b=trials[i:i+2]
        pairs.append({'pair':i//2+1,'stock_loss_percent':a['ping']['loss_percent'],
                      'patched_loss_percent':b['ping']['loss_percent'],
                      'patched_minus_stock_percentage_points':b['ping']['loss_percent']-a['ping']['loss_percent']})
    return {'ordered_pairs':pairs,'profiles':{p:{'sent':sum(x['ping']['transmitted'] for x in trials if x['profile']==p),
            'received':sum(x['ping']['received'] for x in trials if x['profile']==p)} for p in ('stock','patched')},
            'causal_limit':'Sequential unblinded trials; RF/AP and USB/IP conditions can drift. Passive test does not reproduce prior active bytecode workload.'}
