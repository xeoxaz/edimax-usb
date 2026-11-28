import asyncio, sqlite3, sys, tempfile, time, unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from telemetry import parse_wlan
from model import Observer, normalize
from app import ObserverApp

class Tests(unittest.TestCase):
    def test_adapter_selection(self):
        s='Name : Other\nDescription : wrong\nState : connected\nSSID : wrong\nName : Wi-Fi\nDescription : 150Mbps Wireless 802.11bgn Nano USB Adapter\nState : disconnected\n'
        self.assertEqual(parse_wlan(s)['state'],'disconnected'); self.assertEqual(parse_wlan(s,'Other')['ssid'],'wrong')
        self.assertEqual(parse_wlan('Name : x\nState : connected'),{})
    def test_normalization(self):
        x=normalize('test',{'signal':None},'time',.125,5)[0]
        self.assertEqual((x['source'],x['validity'],x['latency_ms'],x['fresh_for_s']),('test','unavailable',125,12))
    def test_persistence_transitions_retention(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data.db'; values=iter([0,1,0,1,0,1,0,1,0,1])
            def sample(): return {'device_count':next(values,1)}
            o=Observer(p,sources={'device':(sample,.04)},max_rows=4,notifications=False)
            try:
                o.start()
                deadline=time.monotonic()+5
                while time.monotonic()<deadline:
                    # Read committed rows, not the writer's pending snapshot.
                    with closing(sqlite3.connect(p)) as db:
                        count,last_id=db.execute('select count(*),max(id) from sensory_observations').fetchone()
                        transitions=db.execute("select count(*) from sensory_events where name='device_count'").fetchone()[0]
                    if last_id is not None and last_id>=6 and count==4 and transitions>0:
                        break
                    time.sleep(.01)
                else:
                    self.fail('Persisted transitions and retention did not complete')
            finally:
                o.close()
            with closing(sqlite3.connect(p)) as db:
                self.assertEqual(db.execute('select count(*) from sensory_observations').fetchone()[0],4)
                self.assertGreater(db.execute('select count(*) from sensory_events').fetchone()[0],0)
            other=Observer(p,sources={'device':(sample,1)},notifications=False)
            try:
                self.assertTrue(other.events)
                self.assertTrue(other.recent())
            finally:
                other.close()
    def test_synthetic_ui_and_stale(self):
        async def run():
            with tempfile.TemporaryDirectory() as t:
                observer=Observer(Path(t)/'ui.db',sources={'device':(lambda:{'device_count':1},3600)},notifications=False)
                app=ObserverApp(observer=observer)
                async with app.run_test(size=(120,42)) as pilot:
                    deadline=time.monotonic()+3
                    while 'device' not in observer.snapshot()['latest'] and time.monotonic()<deadline:
                        await pilot.pause(.02)
                    self.assertIn('device',app.observer.snapshot()['latest'])
                    app.refresh_view()
                    self.assertIn('Present',str(app.query_one('#status').render()))
                    self.assertEqual(observer.notification_status,{'status':'disabled'})
                    self.assertIsNone(observer.notifier)
                    with app.observer.lock: app.observer.latest['device']['timestamp']=(datetime.now(timezone.utc)-timedelta(minutes=5)).isoformat()
                    app.refresh_view(); self.assertIn('STALE',str(app.query_one('#status').render()))
                    await pilot.press('d'); await pilot.pause(.2); self.assertTrue(app.query_one('#diagnostics').display)
                    await pilot.press('h'); await pilot.pause(.2); self.assertTrue(app.show_history)
                    await pilot.press('d'); self.assertFalse(app.query_one('#diagnostics').display)
                    await pilot.resize_terminal(70,35); await pilot.pause(.2); self.assertTrue(app.screen.has_class('narrow'))
        asyncio.run(run())

    def test_synthetic_ui_without_adapter(self):
        async def run():
            with tempfile.TemporaryDirectory() as t:
                observer=Observer(Path(t)/'ui.db',sources={'device':(lambda:{'device_count':0},3600)},notifications=False)
                app=ObserverApp(observer=observer)
                async with app.run_test(size=(120,42)) as pilot:
                    deadline=time.monotonic()+3
                    while 'device' not in observer.snapshot()['latest'] and time.monotonic()<deadline:
                        await pilot.pause(.02)
                    app.refresh_view()
                    self.assertIn('Not detected',str(app.query_one('#status').render()))
                    self.assertIn('Unavailable',str(app.query_one('#environment').render()))
                    self.assertIsNone(observer.snapshot()['storage_error'])
        asyncio.run(run())
if __name__=='__main__': unittest.main()
