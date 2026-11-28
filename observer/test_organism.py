"""Health, episodic memory, UI truth, and scoped notification regressions."""
import asyncio
from contextlib import closing
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
from organism import EpisodeMemory, assess, sample_state

GUID = '01234567-89ab-cdef-0123-456789abcdef'
OTHER_GUID = 'fedcba98-7654-3210-fedc-ba9876543210'


def snapshot(at=None):
    at = at or datetime.now(timezone.utc)
    stamp = at.isoformat()
    return {
        'latest': {
            'device': {'timestamp':stamp, 'interval':15,
                       'values':{'device_count':1, 'pnp_problem_code':0}},
            'network': {'timestamp':stamp, 'interval':10,
                        'values':{'network_validity':'valid', 'state':'connected',
                                  'ssid':'test-network', 'signal':'75%', 'interface_guid':GUID}},
        },
        'health': {'device':{'error':None}, 'network':{'error':None}},
        'storage_error':None, 'storage_waiting':False,
        'storage_retries':0, 'shutdown_error':None, 'shutdown_pending':[],
        'learning':{}, 'environment_learning':{}, 'policy':{}, 'episodes':[],
        'events':[], 'count':0, 'dropped':0, 'notification_status':{}, 'notification_metrics':{},
    }


class HealthTests(unittest.TestCase):
    def setUp(self):
        self.at = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.data = snapshot(self.at)

    def test_healthy_requires_ready_device_and_verified_association(self):
        self.assertEqual(assess(self.data, self.at)['state'], 'healthy')
        self.data['latest']['device']['values']['pnp_problem_code'] = 22
        result = assess(self.data, self.at)
        self.assertEqual(result['state'], 'degraded')
        self.assertIn('problem 22', result['reason'])
        del self.data['latest']['device']['values']['pnp_problem_code']
        self.assertEqual(assess(self.data, self.at)['state'], 'unknown')

    def test_absent_ambiguous_disconnected_and_transition_states(self):
        for count, expected in ((0,'disconnected'), (2,'unknown'), (None,'unknown')):
            with self.subTest(count=count):
                self.data['latest']['device']['values']['device_count'] = count
                self.assertEqual(assess(self.data, self.at)['state'], expected)
        self.data['latest']['device']['values']['device_count'] = 1
        for state, expected in (('disconnected','disconnected'), ('associating','degraded')):
            with self.subTest(state=state):
                self.data['latest']['network']['values']['state'] = state
                self.assertEqual(assess(self.data, self.at)['state'], expected)

    def test_unverified_identity_and_low_signal_are_not_healthy(self):
        network = self.data['latest']['network']['values']
        network['network_validity'] = 'interface mapping ambiguous'
        self.assertEqual(assess(self.data, self.at)['state'], 'unknown')
        network['network_validity'] = 'valid'
        network['signal'] = '20%'
        self.assertEqual(assess(self.data, self.at)['state'], 'degraded')

    def test_stale_future_and_failed_samples_preserve_last_known_values(self):
        before = deepcopy(self.data['latest']['network']['values'])
        self.data['health']['network']['error'] = 'collection failed'
        failed = sample_state(self.data, 'network', self.at)
        self.assertFalse(failed['current'])
        self.assertEqual(failed['values'], before)
        self.assertEqual(failed['reason'], 'collection failed')
        self.assertEqual(assess(self.data, self.at)['state'], 'degraded')
        self.data['health']['network']['error'] = None
        for seconds in (-23, 1):
            with self.subTest(offset=seconds):
                self.data['latest']['network']['timestamp'] = (self.at+timedelta(seconds=seconds)).isoformat()
                self.assertFalse(sample_state(self.data, 'network', self.at)['current'])
        self.data['latest']['device']['timestamp'] = (self.at-timedelta(seconds=33)).isoformat()
        self.assertEqual(assess(self.data, self.at)['state'], 'unknown')

    def test_missing_sample_and_storage_failure_are_explicit(self):
        self.data['latest'].pop('network')
        self.assertEqual(sample_state(self.data, 'network', self.at)['reason'], 'No observation')
        self.assertEqual(assess(self.data, self.at)['state'], 'unknown')
        self.data['storage_waiting'] = True
        self.assertEqual(assess(self.data, self.at)['state'], 'degraded')
        self.data['storage_waiting'] = False
        self.data['storage_error'] = 'disk full'
        self.assertIn('Recording stopped', assess(self.data, self.at)['reason'])

    def test_network_identity_must_match_current_device_observation(self):
        device = self.data['latest']['device']
        network = self.data['latest']['network']
        device['values']['device_ids'] = ['USB\\CURRENT']
        network['values']['device_id'] = 'usb\\current'
        self.assertTrue(sample_state(self.data, 'network', self.at)['current'])
        self.assertEqual(assess(self.data, self.at)['state'], 'healthy')
        network['values']['device_id'] = 'USB\\PREVIOUS'
        rejected = sample_state(self.data, 'network', self.at)
        self.assertFalse(rejected['current'])
        self.assertEqual(rejected['values']['ssid'], 'test-network')
        self.assertTrue(rejected['reason'])
        self.assertEqual(assess(self.data, self.at)['state'], 'unknown')

    def test_fresh_network_cannot_reuse_stale_usb_identity(self):
        device = self.data['latest']['device']
        device['values']['device_ids'] = ['USB\\CURRENT']
        self.data['latest']['network']['values']['device_id'] = 'USB\\CURRENT'
        device['timestamp'] = (self.at-timedelta(seconds=33)).isoformat()
        rejected = sample_state(self.data, 'network', self.at)
        self.assertFalse(rejected['current'])
        self.assertEqual(rejected['values']['signal'], '75%')
        self.assertEqual(assess(self.data, self.at)['state'], 'unknown')


