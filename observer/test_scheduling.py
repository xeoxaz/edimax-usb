import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scheduling import ObservationSchedule
from evaluate_synthetic import run
from policy import AttentionPolicy


class SchedulingTests(unittest.TestCase):
    def test_dense_notifications_coalesce_at_next_feasible_start(self):
        scheduler = ObservationSchedule()
        self.assertEqual(scheduler.next_deadline(0), 0)
        self.assertIsNone(scheduler.sampled(0))
        for now in (.1, .2, .3):
            scheduler.notify(now)
            self.assertEqual(scheduler.next_deadline(now), 2)
        self.assertEqual(scheduler.sampled(2), .1)
        self.assertEqual(scheduler.next_deadline(2), 17)

    def test_policy_update_recalculates_without_spurious_notification(self):
        scheduler = ObservationSchedule(start=100)
        scheduler.sampled(100)
        scheduler.set_interval(6)
        self.assertEqual(scheduler.next_deadline(101), 106)
        scheduler.set_interval(3)
        self.assertEqual(scheduler.next_deadline(102), 103)
        self.assertIsNone(scheduler.sampled(103))

    def test_notification_during_collection_is_preserved(self):
        scheduler = ObservationSchedule()
        scheduler.sampled(0)
        scheduler.notify(.5)
        scheduler.set_interval(6)
        self.assertEqual(scheduler.next_deadline(1), 2)
        self.assertEqual(scheduler.sampled(2), .5)
        self.assertEqual(scheduler.next_deadline(2), 8)

    def test_early_poll_preserves_forecast_observation_deadline(self):
        scheduler = ObservationSchedule()
        scheduler.sampled(0)
        scheduler.set_observation_deadline(30.2)
        self.assertEqual(scheduler.next_deadline(1), 15)
        scheduler.sampled(15)
        self.assertEqual(scheduler.observation_deadline, 30.2)
        self.assertEqual(scheduler.next_deadline(15), 30)
        scheduler.sampled(30)
        self.assertEqual(scheduler.observation_deadline, 30.2)
        self.assertEqual(scheduler.next_deadline(30), 32)

    def test_forecast_deadline_does_not_become_notification(self):
        scheduler = ObservationSchedule()
        scheduler.sampled(0)
        scheduler.set_observation_deadline(5)
        self.assertEqual(scheduler.next_deadline(0), 5)
        self.assertIsNone(scheduler.sampled(5))
        self.assertIsNone(scheduler.observation_deadline)
        self.assertIsNone(scheduler.pending_notification)
        self.assertEqual(scheduler.next_deadline(5), 20)

    def test_forecast_deadline_respects_minimum_gap_and_can_be_reset(self):
        scheduler = ObservationSchedule()
        scheduler.sampled(10)
        scheduler.set_observation_deadline(10.1)
        self.assertEqual(scheduler.next_deadline(10), 12)
        scheduler.set_observation_deadline(18)
        self.assertEqual(scheduler.next_deadline(10), 18)
        scheduler.set_observation_deadline(None)
        self.assertEqual(scheduler.next_deadline(10), 25)
        with self.assertRaises(ValueError):
            scheduler.set_observation_deadline(float('nan'))

    def test_notification_and_forecast_deadlines_are_consumed_independently(self):
        scheduler = ObservationSchedule()
        scheduler.sampled(0)
        scheduler.set_observation_deadline(8)
        scheduler.notify(3)
        self.assertEqual(scheduler.sampled(3), 3)
        self.assertEqual(scheduler.observation_deadline, 8)
        self.assertEqual(scheduler.next_deadline(3), 8)
        self.assertIsNone(scheduler.sampled(8))
        self.assertIsNone(scheduler.observation_deadline)

    def test_minimum_gap_validation_and_arbitrary_test_interval(self):
        scheduler = ObservationSchedule(.02, minimum_gap=0)
        scheduler.sampled(0)
        self.assertEqual(scheduler.next_deadline(0), .02)
        with self.assertRaises(ValueError):
            ObservationSchedule(interval=0)
        scheduler = ObservationSchedule()
        scheduler.sampled(0)
        with self.assertRaises(ValueError):
            scheduler.sampled(1)

    def test_dense_evaluator_has_no_future_or_phantom_delays(self):
        result = run([.1, .2, .3], 3, False)
        self.assertEqual(result['sample_times_s'], [0, 2])
        self.assertEqual(result['serviced_notifications'], 3)
        self.assertAlmostEqual(result['callback_to_sample_mean_s'], 1.8)
        self.assertEqual(result['detected_synthetic_changes'], 1)
        self.assertEqual(result['missed_synthetic_changes'], 2)
        short = run([.1, .2, .3], 1, False)
        self.assertEqual(short['samples'], 1)
        self.assertIsNone(short['callback_to_sample_mean_s'])
        self.assertEqual(short['unserviced_notifications'], 3)

    def test_first_simulated_action_matches_production_core(self):
        production = AttentionPolicy()
        production.observe(1, 0, None, False, 0)
        expected = production.observe(0, 0, None, True, 10)['interval']
        result = run([10], 11, True)
        self.assertEqual(result['actions'][-1]['interval_s'], expected)
        self.assertEqual(expected, 6)

    def test_missed_and_delayed_notifications_use_real_synthetic_truth(self):
        missed = run([1, 2], 16, False, missed_notifications=(0, 1))
        self.assertEqual(missed['sample_times_s'], [0, 15])
        self.assertEqual(missed['missed_synthetic_changes'], 2)
        self.assertEqual(missed['delivered_notifications'], 0)
        delayed = run([10], 20, False, notification_delay=3)
        self.assertEqual(delayed['event_to_sample_mean_s'], 3)
        self.assertEqual(delayed['callback_to_sample_mean_s'], 0)

    def test_slow_collection_never_overlaps_or_invents_after_end_sample(self):
        result = run([.1, .2, .3], 3, True, collection_cost_ms=2500)
        self.assertEqual(result['sample_times_s'], [0, 2.5])
        self.assertEqual(result['completion_times_s'], [2.5])
        self.assertEqual(result['samples'], 1)
        self.assertEqual(result['sample_starts'], 2)
        self.assertEqual(result['in_flight_samples'], 1)
        self.assertEqual(len(result['actions']), 1)
        self.assertTrue(all(row['interval_s'] == 15 for row in result['actions']))
        self.assertIsNone(result['callback_to_sample_mean_s'])
        self.assertEqual(result['unserviced_notifications'], 3)
        self.assertEqual(result['detected_synthetic_changes'], 0)

    def test_changes_during_collection_are_observed_only_at_completion(self):
        result = run([1, 3], 6, False, collection_cost_ms=2500)
        self.assertEqual(result['sample_times_s'], [0, 2.5, 5])
        self.assertEqual(result['completion_times_s'], [2.5, 5])
        # Event 1 occurred before the initial baseline. Event 3 happens during
        # the second query and is first observed at its completion at time 5.
        self.assertEqual(result['detected_synthetic_changes'], 1)
        self.assertEqual(result['missed_synthetic_changes'], 1)
        self.assertEqual(result['event_to_sample_mean_s'], 2)
        self.assertEqual(result['actions'][1]['decision_s'], 5)
        self.assertEqual(result['serviced_notifications'], 1)
        self.assertEqual(result['unserviced_notifications'], 1)
        self.assertEqual(result['callback_to_sample_mean_s'], 1.5)
        self.assertEqual(result['callback_to_observation_mean_s'], 4)

    def test_no_outcome_if_first_query_finishes_after_run(self):
        result = run([.1], 1, True, collection_cost_ms=2000)
        self.assertEqual(result['sample_times_s'], [0])
        self.assertEqual(result['completion_times_s'], [])
        self.assertEqual(result['samples'], 0)
        self.assertEqual(result['actions'], [])
        self.assertEqual(result['detected_synthetic_changes'], 0)
        self.assertEqual(result['unserviced_notifications'], 1)

    def test_invalid_trace_rejected(self):
        for trace in ([2, 1], [-1], [float('nan')]):
            with self.assertRaises(ValueError):
                run(trace, 10, True)


if __name__ == '__main__':
    unittest.main()
