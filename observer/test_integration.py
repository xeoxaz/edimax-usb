"""Cross-component regressions using queued samples and temporary storage."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from forecasting import BinaryForecast
from model import Observer


class IntegrationTests(unittest.TestCase):
    def wait_for(self, condition):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(.01)
        self.fail('Worker did not complete the queued observation')

    def test_forecast_deadline_handles_completion_jitter_without_notification(self):
        # The first result arrives 25 ms after its collection start. Subsequent
        # regular 40 ms collections finish just before its 100 ms forecast target;
        # waiting for the following regular poll would miss the 10 ms allowance.
        # The target request must schedule a separate observation, not an OS event.
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(BinaryForecast, 'HORIZON_S', .10), \
                patch.object(BinaryForecast, 'TOLERANCE_S', .01):
            calls = []

            def sample():
                calls.append(time.monotonic())
                time.sleep(.025 if len(calls) == 1 else .001)
                return {'device_count': 1, 'pnp_problem_code': 0}

            observer = Observer(Path(folder)/'deadline.db', notifications=False,
                                sources={'device': (sample, .04)})
            observer.start()
            try:
                self.wait_for(lambda: observer.snapshot()['learning'].get('revision', 0) >= 1)
                self.assertIsNone(observer.snapshot()['storage_error'])
                self.assertEqual(observer.snapshot()['notification_metrics'], {})
                with closing(sqlite3.connect(observer.path)) as db:
                    outcomes = db.execute('''SELECT actual_horizon_s FROM forecast_predictions_v2
                        WHERE target='presence' AND outcome IN (0,1)''').fetchall()
                    self.assertTrue(outcomes)
                    for (horizon,) in outcomes:
                        self.assertGreaterEqual(horizon, .10)
                        self.assertLessEqual(horizon, .11)
                    self.assertEqual(db.execute("SELECT count(*) FROM sensory_events WHERE name='notification'").fetchone()[0], 0)
            finally:
                observer.close()

    def test_old_network_result_cannot_revive_forecasts_after_usb_replacement(self):
        with tempfile.TemporaryDirectory() as folder:
            observer = Observer(Path(folder)/'identity.db', notifications=False,
                                sources={'device': (lambda: {}, 15), 'network': (lambda: {}, 10)})
            worker = threading.Thread(target=observer._writer, daemon=True)
            observer.threads.append(worker)
            worker.start()
            stamp = datetime.now(timezone.utc)

            def submit(source, offset, values):
                observer.queue.put((source, (stamp+timedelta(seconds=offset)).isoformat(),
                                    .001, values, None, 15, None, .1, float(offset)))

            old_network = {'network_validity': 'valid', 'state': 'connected', 'signal': '75%',
                           'device_id': 'first', 'interface_guid': 'first-guid'}
            try:
                submit('device', 0, {'device_count': 1, 'pnp_problem_code': 0, 'device_ids': ['first']})
                submit('network', .1, old_network)
                self.wait_for(lambda: len(observer.snapshot()['environment_learning']) == 2)
                submit('device', 1, {'device_count': 1, 'pnp_problem_code': 0, 'device_ids': ['replacement']})
                self.wait_for(lambda: observer.snapshot()['latest']['device']['values']['device_ids'] == ['replacement'])
                self.assertEqual(observer.snapshot()['environment_learning'], {})
                submit('network', 2, old_network)
                self.wait_for(lambda: observer.snapshot()['latest']['network']['values']['network_validity'] != 'valid')
                self.assertEqual(observer.snapshot()['environment_learning'], {})
                self.assertIn('current USB identity', observer.snapshot()['latest']['network']['values']['network_validity'])
                with closing(sqlite3.connect(observer.path)) as db:
                    outcomes = db.execute('''SELECT outcome FROM forecast_predictions_v2
                        WHERE target IN ('association','signal_quality') ORDER BY id''').fetchall()
                    self.assertEqual(outcomes, [(-1,), (-1,)])
                    self.assertEqual(db.execute("SELECT count(*) FROM forecast_models_v2 WHERE target IN ('association','signal_quality')").fetchone()[0], 0)
            finally:
                observer.close()

    def test_device_replacement_abandons_forecast_and_preserves_legacy_history(self):
        with tempfile.TemporaryDirectory() as folder:
            observer = Observer(Path(folder)/'history.db', notifications=False,
                                sources={'device': (lambda: {}, 15)})
            with closing(sqlite3.connect(observer.path)) as db:
                db.execute('CREATE TABLE predictions(id INTEGER PRIMARY KEY, created TEXT, outcome INTEGER)')
                db.execute("INSERT INTO predictions VALUES(1,'2000-01-01',1)")
                db.commit()
            thread = threading.Thread(target=observer._writer, daemon=True)
            observer.threads.append(thread)
            thread.start()
            stamp = datetime.now(timezone.utc)
            def submit(offset, ident):
                values = {'device_count': 1, 'pnp_problem_code': 0, 'device_ids': [ident]}
                observer.queue.put(('device', (stamp+timedelta(seconds=offset)).isoformat(),
                                    .001, values, None, 15, None, .1, float(offset)))
            try:
                submit(0, 'first')
                self.wait_for(lambda: observer.snapshot()['count'] == 3)
                submit(30, 'replacement')
                self.wait_for(lambda: observer.snapshot()['count'] == 6)
                with closing(sqlite3.connect(observer.path)) as db:
                    outcome, reason = db.execute('SELECT outcome,abandoned_reason FROM forecast_predictions_v2 ORDER BY id LIMIT 1').fetchone()
                    self.assertEqual((outcome, reason), (-1, 'device_identity_changed'))
                    self.assertEqual(db.execute('SELECT * FROM predictions').fetchall(), [(1, '2000-01-01', 1)])
                    self.assertEqual(db.execute('SELECT count(*) FROM forecast_models_v2').fetchone()[0], 0)
                self.assertEqual(observer.snapshot()['learning']['revision'], 0)
            finally:
                observer.close()

    def test_error_immediately_changes_health_and_keeps_last_known_measurement(self):
        with tempfile.TemporaryDirectory() as folder:
            observer = Observer(Path(folder)/'health.db', notifications=False,
                                sources={'device': (lambda: {}, 15), 'network': (lambda: {}, 10)})
            worker = threading.Thread(target=observer._writer, daemon=True)
            observer.threads.append(worker)
            worker.start()
            try:
                for source, values, error in (
                    ('device', {'device_count': 1, 'pnp_problem_code': 0}, None),
                    ('network', {'network_validity':'valid', 'state':'connected', 'signal':'75%'}, None),
                ):
                    observer.queue.put((source, datetime.now(timezone.utc).isoformat(), .001,
                                        values, error, 15, None, .1, time.monotonic()))
                self.wait_for(lambda: observer.snapshot()['organism']['state'] == 'healthy')
                observer.queue.put(('network', datetime.now(timezone.utc).isoformat(), .001,
                                    None, 'synthetic network failure', 10, None, .1, time.monotonic()))
                self.wait_for(lambda: observer.snapshot()['organism']['state'] == 'degraded')
                snap = observer.snapshot()
                self.assertEqual(snap['latest']['network']['values']['state'], 'connected')
                self.assertEqual(snap['environment_learning'], {})
                self.assertIn('synthetic network failure', snap['organism']['reason'])
                self.assertEqual(snap['episodes'][0]['state'], 'degraded')
                with closing(sqlite3.connect(observer.path)) as db:
                    outcomes = db.execute("SELECT outcome FROM forecast_predictions_v2 WHERE target IN ('association','signal_quality')").fetchall()
                    self.assertEqual(outcomes, [(-1,), (-1,)])
            finally:
                observer.close()


if __name__ == '__main__':
    unittest.main()
