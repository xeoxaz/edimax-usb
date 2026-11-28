"""Evidence-based health assessment and compact memory of observed episodes."""
from datetime import datetime, timezone


def sample_state(snapshot, source, at=None):
    at = at or datetime.now(timezone.utc)
    item = snapshot.get('latest', {}).get(source)
    error = snapshot.get('health', {}).get(source, {}).get('error')
    if not item:
        return {'values': {}, 'current': False, 'reason': error or 'No observation', 'timestamp': None}
    try:
        stamp = datetime.fromisoformat(item['timestamp'])
        age = (at - stamp).total_seconds()
        fresh = 0 <= age <= item['interval'] * 2 + 2
    except (ValueError, TypeError, KeyError):
        fresh = False
    reason = str(error) if error else '' if fresh else 'STALE observation'
    identity_current = True
    if source == 'network':
        device = sample_state(snapshot, 'device', at)
        identities = device['values'].get('device_ids')
        if not device['current'] or device['values'].get('device_count') != 1:
            identity_current = False
            reason = reason or 'Current USB identity is unavailable'
        elif identities is not None:
            observed = item['values'].get('device_id')
            if (len(identities) != 1 or not isinstance(observed, str)
                    or observed.casefold() != str(identities[0]).casefold()):
                identity_current = False
                reason = reason or 'WLAN observation belongs to a different or unverified USB identity'
    return {'values': item['values'], 'current': fresh and not reason,
            'reason': reason, 'timestamp': item['timestamp'], 'identity_current': identity_current}


def assess(snapshot, at=None):
    """Healthy means the observed USB/WLAN link, not Internet reachability."""
    def result(state, reason):
        return {'state': state, 'reason': reason}
    if snapshot.get('storage_error'):
        return result('degraded', 'Recording stopped: ' + snapshot['storage_error'])
    if snapshot.get('storage_waiting'):
        return result('degraded', 'Waiting for the storage lock')
    device = sample_state(snapshot, 'device', at)
    if not device['current']:
        return result('unknown', 'USB: ' + device['reason'])
    count = device['values'].get('device_count')
    if count == 0:
        return result('disconnected', 'USB receiver is absent')
    if type(count) is not int or count != 1:
        return result('unknown', 'USB receiver identity is missing or ambiguous')
    problem = device['values'].get('pnp_problem_code')
    if type(problem) is int and problem != 0:
        return result('degraded', f'Windows reports device problem {problem}')
    if type(problem) is not int:
        return result('unknown', 'USB is present; device health is unavailable')
    network = sample_state(snapshot, 'network', at)
    if not network['current']:
        state = 'degraded' if network['timestamp'] and network.get('identity_current', True) else 'unknown'
        return result(state, 'Wi-Fi: ' + network['reason'])
    values = network['values']
    if values.get('network_validity') != 'valid':
        return result('unknown', 'Wi-Fi: ' + str(values.get('network_validity', 'Identity not verified')))
    state = values.get('state')
    if state == 'disconnected':
        return result('disconnected', 'USB is ready; Wi-Fi is not associated')
    if state != 'connected':
        return result('degraded', 'Wi-Fi state: ' + str(state or 'unknown'))
    inventory_error = snapshot.get('health', {}).get('inventory', {}).get('error')
    if inventory_error:
        return result('degraded', 'Inventory collection failed: ' + str(inventory_error))
    try:
        quality = int(str(values.get('signal')).rstrip('%'))
        if 0 <= quality < 30:
            return result('degraded', 'Windows reports signal quality below 30%')
    except (TypeError, ValueError):
        pass
    return result('healthy', 'USB is ready and Wi-Fi is associated')


class EpisodeMemory:
    """One row per meaningful state/reason change; gaps never imply continuity."""
    def __init__(self, db):
        self.db = db
        db.execute('''CREATE TABLE IF NOT EXISTS organism_episodes (
            id INTEGER PRIMARY KEY, started TEXT NOT NULL, last_seen TEXT NOT NULL,
            ended TEXT, state TEXT NOT NULL, reason TEXT NOT NULL,
            samples INTEGER NOT NULL, interrupted INTEGER NOT NULL DEFAULT 0)''')
        db.execute('UPDATE organism_episodes SET ended=last_seen, interrupted=1 WHERE ended IS NULL')
        self.current = None

    def observe(self, stamp, assessment):
        instant = datetime.fromisoformat(stamp)
        if self.current and instant < datetime.fromisoformat(self.current['last_seen']):
            return False
        state, reason = assessment['state'], assessment['reason']
        changed = self.current is None or (state, reason) != (self.current['state'], self.current['reason'])
        if changed:
            if self.current:
                self.db.execute('UPDATE organism_episodes SET ended=? WHERE id=?', (stamp, self.current['id']))
            cursor = self.db.execute('''INSERT INTO organism_episodes
                (started,last_seen,state,reason,samples) VALUES(?,?,?,?,1)''', (stamp, stamp, state, reason))
            self.current = {'id': cursor.lastrowid, 'started': stamp, 'last_seen': stamp,
                            'state': state, 'reason': reason, 'samples': 1}
        else:
            self.current['last_seen'] = stamp
            self.current['samples'] += 1
            self.db.execute('UPDATE organism_episodes SET last_seen=?, samples=? WHERE id=?',
                            (stamp, self.current['samples'], self.current['id']))
        return changed

    def recent(self, limit=8):
        rows = self.db.execute('''SELECT started,last_seen,ended,state,reason,samples,interrupted
            FROM organism_episodes ORDER BY id DESC LIMIT ?''', (limit,)).fetchall()
        keys = ('started', 'last_seen', 'ended', 'state', 'reason', 'samples', 'interrupted')
        return [dict(zip(keys, row)) for row in rows]
