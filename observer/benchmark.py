import sys, time, statistics, asyncio, tempfile
from pathlib import Path
sys.path.insert(0,'observer')
from telemetry import collect,native_devices,network,inventory
from app import ObserverApp
for label,fn in [('legacy',collect),('native device',native_devices),('network',network),('inventory',inventory)]:
    vals=[]
    for _ in range(3):
        t=time.perf_counter();fn();vals.append((time.perf_counter()-t)*1000)
    print(label, 'ms', [round(x,2) for x in vals], 'median',round(statistics.median(vals),2),flush=True)
async def bench():
    with tempfile.TemporaryDirectory() as tmp:
        app=ObserverApp(Path(tmp)/'db.sqlite')
        async with app.run_test(size=(120,42)) as pilot:
            wall=time.monotonic(); cpu=time.process_time(); await pilot.pause(25)
            duration=time.monotonic()-wall; used=time.process_time()-cpu; s=app.observer.snapshot()
            print(f'UI main process CPU {used:.3f}s / {duration:.3f}s = {100*used/duration:.2f}% of one core; excludes subprocess CPU',flush=True)
            print('samples', {k:(v['timestamp'],v['latency_ms']) for k,v in s['latest'].items()},'observations',s['count'],'drops',s['dropped'],flush=True)
asyncio.run(bench())
