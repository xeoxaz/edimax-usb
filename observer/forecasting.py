"""Fixed-horizon binary forecasts with bounded, recent experience.

The target is an observed state 30 seconds after issue, with at most two seconds
of measurement lateness. Early samples are not outcomes; missed targets are
abandoned rather than interpolated. All database work belongs to the caller's
single writer transaction.
"""
import json
from datetime import datetime, timedelta, timezone


def timestamp(value):
    try:
        result = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    if result.tzinfo is None or result.utcoffset() is None:
        return None
    return result.astimezone(timezone.utc)


def mean(values):
    return sum(values) / len(values) if values else None


class BinaryForecast:
    HORIZON_S = 30.0
    TOLERANCE_S = 2.0
    WINDOW = 200
    RECENT_SCORES = 50
    SHIFT_WINDOW = 20

    def __init__(self, db, target):
        self.db = db
        self.target = target
        self.pending = None
        self.summary = {}
        self.last_stamp = None
        self.last_score = None
        self.scored_now = False
        self.last_abandoned_reason = None
        db.execute('''CREATE TABLE IF NOT EXISTS forecast_models_v2 (
            target TEXT PRIMARY KEY, revision INTEGER NOT NULL,
            transitions_json TEXT NOT NULL, horizon_s REAL NOT NULL,
            tolerance_s REAL NOT NULL)''')
        db.execute('''CREATE TABLE IF NOT EXISTS forecast_predictions_v2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT, target TEXT NOT NULL,
            created TEXT NOT NULL, target_time TEXT NOT NULL,
            horizon_s REAL NOT NULL, tolerance_s REAL NOT NULL,
            context INTEGER NOT NULL, probability REAL NOT NULL,
            baseline REAL NOT NULL, frequency_baseline REAL NOT NULL,
            evidence INTEGER NOT NULL, revision INTEGER NOT NULL,
            outcome_time TEXT, outcome INTEGER, brier REAL,
            baseline_brier REAL, frequency_brier REAL, actual_horizon_s REAL,
            abandoned_reason TEXT)''')
        db.execute('CREATE INDEX IF NOT EXISTS forecast_target_v2 ON forecast_predictions_v2(target,id)')
        db.execute('CREATE INDEX IF NOT EXISTS forecast_created_v2 ON forecast_predictions_v2(created)')
        row = db.execute('SELECT revision,transitions_json,horizon_s,tolerance_s FROM forecast_models_v2 WHERE target=?', (target,)).fetchone()
        self.revision = row[0] if row else 0
        self.transitions = json.loads(row[1]) if row else []
        if row and (row[2], row[3]) != (self.HORIZON_S, self.TOLERANCE_S):
            raise ValueError('Stored forecast timing does not match this model version')
        if not isinstance(self.transitions, list) or len(self.transitions) > self.WINDOW:
            raise ValueError('Invalid persisted forecast window')
        for pair in self.transitions:
            if not isinstance(pair, list) or len(pair) != 2 or any(type(value) is not int or value not in (0, 1) for value in pair):
                raise ValueError('Invalid persisted forecast transition')
        # Only this version and target are affected. Historical next-sample
        # forecasts and models remain untouched, including unresolved records.
        db.execute("UPDATE forecast_predictions_v2 SET outcome=-1,abandoned_reason='restart' WHERE target=? AND outcome IS NULL", (target,))

    def invalidate(self, reason='invalid_observation'):
        if self.pending:
            self.db.execute('UPDATE forecast_predictions_v2 SET outcome=-1,abandoned_reason=? WHERE id=? AND outcome IS NULL', (reason, self.pending['id']))
        self.pending = None
        self.summary = {}
        self.last_abandoned_reason = reason

    def _window(self):
        recent = self.transitions[-self.SHIFT_WINDOW:]
        earlier = self.transitions[:-self.SHIFT_WINDOW]
        changed = False
        if len(recent) >= 10 and len(earlier) >= 20:
            # A transparent change heuristic, not a calibrated significance test.
            recent_change = mean([int(x != y) for x, y in recent])
            earlier_change = mean([int(x != y) for x, y in earlier])
            recent_positive = mean([y for _, y in recent])
            earlier_positive = mean([y for _, y in earlier])
            changed = max(abs(recent_change-earlier_change), abs(recent_positive-earlier_positive)) >= .25
        return (recent if changed else self.transitions), changed

    @property
    def counts(self):
        window, _ = self._window()
        return {str(context): [sum(x == context and y == outcome for x, y in window) for outcome in (0, 1)] for context in (0, 1)}

    def _issue(self, stamp, value):
        window, changed = self._window()
        outcomes = [y for x, y in window if x == value]
        ones, n = sum(outcomes), len(outcomes)
        probability = (ones+1)/(n+2)
        frequency = (sum(y for _, y in window)+1)/(len(window)+2)
        target_time = (stamp+timedelta(seconds=self.HORIZON_S)).isoformat()
        created = stamp.isoformat()
        cursor = self.db.execute('''INSERT INTO forecast_predictions_v2
            (target,created,target_time,horizon_s,tolerance_s,context,probability,
             baseline,frequency_baseline,evidence,revision)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
            (self.target, created, target_time, self.HORIZON_S, self.TOLERANCE_S,
             value, probability, float(value), frequency, n, self.revision))
        self.pending = {'id': cursor.lastrowid, 'stamp': created, 'target_time': target_time,
                        'context': value, 'probability': probability, 'prob': probability,
                        'baseline': float(value), 'frequency': frequency, 'evidence': n,
                        'counts': [n-ones, ones], 'behavior_changed': changed,
                        'training_window': self.SHIFT_WINDOW if changed else self.WINDOW}

    def _score(self, stamp, value):
        pending = self.pending
        score = (pending['probability']-value)**2
        baseline = (pending['baseline']-value)**2
        actual_horizon = (stamp-timestamp(pending['stamp'])).total_seconds()
        cursor = self.db.execute('''UPDATE forecast_predictions_v2 SET
            outcome_time=?,outcome=?,brier=?,baseline_brier=?,frequency_brier=?,actual_horizon_s=?
            WHERE id=? AND outcome IS NULL''',
            (stamp.isoformat(), value, score, baseline, (pending['frequency']-value)**2,
             actual_horizon, pending['id']))
        if cursor.rowcount != 1:
            # A missing/pruned/otherwise resolved prediction is not training data.
            self.invalidate('prediction_unavailable')
            return
        self.transitions = (self.transitions+[[pending['context'], value]])[-self.WINDOW:]
        self.revision += 1
        self.db.execute('INSERT OR REPLACE INTO forecast_models_v2 VALUES(?,?,?,?,?)',
                        (self.target, self.revision, json.dumps(self.transitions), self.HORIZON_S, self.TOLERANCE_S))
        self.last_score = {'probability': pending['probability'], 'predicted_probability': pending['probability'],
                           'outcome': value, 'brier': score, 'baseline_brier': baseline,
                           'time': stamp.isoformat(), 'actual_horizon_s': actual_horizon}
        self.scored_now = True
        self.pending = None

    def _summary(self):
        p = self.pending
        if p is None:
            return None
        scored, brier, baseline, frequency, correct = self.db.execute('''SELECT
            count(*),avg(brier),avg(baseline_brier),avg(frequency_brier),
            sum(CASE WHEN (probability>=0.5)=outcome THEN 1 ELSE 0 END)
            FROM forecast_predictions_v2 WHERE target=? AND outcome IN (0,1)''', (self.target,)).fetchone()
        recent = self.db.execute('''SELECT brier,baseline_brier,(probability>=0.5)=outcome
            FROM forecast_predictions_v2 WHERE target=? AND outcome IN (0,1)
            ORDER BY id DESC LIMIT ?''', (self.target, self.RECENT_SCORES)).fetchall()
        zeros, ones = p['counts']
        n = p['evidence']
        self.summary = {
            'probability': p['probability'], 'context': p['context'], 'evidence': n,
            'counts': list(p['counts']), 'revision': self.revision, 'scored': scored,
            'accuracy': correct/scored if scored else None, 'brier': brier,
            'baseline_brier': baseline, 'frequency_brier': frequency, 'frequency_scored': scored,
            'uncertainty_sd': ((ones+1)*(zeros+1)/((n+2)**2*(n+3)))**.5,
            'last': self.last_score, 'scored_now': self.scored_now, 'horizon_s': self.HORIZON_S,
            'tolerance_s': self.TOLERANCE_S, 'target_time': p['target_time'],
            'recent_scored': len(recent), 'recent_brier': mean([row[0] for row in recent]),
            'recent_baseline_brier': mean([row[1] for row in recent]),
            'recent_accuracy': mean([row[2] for row in recent]),
            'behavior_changed': p['behavior_changed'], 'training_window': p['training_window'],
            'last_abandoned_reason': self.last_abandoned_reason,
            'status': 'recent behavior changed; short window, calibration unverified' if p['behavior_changed'] else
                      'insufficient evidence' if n < 20 else 'fixed-horizon forecast; calibration unverified',
            # Kept as display compatibility fields; forecasts no longer choose
            # an observation interval or activate the legacy scheduler.
            'interval': 15.0, 'decision': None,
            'transition_probability': 1-p['probability'] if p['context'] else p['probability'],
        }
        return dict(self.summary)

    def observe(self, stamp, value):
        self.scored_now = False
        instant = timestamp(stamp)
        if instant is None:
            self.invalidate('invalid_timestamp')
            return None
        if self.last_stamp is not None and instant <= self.last_stamp:
            if instant < self.last_stamp:
                self.invalidate('nonmonotonic_timestamp')
                return None
            # Duplicate timestamps cannot become independent outcomes.
            if type(value) is not int or value not in (0, 1):
                self.invalidate()
                return None
            return self._summary()
        self.last_stamp = instant
        if type(value) is not int or value not in (0, 1):
            self.invalidate()
            return None
        if self.pending:
            target = timestamp(self.pending['target_time'])
            lateness = (instant-target).total_seconds()
            if lateness > self.TOLERANCE_S:
                self.invalidate('target_missed')
            elif lateness >= 0:
                self._score(instant, value)
        if self.pending is None:
            self._issue(instant, value)
        return self._summary()
