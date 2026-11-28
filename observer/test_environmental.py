import sqlite3, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from environmental import EnvironmentalLearner, network_targets

class EnvironmentalTests(unittest.TestCase):
    def stamp(self,seconds):
        return (datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(seconds=seconds)).isoformat()
    def test_target_validity(self):
        self.assertEqual(network_targets({'network_validity':'valid','state':'disconnected','signal':'99%'}),{'association':0,'signal_quality':None})
        self.assertEqual(network_targets({'network_validity':'valid','state':'connected','signal':'51%'}),{'association':1,'signal_quality':1})
        self.assertIsNone(network_targets({'network_validity':'valid','state':'connected','signal':'101%'})['signal_quality'])
        self.assertIsNone(network_targets({'network_validity':'missing','state':'connected','signal':'90%'})['association'])
    def test_causal_scoring_and_restart(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'db'
            with closing(sqlite3.connect(path)) as db:
                model=EnvironmentalLearner(db)
                first=model.observe('association','2026-01-01T00:00:00+00:00',1)
                self.assertEqual((first['probability'],first['evidence']),(.5,0))
                second=model.observe('association','2026-01-01T00:00:30+00:00',0)
                self.assertEqual((second['scored'],second['brier'],second['baseline_brier']),(1,.25,1.))
                db.commit()
            with closing(sqlite3.connect(path)) as db:
                restored=EnvironmentalLearner(db)
                self.assertEqual(restored.states['association']['revision'],1)
                self.assertEqual(db.execute("SELECT outcome FROM forecast_predictions_v2 WHERE target='association' ORDER BY id DESC").fetchone()[0],-1)
                restored.observe('association','2026-01-01T00:01:00+00:00',None)
                self.assertNotIn('association',restored.summary)
    def test_rolling_history_is_bounded(self):
        with closing(sqlite3.connect(':memory:')) as db:
            model=EnvironmentalLearner(db)
            for i in range(250): model.observe('association',self.stamp(i*30),i%2)
            self.assertEqual(len(model.states['association']['transitions']),200)
            self.assertEqual(model.states['association']['revision'],249)

    def test_independent_targets_and_invalid_signal_gap(self):
        db=self.enterContext(closing(sqlite3.connect(':memory:')))
        model=EnvironmentalLearner(db)
        model.observe('association',self.stamp(0),1)
        model.observe('signal_quality',self.stamp(0),1)
        model.observe('signal_quality',self.stamp(10),None)
        association=model.observe('association',self.stamp(30),1)
        signal=model.observe('signal_quality',self.stamp(30),0)
        self.assertEqual(association['revision'],1)
        self.assertEqual(signal['revision'],0)
        self.assertEqual(signal['target_time'],self.stamp(60))

    def test_early_network_samples_keep_fixed_target(self):
        db=self.enterContext(closing(sqlite3.connect(':memory:')))
        model=EnvironmentalLearner(db)
        first=model.observe('association',self.stamp(0),1)
        for second in (10,20):
            result=model.observe('association',self.stamp(second),0)
            self.assertEqual(result['target_time'],first['target_time'])
            self.assertEqual(result['scored'],0)
        result=model.observe('association',self.stamp(30),0)
        self.assertEqual(result['scored'],1)
        self.assertEqual(result['last']['actual_horizon_s'],30)

    def test_legacy_environment_rows_remain_untouched(self):
        db=self.enterContext(closing(sqlite3.connect(':memory:')))
        db.execute('CREATE TABLE environmental_models(target TEXT,revision INTEGER,transitions TEXT)')
        db.execute("INSERT INTO environmental_models VALUES('association',1000,'[[1,1]]')")
        db.execute('CREATE TABLE environmental_predictions(id INTEGER,outcome INTEGER)')
        db.execute('INSERT INTO environmental_predictions VALUES(1,NULL)')
        model=EnvironmentalLearner(db)
        self.assertEqual(model.observe('association',self.stamp(0),1)['evidence'],0)
        self.assertEqual(db.execute('SELECT revision FROM environmental_models').fetchone()[0],1000)
        self.assertIsNone(db.execute('SELECT outcome FROM environmental_predictions').fetchone()[0])
if __name__=='__main__': unittest.main()
