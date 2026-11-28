import sqlite3
import json
import sys
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from policy import AttentionPolicy, ExperiencePolicy
from evaluate_synthetic import run


class PolicyTests(unittest.TestCase):
    def test_policy_records_and_recovers(self):
        with closing(sqlite3.connect(':memory:')) as db:
            policy = ExperiencePolicy(db)
            first = policy.observe('2026-01-01T00:00:00+00:00', {'device_count': 1}, None, .1, 1., None, mono=0)
            self.assertEqual(first['interval'], 15)
            changed = policy.observe('2026-01-01T00:00:10+00:00', {'device_count': 0}, None, .2, 2., 20, mono=10)
            self.assertEqual(changed['interval'], 6)
            self.assertIn('unverified', changed['status'])
            policy.observe('2026-01-01T00:00:50+00:00', {'device_count': 0}, None, .1, 1., None, mono=50)
            self.assertEqual(policy.action, 15)
            self.assertEqual(db.execute('SELECT count(*) FROM policy_outcomes').fetchone()[0], 2)
            self.assertEqual(db.execute('SELECT count(*) FROM action_estimates').fetchone()[0], 3)
            self.assertEqual(db.execute('SELECT actual_gap_s FROM policy_outcomes ORDER BY id').fetchone()[0], 10)
            context = json.loads(db.execute('SELECT observed_json FROM policy_outcomes LIMIT 1').fetchone()[0])
            self.assertEqual(context['prediction_table'], 'forecast_predictions_v2')

    def test_observed_history_changes_attention_choice(self):
        policy = AttentionPolicy()
        policy.observe(1, 0, None, False, 0)
        first = policy.observe(0, 0, None, True, 10)
        self.assertEqual(first['interval'], 6)
        second = policy.observe(1, 0, None, False, 16)
        self.assertEqual(second['interval'], 3)
        self.assertEqual(second['recent_changes'], 2)
        self.assertIn('2 changes', second['reason'])
        for now in (19, 22, 25):
            stable = policy.observe(1, 0, None, False, now)
        self.assertEqual(stable['interval'], 15)
        self.assertEqual(stable['attention_state'], 'settled')

    def test_notifications_cannot_extend_investigation_forever(self):
        policy = AttentionPolicy()
        policy.observe(1, 0, None, False, 0)
        policy.observe(0, 0, None, True, 2)
        for now in range(4, 32, 2):
            result = policy.observe((now // 2) % 2, 0, None, True, now)
            self.assertLessEqual(result['investigation_remaining_s'], 32 - now)
        result = policy.observe(1, 0, None, True, 32)
        self.assertEqual(result['interval'], 15)
        self.assertEqual(result['attention_state'], 'cooldown')
        self.assertEqual(policy.observe(0, 0, None, True, 60)['interval'], 15)

    def test_cost_and_collector_failures_return_to_baseline(self):
        expensive = AttentionPolicy()
        result = expensive.observe(1, 0, None, True, 0, cpu_ms=10, wall_ms=100)
        self.assertEqual(result['interval'], 15)
        self.assertEqual(result['attention_state'], 'budget-limited')
        normal = AttentionPolicy()
        normal.observe(1, 0, None, True, 0)
        failed = normal.observe(None, None, 'sensor failed', False, 6)
        self.assertEqual(failed['interval'], 15)
        self.assertEqual(failed['attention_state'], 'unknown')
        self.assertEqual(normal.observe(1, 0, None, False, 21)['interval'], 6)

    def test_history_is_bounded_and_restart_does_not_restore_deadlines(self):
        with closing(sqlite3.connect(':memory:')) as db:
            policy = ExperiencePolicy(db)
            for i in range(30):
                policy.observe(f'time-{i}', {'device_count': i % 2}, None, .1, 1, None, mono=i * 15)
            db.commit()
            self.assertEqual(len(policy.core.history), AttentionPolicy.WINDOW)
            restarted = ExperiencePolicy(db)
            self.assertEqual(list(restarted.core.history), list(policy.core.history))
            self.assertEqual(restarted.action, 15)
            self.assertIsNone(restarted.core.episode_until)
            self.assertIsNone(restarted.core.last_value)
            self.assertIsNone(restarted.decision)

    def test_clock_regression_rejected(self):
        policy = AttentionPolicy()
        policy.observe(1, 0, None, False, 10)
        with self.assertRaises(ValueError):
            policy.observe(1, 0, None, False, 9)

    def test_synthetic_comparison_is_labeled(self):
        fixed = run([27., 64., 104., 155.], 240., False)
        adaptive = run([27., 64., 104., 155.], 240., True)
        self.assertTrue(fixed['simulated'])
        self.assertEqual(adaptive['missed_physical_events'], 'unknown')
        self.assertEqual(fixed['detected_synthetic_changes'], 4)
        self.assertEqual(adaptive['detected_synthetic_changes'], 4)
        self.assertGreater(adaptive['samples'], fixed['samples'])


if __name__ == '__main__':
    unittest.main()
