"""Outcome-informed bounded attention, with explicit observational limits."""
from collections import deque
import json
import math
import time


class AttentionPolicy:
    """Pure decision core; live recording and simulation use the same decisions.

    Recent observed changes select attention intensity. This is an explainable
    bounded heuristic using experience, not an experimentally proven best policy.
    Monotonic episode deadlines are deliberately never persisted across restarts.
    """
    ACTIONS = (3.0, 6.0, 15.0)
    WINDOW = 20
    EPISODE_SECONDS = 30.0
    COOLDOWN_SECONDS = 60.0
    STABLE_SAMPLES = 3

    def __init__(self, history=None):
        self.history = deque(maxlen=self.WINDOW)
        for item in (history or [])[-self.WINDOW:]:
            if (isinstance(item, dict) and item.get('changed') in (0, 1, None)
                    and type(item.get('error')) is bool):
                self.history.append(item)
        self.action = 15.0
        self.last_value = None
        self.last_problem = None
        self.last_mono = None
        self.last_error = False
        self.episode_until = None
        self.cooldown_until = 0.0
        self.stable_samples = 0
        self.summary = {}

    def observe(self, value, problem, error, notified, now, cpu_ms=0.0, wall_ms=0.0):
        if not math.isfinite(now) or (self.last_mono is not None and now < self.last_mono):
            raise ValueError('attention clock must be finite and monotonic')
        valid = type(value) is int and value in (0, 1) and not error
        changed = None if not valid or self.last_value is None else int(value != self.last_value)
        problem_changed = (valid and problem is not None and self.last_problem is not None
                           and problem != self.last_problem)
        recovered = valid and self.last_error
        observed_change = changed == 1 or problem_changed
        self.history.append({'changed': int(observed_change) if changed is not None else None,
                             'error': bool(error) or not valid,
                             'cpu_ms': self._cost(cpu_ms), 'wall_ms': self._cost(wall_ms)})
        recent_changes = sum(item['changed'] == 1 for item in self.history)
        costs = list(self.history)[-5:]
        expensive = self._mean(costs, 'wall_ms') > 50 or self._mean(costs, 'cpu_ms') > 5
        if observed_change or notified or recovered:
            self.stable_samples = 0
        elif valid:
            self.stable_samples += 1

        if self.episode_until is not None and now >= self.episode_until:
            self.episode_until = None
            self.cooldown_until = max(self.cooldown_until, now + self.COOLDOWN_SECONDS)
        if error or not valid:
            self.episode_until = None
            self.action = 15.0
            state, reason = 'unknown', 'Invalid or failed sensor; use the 15-second recovery baseline'
        elif expensive:
            self.episode_until = None
            self.cooldown_until = max(self.cooldown_until, now + self.COOLDOWN_SECONDS)
            self.action = 15.0
            state, reason = 'budget-limited', 'Recent collector cost exceeds the attention budget; use baseline'
        elif now < self.cooldown_until:
            self.action = 15.0
            state, reason = 'cooldown', 'Investigation budget exhausted; notifications still wake bounded observations'
        else:
            if self.episode_until is None and (observed_change or notified or recovered):
                self.episode_until = now + self.EPISODE_SECONDS
            if self.episode_until is not None and self.stable_samples >= self.STABLE_SAMPLES:
                self.episode_until = None
                self.cooldown_until = now + self.COOLDOWN_SECONDS
            if self.episode_until is None:
                self.action = 15.0
                state, reason = 'settled', 'Stable observations; conserve effort with the 15-second baseline'
            else:
                self.action = 3.0 if recent_changes >= 2 else 6.0
                state = 'investigating'
                reason = (f'{recent_changes} changes in the last {len(self.history)} observations; '
                          f'bounded {self.action:.0f}-second investigation')

        self.last_mono = now
        self.last_value = value if valid else None
        self.last_problem = problem if valid else None
        self.last_error = bool(error) or not valid
        self.summary = {'interval': self.action, 'reason': reason, 'attention_state': state,
                        'recent_changes': recent_changes, 'history_samples': len(self.history),
                        'stable_samples': self.stable_samples,
                        'investigation_remaining_s': max(0.0, (self.episode_until or now) - now),
                        'cooldown_remaining_s': max(0.0, self.cooldown_until - now),
                        'baseline_interval': 15.0,
                        'objective': 'Detect meaningful changes promptly while bounding observation cost',
                        'status': 'Outcome-informed heuristic; causal benefit unverified'}
        return dict(self.summary)

    @staticmethod
    def _cost(value):
        return float(value) if isinstance(value, (float, int)) and math.isfinite(value) and value >= 0 else None

    @staticmethod
    def _mean(rows, key):
        values = [row.get(key) for row in rows if isinstance(row.get(key), (int, float))]
        return sum(values) / len(values) if values else 0.0


