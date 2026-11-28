"""Pure observation scheduling shared by collectors and synthetic evaluation."""
import math


def seconds(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{name} must be finite seconds')
    return float(value)


class ObservationSchedule:
    """Coalesce notifications until the next feasible collection start.

    The owner supplies monotonic times and serializes access. A wake event merely
    causes deadline recalculation; only notify() represents an OS notification.
    """
    def __init__(self, interval=15.0, minimum_gap=2.0, start=0.0):
        self.minimum_gap = seconds(minimum_gap, 'minimum_gap')
        if self.minimum_gap < 0:
            raise ValueError('minimum_gap cannot be negative')
        self.start = seconds(start, 'start')
        self.last_start = None
        self.pending_notification = None
        self.observation_deadline = None
        self.set_interval(interval)

    def set_interval(self, interval):
        interval = seconds(interval, 'interval')
        if interval <= 0:
            raise ValueError('interval must be positive')
        self.interval = interval

    def notify(self, now):
        now = seconds(now, 'notification time')
        if self.pending_notification is None or now < self.pending_notification:
            self.pending_notification = now

    def set_observation_deadline(self, when):
        """Request a timed observation without fabricating an OS notification.

        A forecast owner may replace or clear this request after resolving its
        pending prediction. Early regular/notification collections leave it in
        place; the minimum collection-start separation still takes precedence.
        """
        self.observation_deadline = None if when is None else seconds(when, 'observation deadline')

    def next_deadline(self, now):
        seconds(now, 'now')
        if self.last_start is None:
            return self.start
        earliest = self.last_start + self.minimum_gap
        deadline = max(earliest, self.last_start + self.interval)
        if self.pending_notification is not None:
            deadline = min(deadline, max(earliest, self.pending_notification))
        if self.observation_deadline is not None:
            deadline = min(deadline, max(earliest, self.observation_deadline))
        return deadline

    def sampled(self, start, interval=None):
        start = seconds(start, 'sample start')
        if self.last_start is not None and start < self.last_start + self.minimum_gap - 1e-9:
            raise ValueError('collection starts violate minimum separation')
        if start < self.start:
            raise ValueError('collection precedes scheduler start')
        self.last_start = start
        if interval is not None:
            self.set_interval(interval)
        if self.observation_deadline is not None and start >= self.observation_deadline:
            self.observation_deadline = None
        consumed = self.pending_notification
        if consumed is not None and consumed <= start:
            self.pending_notification = None
            return consumed
        return None