class EpisodeTests(unittest.TestCase):
    def test_stable_observations_compress_and_recovery_creates_episode(self):
        with closing(sqlite3.connect(':memory:')) as db:
            memory = EpisodeMemory(db)
            at = datetime(2026, 1, 1, tzinfo=timezone.utc)
            healthy = {'state':'healthy', 'reason':'USB ready; Wi-Fi associated'}
            for i in range(100):
                self.assertEqual(memory.observe((at+timedelta(seconds=i)).isoformat(),healthy), i == 0)
            rows = memory.recent()
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['samples'],100)
            self.assertIsNone(rows[0]['ended'])
            error = {'state':'degraded','reason':'Wi-Fi collector failed'}
            failed = (at+timedelta(seconds=100)).isoformat()
            recovered = (at+timedelta(seconds=101)).isoformat()
            self.assertTrue(memory.observe(failed,error))
            self.assertTrue(memory.observe(recovered,healthy))
            rows = memory.recent()
            self.assertEqual([row['state'] for row in rows],['healthy','degraded','healthy'])
            self.assertEqual(rows[1]['ended'],recovered)
            self.assertEqual(rows[2]['ended'],failed)

    def test_restart_marks_interruption_without_inventing_gap_continuity(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'episodes.db'
            state = {'state':'healthy','reason':'associated'}
            with closing(sqlite3.connect(path)) as db:
                memory = EpisodeMemory(db)
                memory.observe('2026-01-01T00:00:00+00:00',state)
                memory.observe('2026-01-01T00:00:10+00:00',state)
                db.commit()
            with closing(sqlite3.connect(path)) as db:
                restarted = EpisodeMemory(db)
                row = restarted.recent()[0]
                self.assertEqual(row['interrupted'],1)
                self.assertEqual(row['ended'],'2026-01-01T00:00:10+00:00')
                restarted.observe('2026-01-01T02:00:00+00:00',state)
                self.assertEqual(len(restarted.recent()),2)
                self.assertEqual(restarted.recent()[0]['samples'],1)

    def test_backward_timestamp_does_not_rewrite_episode(self):
        with closing(sqlite3.connect(':memory:')) as db:
            memory = EpisodeMemory(db)
            memory.observe('2026-01-01T00:01:00+00:00',{'state':'healthy','reason':'associated'})
            before = memory.recent()
            self.assertFalse(memory.observe('2026-01-01T00:00:59+00:00',{'state':'degraded','reason':'old failure'}))
            self.assertEqual(memory.recent(),before)


class OrganismUiTests(unittest.TestCase):
    def test_replaced_or_stale_usb_marks_network_as_last_known(self):
        from app import ObserverApp
        class FakeObserver:
            def __init__(self):
                self.data = snapshot()
                self.data['latest']['device']['values']['device_ids'] = ['USB\\CURRENT']
                self.data['latest']['network']['values']['device_id'] = 'USB\\CURRENT'
            def start(self): pass
            def close(self): pass
            def snapshot(self):
                data = deepcopy(self.data)
                data['organism'] = assess(data)
                return data
        async def run():
            observer = FakeObserver()
            app = ObserverApp(observer=observer)
            async with app.run_test(size=(120,50)) as pilot:
                await pilot.pause(.05)
                self.assertIn('Healthy',str(app.query_one('#status').render()))
                device = observer.data['latest']['device']
                device['values']['device_ids'] = ['USB\\REPLACEMENT']
                app.refresh_view()
                self.assertIn('Unknown',str(app.query_one('#status').render()))
                environment = str(app.query_one('#environment').render())
                self.assertIn('test-network · last known',environment)
                self.assertIn('75% · last known',environment)
                self.assertNotIn('Current observation',environment)
                device['values']['device_ids'] = ['USB\\CURRENT']
                device['timestamp'] = (datetime.now(timezone.utc)-timedelta(seconds=33)).isoformat()
                app.refresh_view()
                self.assertIn('Unknown',str(app.query_one('#status').render()))
                self.assertIn('test-network · last known',str(app.query_one('#environment').render()))
        asyncio.run(run())

    def test_network_failure_immediately_labels_last_known_and_health(self):
        from app import ObserverApp
        class FakeObserver:
            def __init__(self): self.data = snapshot()
            def start(self): pass
            def close(self): pass
            def snapshot(self):
                data = deepcopy(self.data)
                data['organism'] = assess(data)
                return data
        async def run():
            observer = FakeObserver()
            app = ObserverApp(observer=observer)
            async with app.run_test(size=(120,50)) as pilot:
                await pilot.pause(.05)
                self.assertIn('Healthy',str(app.query_one('#status').render()))
                observer.data['health']['network']['error'] = 'native WLAN failed'
                app.refresh_view()
                status = str(app.query_one('#status').render())
                environment = str(app.query_one('#environment').render())
                self.assertIn('Degraded',status)
                self.assertNotIn('Healthy',status)
                self.assertIn('native WLAN failed',environment)
                self.assertIn('test-network · last known',environment)
                self.assertIn('75% · last known',environment)
                observer.data['health']['network']['error'] = None
                observer.data['latest']['device']['values']['pnp_problem_code'] = 22
                app.refresh_view()
                status = str(app.query_one('#status').render())
                self.assertIn('Degraded',status)
                self.assertIn('problem 22',status)
                observer.data['latest']['device']['values']['device_count'] = 0
                app.refresh_view()
                self.assertIn('Disconnected',str(app.query_one('#status').render()))
                self.assertNotIn('test-network',str(app.query_one('#environment').render()))
        asyncio.run(run())


class ScopedNotificationsTests(unittest.TestCase):
    def test_known_guid_ignores_unrelated_network_and_device_invalidates_mapping(self):
        from model import Observer
        with tempfile.TemporaryDirectory() as folder:
            observer = Observer(Path(folder)/'db',notifications=False)
            try:
                observer.latest['network'] = {'values':{'interface_guid':GUID}}
                observer._notify('network','unrelated',OTHER_GUID)
                self.assertFalse(any(event.is_set() for event in observer.wake.values()))
                self.assertIsNone(observer.schedules['network'].pending_notification)
                observer._notify('network','matching',GUID.upper())
                self.assertTrue(observer.wake['network'].is_set())
                self.assertFalse(observer.wake['device'].is_set())
                for event in observer.wake.values(): event.clear()
                with patch('telemetry.invalidate_network_identity') as invalidate:
                    observer._notify('device','removed',None)
                    invalidate.assert_called_once_with()
                self.assertTrue(all(event.is_set() for event in observer.wake.values()))
            finally:
                observer.close()

    def test_unknown_guid_refreshes_are_coalesced_by_minimum_gap(self):
        from model import Observer
        with tempfile.TemporaryDirectory() as folder, patch('model.time.monotonic',return_value=100):
            observer = Observer(Path(folder)/'db',notifications=False)
            try:
                schedule = observer.schedules['network']
                schedule.sampled(100)
                with patch('model.time.monotonic',return_value=100.1):
                    observer._notify('network','unknown mapping',OTHER_GUID)
                with patch('model.time.monotonic',return_value=100.2):
                    observer._notify('network','coalesced',OTHER_GUID)
                self.assertEqual(schedule.pending_notification,100.1)
                self.assertEqual(schedule.next_deadline(100.2),102)
            finally:
                observer.close()


if __name__ == '__main__':
    unittest.main()
