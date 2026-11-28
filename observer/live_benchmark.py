import asyncio,sys,time,ctypes as c, sqlite3
from ctypes import wintypes as w
sys.path.insert(0,'observer')
from app import ObserverApp
class Counters(c.Structure):
    _fields_=[('cb',w.DWORD),('faults',w.DWORD),('peak',c.c_size_t),('working',c.c_size_t),('q1',c.c_size_t),('q2',c.c_size_t),('q3',c.c_size_t),('q4',c.c_size_t),('page',c.c_size_t),('pagepeak',c.c_size_t)]
def memory():
    ctr=Counters();ctr.cb=c.sizeof(ctr);k=c.WinDLL('kernel32');k.GetCurrentProcess.restype=c.c_void_p
    return ctr.working if not c.WinDLL('psapi').GetProcessMemoryInfo(c.c_void_p(k.GetCurrentProcess()),c.byref(ctr),ctr.cb) else ctr.working
async def main():
    app=ObserverApp();before=memory()
    async with app.run_test(size=(120,38)) as pilot:
        wall=time.monotonic();cpu=time.process_time();await pilot.pause(90)
        snap=app.observer.snapshot(); elapsed=time.monotonic()-wall
        print('seconds',round(elapsed,2),'cpu_pct_one_core',round((time.process_time()-cpu)*100/elapsed,3),'working_set_before_after',before,memory(),flush=True)
        print('notifications',snap['notification_status'],'policy',snap['policy'],'queue_drops',snap['dropped'],'storage_error',snap['storage_error'],flush=True)
        print('device',snap['latest'].get('device'),'network',snap['latest'].get('network'),flush=True)
        print('learning',snap['learning'],'environment',snap['environment_learning'],flush=True)
        app.save_screenshot(filename='observer-v05.svg',path='observer/captures')
asyncio.run(main())
