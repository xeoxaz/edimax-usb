import sqlite3, tempfile, time, unittest, sys
from pathlib import Path
from contextlib import closing
from datetime import datetime, timedelta, timezone
sys.path.insert(0,str(Path(__file__).parent))
from learning import Learner
from model import Observer

class LearningTests(unittest.TestCase):
    def wait_for(self, condition, timeout=5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                if condition():
                    return
            except sqlite3.OperationalError as error:
                if getattr(error, 'sqlite_errorcode', None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                    raise
            time.sleep(.01)
        self.fail('Timed out waiting for committed observer state')

    def stored_samples(self, observer):
        with closing(sqlite3.connect(observer.path, timeout=.05)) as db:
            return db.execute('SELECT count(*) FROM sensory_observations').fetchone()[0]

    def stamp(self, seconds):
        return (datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(seconds=seconds)).isoformat()

    def test_prequential_scoring_and_persistence(self):
        with tempfile.TemporaryDirectory() as t:
            with closing(sqlite3.connect(Path(t)/'test.db')) as db:
                l=Learner(db)
                a=l.observe('2026-01-01T00:00:00+00:00',1)
                self.assertEqual(a['probability'],.5); self.assertEqual(a['evidence'],0)
                b=l.observe('2026-01-01T00:00:30+00:00',0)
                self.assertEqual(b['revision'],1)
                row=db.execute('select probability,outcome,brier,baseline_brier from forecast_predictions_v2 order by id').fetchone()
                self.assertEqual(row,(.5,0,.25,1.0))
                self.assertEqual(db.execute('select horizon_s,frequency_baseline,frequency_brier,actual_horizon_s from forecast_predictions_v2 order by id').fetchone(),(30.0,.5,.25,30.0))
                db.commit()
            with closing(sqlite3.connect(Path(t)/'test.db')) as db:
                l=Learner(db)
                self.assertEqual(l.counts['1'],[1,0]); self.assertEqual(l.revision,1)
                self.assertEqual(db.execute('select count(*) from forecast_predictions_v2 where outcome=-1').fetchone()[0],1)
                self.assertEqual(db.execute("select abandoned_reason from forecast_predictions_v2 where outcome=-1").fetchone()[0],'restart')

    def test_early_samples_do_not_redefine_target_or_train(self):
        with closing(sqlite3.connect(':memory:')) as db:
            l=Learner(db)
            first=l.observe(self.stamp(0),1)
            pending_id=l.pending['id']
            for seconds in (3,6,15,29.999):
                summary=l.observe(self.stamp(seconds),0)
                self.assertEqual(summary['target_time'],first['target_time'])
                self.assertEqual(l.pending['id'],pending_id)
                self.assertEqual(l.revision,0)
            scored=l.observe(self.stamp(30),0)
            self.assertEqual(scored['revision'],1)
            self.assertEqual(scored['last']['actual_horizon_s'],30)
            self.assertEqual(scored['target_time'],self.stamp(60))

    def test_fixed_target_tolerance_and_missed_outcomes(self):
        for actual,expected in ((29.999,0),(30,1),(32,1),(32.001,0)):
            with self.subTest(actual=actual), closing(sqlite3.connect(':memory:')) as db:
                l=Learner(db);l.observe(self.stamp(0),1)
                result=l.observe(self.stamp(actual),0)
                self.assertEqual(l.revision,expected)
                if actual>32:
                    self.assertEqual(result['last_abandoned_reason'],'target_missed')
                    self.assertEqual(db.execute('select outcome from forecast_predictions_v2 order by id').fetchone()[0],-1)

    def test_invalid_gap_and_clock_reversal_do_not_train(self):
        with closing(sqlite3.connect(':memory:')) as db:
            l=Learner(db);l.observe(self.stamp(0),1)
            self.assertIsNone(l.observe(self.stamp(15),None))
            l.observe(self.stamp(30),0)
            self.assertEqual(l.revision,0)
            self.assertIsNone(l.observe(self.stamp(29),1))
            self.assertEqual(l.summary,{})
            self.assertIsNone(l.pending)
            self.assertIsNone(l.observe('2026-01-01T00:01:00',1))
            self.assertIsNone(l.observe('not a timestamp',1))
            self.assertEqual(l.revision,0)

    def test_duplicate_timestamps_are_not_independent_evidence(self):
        with closing(sqlite3.connect(':memory:')) as db:
            l=Learner(db);l.observe(self.stamp(0),1)
            for value in (0,1,0,1):l.observe(self.stamp(0),value)
            self.assertEqual(l.revision,0)
            self.assertEqual(db.execute('select count(*) from forecast_predictions_v2').fetchone()[0],1)

    def test_recent_shift_uses_short_memory_and_recent_scores(self):
        with closing(sqlite3.connect(':memory:')) as db:
            l=Learner(db)
            for i in range(1001):l.observe(self.stamp(i*30),1)
            for i in range(20):result=l.observe(self.stamp((1001+i)*30),i%2)
            self.assertEqual(len(l.transitions),200)
            self.assertTrue(result['behavior_changed'])
            self.assertEqual(result['training_window'],20)
            self.assertLess(result['probability'],.2)
            self.assertEqual(result['recent_scored'],50)
            self.assertGreater(result['recent_brier'],result['brier'])
            self.assertLess(result['recent_accuracy'],result['accuracy'])
            self.assertEqual(result['decision'],None)
            self.assertEqual(result['interval'],15)

    def test_old_next_sample_tables_are_preserved_without_training(self):
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('create table learning_state(model text,revision integer,data text)')
            db.execute("insert into learning_state values('presence-v1',9000,'{\"0\":[0,0],\"1\":[0,9000]}')")
            db.execute('create table predictions(id integer,created text,outcome integer)')
            db.execute("insert into predictions values(1,'old',NULL)")
            learner=Learner(db);first=learner.observe(self.stamp(0),1)
            self.assertEqual(first['evidence'],0)
            self.assertEqual(first['probability'],.5)
            self.assertEqual(db.execute('select revision,data from learning_state').fetchone(),(9000,'{"0":[0,0],"1":[0,9000]}'))
            self.assertEqual(db.execute('select * from predictions').fetchall(),[(1,'old',None)])

    def test_missing_prediction_is_not_training_evidence(self):
        with closing(sqlite3.connect(':memory:')) as db:
            l=Learner(db);l.observe(self.stamp(0),1)
            db.execute('delete from forecast_predictions_v2')
            result=l.observe(self.stamp(30),0)
            self.assertEqual(l.revision,0)
            self.assertEqual(result['last_abandoned_reason'],'prediction_unavailable')
    def test_collector_failure_recovers(self):
        with tempfile.TemporaryDirectory() as t:
            calls=[0]
            def sensor():
                calls[0]+=1
                if calls[0]==2: raise OSError('synthetic failure')
                return {'device_count':1}
            o=Observer(Path(t)/'x.db',sources={'device':(sensor,.05)},notifications=False)
            try:
                o.start()
                def recovered():
                    # Event publication can precede COMMIT. Require the failure
                    # and recovery to exist in a separate committed DB view.
                    with closing(sqlite3.connect(o.path, timeout=.05)) as db:
                        details = [row[0] for row in db.execute('SELECT detail FROM sensory_events')]
                    snap = o.snapshot()
                    return (calls[0] > 2
                            and any('synthetic failure' in detail for detail in details)
                            and 'Collector recovered' in details
                            and snap['health'].get('device', {}).get('error') is None)
                self.wait_for(recovered)
                snap=o.snapshot()
                self.assertGreater(calls[0],2)
                self.assertIsNone(snap['health']['device']['error'])
                self.assertTrue(any('synthetic failure' in event[-1] for event in snap['events']))
            finally:
                o.close()
    def test_synthetic_wake_and_recovery(self):
        with tempfile.TemporaryDirectory() as t:
            calls=[]
            def sensor(): calls.append(time.monotonic()); return {'device_count':1}
            o=Observer(Path(t)/'x.db',sources={'device':(sensor,30)},notifications=False)
            try:
                o.start()
                self.wait_for(lambda:self.stored_samples(o) >= 1)
                start=time.monotonic();o._notify('device','test',None)
                self.wait_for(lambda:self.stored_samples(o) >= 2
                              and 'device' in o.snapshot()['notification_metrics'])
                snap=o.snapshot()
                self.assertGreaterEqual(len(calls),2); self.assertLess(calls[1]-start,2.2)
                self.assertIn('device',snap['notification_metrics'])
            finally:
                o.close()
if __name__=='__main__': unittest.main()
