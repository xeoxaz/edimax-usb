"""Matched synthetic event evaluation using the production scheduler and policy.

Truth events alternate a binary device state. Synthetic measurements read the
state at collection completion; actual OS calls may observe it at an earlier
point. This models sampling/notifications, not hardware or real CPU/delivery cost.
"""
import json
import math

from policy import AttentionPolicy
from scheduling import ObservationSchedule


def run(trace, duration, adaptive, *, notification_delay=0.0, missed_notifications=(), collection_cost_ms=0.0):
    if not math.isfinite(duration) or duration < 0:
        raise ValueError('duration must be finite and nonnegative')
    if not math.isfinite(notification_delay) or notification_delay < 0:
        raise ValueError('notification_delay must be finite and nonnegative')
    if not math.isfinite(collection_cost_ms) or collection_cost_ms < 0:
        raise ValueError('collection_cost_ms must be finite and nonnegative')
    trace = list(trace)
    if any(not math.isfinite(t) or t < 0 for t in trace) or trace != sorted(trace):
        raise ValueError('trace must contain sorted finite nonnegative event times')
    missed = set(missed_notifications)
    if any(type(index) is not int or index < 0 or index >= len(trace) for index in missed):
        raise ValueError('missed notification indices must identify trace events')
    events = [(index, float(t)) for index, t in enumerate(trace) if t <= duration]
    callbacks = [(t + notification_delay, index) for index, t in events if index not in missed]
    schedule = ObservationSchedule()
    policy = AttentionPolicy()
    event_index = callback_index = 0
    state = 1
    last_observed = None
    pending_callbacks = []
    callback_delays = []
    detections = {}
    sample_starts = []
    completions = []
    observation_delays = []
    actions = []
    now = 0.0
    in_flight = None
    latest_event = None
    while True:
        event_at = events[event_index][1] if event_index < len(events) else math.inf
        callback_at = callbacks[callback_index][0] if callback_index < len(callbacks) else math.inf
        completion_at = in_flight['completion'] if in_flight is not None else math.inf
        sample_at = schedule.next_deadline(now) if in_flight is None else math.inf
        now = min(event_at, callback_at, sample_at, completion_at)
        if now > duration:
            break
        # At equal times, update truth and callbacks before completing a query.
        # Callbacks received during a query remain queued for the next start.
        while event_index < len(events) and events[event_index][1] <= now:
            latest_event, _ = events[event_index]
            state = 1 - state
            event_index += 1
        while callback_index < len(callbacks) and callbacks[callback_index][0] <= now:
            delivered, index = callbacks[callback_index]
            schedule.notify(delivered)
            pending_callbacks.append((delivered, index))
            callback_index += 1
        if in_flight is not None and completion_at <= now:
            started = in_flight['start']
            callback_delays.extend(started - delivered for delivered, _ in in_flight['callbacks'])
            observation_delays.extend(now - delivered for delivered, _ in in_flight['callbacks'])
            if last_observed is not None and state != last_observed and latest_event is not None:
                detections[latest_event] = now - trace[latest_event]
            last_observed = state
            # Runtime records collection completion, then evaluates the policy
            # using the collection's monotonic start for its schedule history.
            result = policy.observe(state, 0, None, in_flight['trigger'] is not None, started,
                                    cpu_ms=0.0, wall_ms=collection_cost_ms)
            interval = result['interval'] if adaptive else 15.0
            schedule.set_interval(interval)
            completions.append(now)
            actions.append({'sample_s': started, 'decision_s': now, 'interval_s': interval,
                            'reason': result['reason'] if adaptive else 'Fixed 15-second baseline'})
            in_flight = None
        if in_flight is None and schedule.next_deadline(now) <= now:
            trigger = schedule.sampled(now)
            sample_starts.append(now)
            in_flight = {'start': now, 'completion': now + collection_cost_ms / 1000,
                         'trigger': trigger, 'callbacks': pending_callbacks}
            pending_callbacks = []

    delays = list(detections.values())
    unfinished_callbacks = len(in_flight['callbacks']) if in_flight is not None else 0
    return {'samples': len(completions), 'completed_samples': len(completions),
            'sample_starts': len(sample_starts), 'sample_times_s': sample_starts,
            'completion_times_s': completions, 'in_flight_samples': int(in_flight is not None),
            'sample_times_definition': 'sample_times_s are starts; only completion_times_s produce observations',
            'actions': actions,
            'event_count': len(events), 'delivered_notifications': callback_index,
            'serviced_notifications': len(callback_delays),
            'unserviced_notifications': len(pending_callbacks) + unfinished_callbacks,
            'callback_to_sample_mean_s': sum(callback_delays) / len(callback_delays) if callback_delays else None,
            'callback_to_sample_definition': 'Notification receipt to collection start, for completed collections only',
            'callback_to_observation_mean_s': sum(observation_delays) / len(observation_delays) if observation_delays else None,
            'detected_synthetic_changes': len(detections),
            'missed_synthetic_changes': len(events) - len(detections),
            'event_to_sample_mean_s': sum(delays) / len(delays) if delays else None,
            'event_to_sample_max_s': max(delays) if delays else None,
            'event_to_sample_definition': 'Truth event to first completed changed-state observation',
            'missed_physical_events': 'unknown', 'simulated': True,
            'scope': 'Synthetic completion-time state; first completed sample establishes baseline; hidden intermediate changes cannot be recovered'}


if __name__ == '__main__':
    trace = [27.0, 64.0, 104.0, 155.0]
    scenarios = {}
    for name, options in [('ideal', {}), ('delayed', {'notification_delay': 4.0}),
                          ('missed', {'missed_notifications': (1, 2)})]:
        scenarios[name] = {'baseline': run(trace, 240.0, False, **options),
                           'adaptive': run(trace, 240.0, True, **options)}
    print(json.dumps({'description': 'Synthetic matched traces, not a hardware or causal-benefit claim',
                      'trace_s': trace, 'scenarios': scenarios}, indent=2))
