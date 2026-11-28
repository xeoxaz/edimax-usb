"""Offline SQLite failure tests using real locks and temporary databases."""
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent))
from model import Observer


class StorageTests(unittest.TestCase):
    def wait_for(self, condition, timeout=3):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(.01)
        self.fail('Timed out waiting for the storage worker')

    def scalar(self, observer, sql):
        with closing(sqlite3.connect(observer.path, timeout=.1)) as db:
            return db.execute(sql).fetchone()[0]

    def submit(self, observer, value, step):
        stamp = (datetime.now(timezone.utc) + timedelta(seconds=step*30)).isoformat()
        observer.queue.put(('device', stamp, .001, {'device_count':value}, None,
                            15, None, .1, time.monotonic()))

    @contextmanager
    def writer(self):
        with tempfile.TemporaryDirectory() as folder:
            observer = Observer(Path(folder)/'test.db', notifications=False,
                                sources={'device':(lambda:{'device_count':1},15)},
                                storage_timeout_s=2)
            worker = threading.Thread(target=observer._writer, daemon=True)
            observer.threads.append(worker)
            worker.start()
            try:
                self.submit(observer, 1, 0)
                self.wait_for(lambda:self.scalar(observer,'SELECT count(*) FROM sensory_observations') == 1)
                yield observer
            finally:
                observer.close()
                self.assertFalse(worker.is_alive())

    def test_write_lock_recovers_without_losing_observation(self):
        with self.writer() as observer:
            with closing(sqlite3.connect(observer.path)) as blocker:
                blocker.execute('BEGIN IMMEDIATE')
                try:
                    self.submit(observer, 0, 1)
                    self.wait_for(lambda:observer.snapshot()['storage_retries'] > 0)
                    self.assertEqual(observer.snapshot()['learning']['revision'], 0)
                finally:
                    blocker.rollback()
            self.wait_for(lambda:self.scalar(observer,'SELECT count(*) FROM sensory_observations') == 2)
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM forecast_predictions_v2'),2)
            self.assertEqual(self.scalar(observer,'SELECT revision FROM forecast_models_v2'),1)
            self.assertIsNone(observer.snapshot()['storage_error'])
            self.assertEqual(observer.snapshot()['dropped'],0)
            self.assertTrue(observer.threads[0].is_alive())

    def test_busy_commit_does_not_repeat_model_updates(self):
        with self.writer() as observer:
            with closing(sqlite3.connect(observer.path)) as reader:
                reader.execute('BEGIN')
                reader.execute('SELECT * FROM sensory_observations').fetchall()
                try:
                    self.submit(observer, 0, 1)
                    self.wait_for(lambda:observer.snapshot()['storage_retries'] > 0)
                    self.assertEqual(reader.execute('SELECT count(*) FROM sensory_observations').fetchone()[0],1)
                finally:
                    reader.rollback()
            self.wait_for(lambda:self.scalar(observer,'SELECT count(*) FROM sensory_observations') == 2)
            self.submit(observer, 1, 2)
            self.wait_for(lambda:self.scalar(observer,'SELECT count(*) FROM sensory_observations') == 3)
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM forecast_predictions_v2'),3)
            self.assertEqual(self.scalar(observer,'SELECT revision FROM forecast_models_v2'),2)
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM policy_outcomes'),2)
            self.assertEqual(self.scalar(observer,"SELECT count(*) FROM sensory_events WHERE name='device_count'"),2)
            self.assertIsNone(observer.snapshot()['storage_error'])

    def test_permanent_lock_stops_collectors_and_bounds_queue(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = []
            def sample():
                calls.append(time.monotonic())
                return {'device_count':1}
            observer = Observer(Path(folder)/'test.db', notifications=False,
                                sources={'device':(sample,.02)}, storage_timeout_s=.3)
            observer.start()
            try:
                self.wait_for(lambda:observer.snapshot()['count'] > 0)
                with closing(sqlite3.connect(observer.path, timeout=.05)) as blocker:
                    # The snapshot count can advance before COMMIT. Acquire the
                    # real write reservation with a bounded wait, rather than
                    # assuming that the worker's transaction already finished.
                    def reserve_write_lock():
                        try:
                            blocker.execute('BEGIN IMMEDIATE')
                        except sqlite3.OperationalError as error:
                            if getattr(error, 'sqlite_errorcode', None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                                raise
                            return False
                        return True
                    self.wait_for(reserve_write_lock)
                    try:
                        self.wait_for(lambda:observer.snapshot()['storage_error'] is not None)
                        self.wait_for(lambda:all(not thread.is_alive() for thread in observer.threads))
                    finally:
                        blocker.rollback()
                self.assertTrue(observer.stop_event.is_set())
                self.assertTrue(observer.queue.empty())
                self.assertGreater(observer.snapshot()['dropped'],0)
                self.assertEqual(observer.snapshot()['learning'],{})
                self.assertIn('recording stopped',observer.snapshot()['storage_error'])
                before = len(calls)
                time.sleep(.06)
                self.assertEqual(len(calls),before)
            finally:
                observer.close()

    def test_permanent_commit_lock_restores_last_committed_view(self):
        with self.writer() as observer:
            observer.storage_timeout_s = .3
            before = observer.snapshot()
            with closing(sqlite3.connect(observer.path)) as reader:
                reader.execute('BEGIN')
                reader.execute('SELECT * FROM sensory_observations').fetchall()
                try:
                    self.submit(observer,0,1)
                    self.wait_for(lambda:observer.snapshot()['storage_error'] is not None)
                    self.wait_for(lambda:not observer.threads[0].is_alive())
                finally:
                    reader.rollback()
            after = observer.snapshot()
            for field in ('latest','health','events','signal','count'):
                with self.subTest(field=field):
                    self.assertEqual(after[field],before[field])
            self.assertGreater(after['storage_retries'],0)
            self.assertEqual(after['dropped'],1)
            self.assertEqual(after['learning'],{})
            self.assertEqual(after['environment_learning'],{})
            self.assertEqual(after['policy'],{})
            self.assertFalse(after['storage_waiting'])
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM sensory_observations'),1)
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM forecast_predictions_v2'),1)
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM policy_outcomes'),0)

    def test_non_lock_error_rolls_back_and_stops_without_retry(self):
        with self.writer() as observer:
            with closing(sqlite3.connect(observer.path)) as db:
                db.execute("CREATE TRIGGER reject_sample BEFORE INSERT ON sensory_observations BEGIN SELECT RAISE(ABORT,'synthetic storage failure'); END")
                db.commit()
            self.submit(observer,0,1)
            self.wait_for(lambda:observer.snapshot()['storage_error'] is not None)
            self.assertIn('synthetic storage failure',observer.snapshot()['storage_error'])
            self.assertEqual(observer.snapshot()['storage_retries'],0)
            self.assertTrue(observer.stop_event.is_set())
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM sensory_observations'),1)
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM forecast_predictions_v2'),1)
            self.assertEqual(self.scalar(observer,'SELECT count(*) FROM policy_outcomes'),0)

    def test_notifier_cleanup_failure_still_wakes_and_joins_workers(self):
        with tempfile.TemporaryDirectory() as folder:
            observer = Observer(Path(folder)/'test.db',notifications=False,
                                sources={'device':(lambda:{'device_count':1},3600)})
            observer.start()
            try:
                self.wait_for(lambda:observer.snapshot()['count'] > 0)
                observer.notifier = Mock()
                observer.notifier.close.side_effect = OSError('synthetic notifier cleanup failure')
                observer.close()
                after = observer.snapshot()
                self.assertIn('synthetic notifier cleanup failure',after['shutdown_error'])
                self.assertEqual(after['shutdown_pending'],[])
                self.assertTrue(observer.wake['device'].is_set())
                self.assertTrue(all(not thread.is_alive() for thread in observer.threads))
            finally:
                observer.notifier = None
                observer.close()

    def test_slow_collector_is_reported_and_late_result_is_discarded(self):
        with tempfile.TemporaryDirectory() as folder:
            entered, release = threading.Event(), threading.Event()
            def sample():
                entered.set()
                release.wait(timeout=5)
                return {'device_count':1}
            observer = Observer(Path(folder)/'test.db',notifications=False,
                                sources={'device':(sample,3600)})
            observer.start()
            try:
                self.assertTrue(entered.wait(timeout=2))
                started = time.monotonic()
                observer.close()
                self.assertLess(time.monotonic()-started,3)
                after = observer.snapshot()
                self.assertEqual(after['shutdown_pending'],['sensor-device'])
                self.assertIsNone(after['shutdown_error'])
                self.assertEqual(self.scalar(observer,'SELECT count(*) FROM sensory_observations'),0)
                release.set()
                self.wait_for(lambda:not observer.snapshot()['shutdown_pending'])
                self.assertTrue(observer.queue.empty())
                self.assertEqual(self.scalar(observer,'SELECT count(*) FROM sensory_observations'),0)
                self.assertEqual(observer.snapshot()['latest'],{})
            finally:
                release.set()
                observer.close()


if __name__ == '__main__':
    unittest.main()