class ExperiencePolicy:
    ACTIONS = AttentionPolicy.ACTIONS

    def __init__(self, db):
        self.db = db
        self.action = 15.0
        self.decision = None
        self.summary = {}
        self.last_mono = None
        self.last_value = None
        db.execute('CREATE TABLE IF NOT EXISTS policy_decisions (id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, observation_json TEXT NOT NULL, interval_s REAL NOT NULL, reason TEXT NOT NULL, policy_version TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS policy_outcomes (id INTEGER PRIMARY KEY, decision_id INTEGER NOT NULL, timestamp TEXT NOT NULL, observed_json TEXT NOT NULL, cpu_ms REAL, wall_ms REAL, notification_delay_ms REAL, changed INTEGER, error TEXT, actual_gap_s REAL, FOREIGN KEY(decision_id) REFERENCES policy_decisions(id))')
        db.execute('CREATE INDEX IF NOT EXISTS policy_outcome_decision ON policy_outcomes(decision_id,id)')
        db.execute('CREATE TABLE IF NOT EXISTS action_estimates (interval_s REAL PRIMARY KEY, samples INTEGER NOT NULL, cpu_ms REAL, wall_ms REAL, notifications INTEGER NOT NULL, notification_delay_ms REAL, errors INTEGER NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS attention_state (version TEXT PRIMARY KEY, history_json TEXT NOT NULL)')
        row = db.execute("SELECT history_json FROM attention_state WHERE version='attention-v2'").fetchone()
        self.core = AttentionPolicy(json.loads(row[0]) if row else None)

    def _choose(self, stamp, context, interval, reason):
        if interval not in self.ACTIONS:
            raise ValueError('unapproved interval')
        cursor = self.db.execute('INSERT INTO policy_decisions(timestamp,observation_json,interval_s,reason,policy_version) VALUES(?,?,?,?,?)',
                                 (stamp, json.dumps(context), interval, reason, 'attention-v2'))
        self.decision = cursor.lastrowid
        self.action = interval

    def observe(self, stamp, values, error, cpu_ms, wall_ms, notification_delay_ms, mono=None, prediction_id=None):
        mono = time.monotonic() if mono is None else mono
        context = {'device_count': None if error else values.get('device_count'),
                   'pnp_problem_code': None if error else values.get('pnp_problem_code'),
                   'notification_received': notification_delay_ms is not None,
                   'collector_error': bool(error), 'preceding_prediction_id': prediction_id,
                   'prediction_table': 'forecast_predictions_v2'}
        current = context['device_count']
        gap = None if self.last_mono is None else mono - self.last_mono
        changed = None if current is None or self.last_value is None else int(current != self.last_value)
        if self.decision is not None:
            self.db.execute('INSERT INTO policy_outcomes(decision_id,timestamp,observed_json,cpu_ms,wall_ms,notification_delay_ms,changed,error,actual_gap_s) VALUES(?,?,?,?,?,?,?,?,?)',
                            (self.decision, stamp, json.dumps(context), cpu_ms, wall_ms, notification_delay_ms, changed, error, gap))
        result = self.core.observe(current, context['pnp_problem_code'], error,
                                   notification_delay_ms is not None, mono, cpu_ms, wall_ms)
        self.last_mono = mono
        self.last_value = current if type(current) is int and current in (0, 1) else None
        context.update(attention_state=result['attention_state'], recent_changes=result['recent_changes'])
        if (self.decision is None or result['interval'] != self.action
                or result['attention_state'] != self.summary.get('attention_state')):
            self._choose(stamp, context, result['interval'], result['reason'])
        self.db.execute('INSERT OR REPLACE INTO attention_state VALUES(?,?)',
                        ('attention-v2', json.dumps(list(self.core.history))))
        # Recent consequences are descriptive. Only v2 rows are comparable here;
        # historical alternating-policy results remain preserved in their tables.
        rows = self.db.execute('''SELECT d.interval_s,count(*),avg(o.cpu_ms),avg(o.wall_ms),
            count(o.notification_delay_ms),avg(o.notification_delay_ms),
            sum(CASE WHEN o.error IS NOT NULL THEN 1 ELSE 0 END)
            FROM (SELECT * FROM policy_outcomes ORDER BY id DESC LIMIT 200) o
            JOIN policy_decisions d ON d.id=o.decision_id WHERE d.policy_version='attention-v2'
            GROUP BY d.interval_s''').fetchall()
        indexed = {row[0]: row for row in rows}
        comparisons = {}
        for action in self.ACTIONS:
            row = indexed.get(action, (action, 0, None, None, 0, None, 0))
            self.db.execute('INSERT OR REPLACE INTO action_estimates VALUES(?,?,?,?,?,?,?)', row)
            comparisons[str(int(action))] = {'samples': row[1], 'cpu_ms': row[2], 'wall_ms': row[3],
                                              'notifications': row[4], 'notification_delay_ms': row[5], 'errors': row[6]}
        self.summary = {**result, 'decision_id': self.decision, 'comparisons': comparisons}
        return dict(self.summary)
