"""Bounded collectors, normalized observations, derived events and persistent memory."""
import json, queue, sqlite3, threading, time
from copy import deepcopy
from collections import deque
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from telemetry import native_devices, network, inventory, now
from learning import Learner
from environmental import EnvironmentalLearner, network_targets
from policy import ExperiencePolicy
from scoring import elapsed_seconds
from organism import assess, EpisodeMemory
from scheduling import ObservationSchedule

SOURCES = {'device':(native_devices,15.0), 'network':(network,10.0), 'inventory':(inventory,3600.0)}
UNITS = {'signal':'percent', 'channel':'channel', 'receive_rate_(mbps)':'Mbps', 'transmit_rate_(mbps)':'Mbps'}

def normalize(source, values, timestamp, latency, interval):
    return [dict(timestamp=timestamp,source=source,name=name,value=value,unit=UNITS.get(name),
                 validity='valid' if value is not None else 'unavailable',latency_ms=round(latency*1000,3),
                 fresh_for_s=interval*2+2) for name,value in values.items()]

class Observer:
    def __init__(self, path, interval=10, collector=None, sources=None, max_rows=100000, max_days=30, *, notifications=True, storage_timeout_s=10.0):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.sources=sources or SOURCES; self.max_rows=max_rows; self.max_days=max_days
        if storage_timeout_s <= 0:
            raise ValueError('storage_timeout_s must be positive')
        self.notifications_enabled = notifications
        self.storage_timeout_s = storage_timeout_s
        self.storage_retries = 0
        self.storage_waiting = False
        self.shutdown_error = None
        self.shutdown_pending = []
        self.queue=queue.Queue(128); self.stop_event=threading.Event(); self.lock=threading.Lock()
        self.episodes=[]
        self.latest={}; self.health={}; self.events=deque(maxlen=100); self.signal=deque(maxlen=60)
        self.wake={name:threading.Event() for name in self.sources}; self.trigger_lock=threading.Lock(); self.trigger_time={}; self.notifier=None; self.notification_status={}; self.notification_metrics={}; self.learning={}; self.environment_learning={}; self.policy={}; self.device_interval=15.0
        self.model_last={}; self.dropped=0; self.count=0; self.storage_error=None; self.threads=[]; self.previous={}; self.started=time.monotonic()
        self.schedules = {
            name: ObservationSchedule(
                interval=15.0 if name == 'device' and interval >= 3 else interval,
                minimum_gap=10.0 if name == 'inventory' else 2.0 if interval >= 3 else 0.0,
                start=time.monotonic())
            for name, (_, interval) in self.sources.items()
        }
        # Schema is additive: leave the v0.1 observations table untouched.
        with closing(sqlite3.connect(self.path)) as db:
            db.execute('CREATE TABLE IF NOT EXISTS sensory_observations (id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, source TEXT NOT NULL, name TEXT NOT NULL, value_json TEXT NOT NULL, unit TEXT, validity TEXT NOT NULL, latency_ms REAL NOT NULL, fresh_for_s REAL NOT NULL)')
            db.execute('CREATE INDEX IF NOT EXISTS sensory_time ON sensory_observations(timestamp)')
            db.execute('CREATE TABLE IF NOT EXISTS sensory_events (id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, source TEXT NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL)')
            db.commit()
            self.count=db.execute('SELECT count(*) FROM sensory_observations').fetchone()[0]
            for row in reversed(db.execute('SELECT timestamp,source,name,kind,detail FROM sensory_events ORDER BY id DESC LIMIT 50').fetchall()): self.events.append(row)
    def start(self):
        try:
            if self.notifications_enabled:
                from notifications import Notifications
                self.notifier=Notifications(self._notify); self.notification_status=self.notifier.start()
            else:
                self.notification_status={'status':'disabled'}
        except Exception as exc: self.notification_status={'error':str(exc)}
        writer=threading.Thread(target=self._writer,daemon=True,name='sensory-storage'); writer.start(); self.threads.append(writer)
        for source,(function,interval) in self.sources.items():
            thread=threading.Thread(target=self._collect,args=(source,function,interval),daemon=True,name='sensor-'+source); thread.start(); self.threads.append(thread)
    def _collect(self, source, function, interval):
        schedule = self.schedules[source]
        while not self.stop_event.is_set():
            with self.trigger_lock:
                self.wake[source].clear()
                started = time.monotonic()
                delay = max(0, schedule.next_deadline(started) - started)
                if delay == 0:
                    current_interval = self.device_interval if source == 'device' and interval >= 3 else interval
                    trigger = schedule.sampled(started, interval=current_interval)
                    trigger = None if trigger is None else round((started-trigger)*1000, 3)
                    if trigger is not None:
                        self.notification_metrics[source] = trigger
            if delay:
                self.wake[source].wait(delay)
                continue
            thread_started = time.thread_time()
            try:
                values = function()
                error = None
            except Exception as exc:
                values, error = None, str(exc)
            # Timestamp measurement completion, not the start of a potentially slow OS call.
            stamp = now()
            item = (source, stamp, time.monotonic()-started, values, error,
                    current_interval, trigger, (time.thread_time()-thread_started)*1000, started)
            with self.lock:
                if self.stop_event.is_set():
                    break
                try:
                    self.queue.put_nowait(item)
                except queue.Full:
                    self.dropped += 1

    def _storage_operation(self, operation):
        """Retry lock acquisition/commit only; never replay model mutations."""
        deadline = time.monotonic() + self.storage_timeout_s
        try:
            while True:
                try:
                    return operation()
                except sqlite3.OperationalError as exc:
                    code = getattr(exc, 'sqlite_errorcode', 0) & 0xff
                    if code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                        raise
                    if time.monotonic() >= deadline or self.stop_event.is_set():
                        raise RuntimeError('Storage lock did not clear; recording stopped') from exc
                    with self.lock:
                        self.storage_retries += 1
                        self.storage_waiting = True
                    self.stop_event.wait(.05)
        finally:
            with self.lock:
                self.storage_waiting = False

    def _writer(self):
        view_fields = ('latest', 'health', 'events', 'signal', 'count', 'learning',
                       'environment_learning', 'policy', 'device_interval', 'episodes')
        with self.lock:
            committed_view = deepcopy({name: getattr(self, name) for name in view_fields})
        in_flight = False
        try:
            with closing(sqlite3.connect(self.path,timeout=.1)) as db:
                # Reserve the write transaction before changing any Python model
                # state. A busy COMMIT retries the same transaction, not its body.
                self._storage_operation(lambda: db.execute('BEGIN IMMEDIATE'))
                learner=Learner(db,legacy_scheduler=False); environmental=EnvironmentalLearner(db); policy=ExperiencePolicy(db); episodes=EpisodeMemory(db)
                self._storage_operation(db.commit)
                while not self.stop_event.is_set() or not self.queue.empty():
                    try: source,stamp,latency,values,error,interval,trigger,cpu_ms,started=self.queue.get(timeout=.25)
                    except queue.Empty: continue
                    in_flight = True
                    self._storage_operation(lambda: db.execute('BEGIN IMMEDIATE'))
                    prior_values = self.latest.get(source, {}).get('values', {})
                    if source == 'device' and not error:
                        identity_changed = ('device_ids' in prior_values and 'device_ids' in values
                                            and prior_values['device_ids'] != values['device_ids'])
                        if identity_changed:
                            learner.invalidate('device_identity_changed')
                        if identity_changed or values.get('device_count') != 1 or values.get('pnp_problem_code', 0) != 0:
                            for target in environmental.TARGETS:
                                environmental.invalidate(target)
                            with self.lock:
                                self.environment_learning = {}
                    if source == 'network' and not error:
                        device = self.latest.get('device', {}).get('values', {})
                        identities = device.get('device_ids')
                        if device and (device.get('device_count') != 1 or
                                       identities is not None and
                                       (len(identities) != 1 or str(values.get('device_id', '')).casefold() != str(identities[0]).casefold())):
                            values = {**values, 'network_validity': 'WLAN observation does not match the current USB identity'}
                        if any(key in prior_values and prior_values[key] != values.get(key)
                               for key in ('device_id', 'interface_guid')):
                            for target in environmental.TARGETS:
                                environmental.invalidate(target)
                    if source=='device':
                        prior_action=policy.action
                        policy_result=policy.observe(stamp,values or {},error,round(cpu_ms,3),round(latency*1000,3),trigger,mono=started,prediction_id=learner.pending['id'] if learner.pending else None)
                        if policy_result['interval']!=prior_action:
                            self._event(db,stamp,'policy','schedule','derived',f"Observation interval: {policy_result['interval']:.0f}s · {policy_result['reason']}")
                        with self.lock: self.policy=policy_result; self.device_interval=policy_result['interval']
                    if trigger is not None:
                        self._event(db,stamp,source,'notification','observed',f'Event-triggered collection, coalesced; wake delay {trigger:.3f} ms')
                    if error:
                        if source=='device':
                            learner.invalidate(); self.model_last.pop('device',None)
                            with self.lock: self.learning={}
                        if source=='network':
                            for target in environmental.TARGETS:
                                environmental.invalidate(target); self.model_last.pop(target,None)
                            with self.lock: self.environment_learning={}
                        with self.lock: self.health[source]={'error':error,'timestamp':stamp,'latency_ms':round(latency*1000,2),'interval':interval}
                        self._event(db,stamp,source,'collector','observed','Collector failed: '+error)
                    else:
                        prior_health=self.health.get(source)
                        if prior_health and prior_health.get('error'): self._event(db,stamp,source,'collector','observed','Collector recovered')
                        obs=normalize(source,values,stamp,latency,interval)
                        db.executemany('INSERT INTO sensory_observations(timestamp,source,name,value_json,unit,validity,latency_ms,fresh_for_s) VALUES(?,?,?,?,?,?,?,?)',[(x['timestamp'],x['source'],x['name'],json.dumps(x['value'],ensure_ascii=False),x['unit'],x['validity'],x['latency_ms'],x['fresh_for_s']) for x in obs])
                        self._transitions(db,source,stamp,values)
                        if source=='device':
                            value=values.get('device_count')
                            result=learner.observe(stamp,value)
                            with self.lock:
                                self.learning=result or {}

                        if source=='network':
                            for target,value in network_targets(values).items():
                                result=environmental.observe(target,stamp,value)
                                if result and result.get('scored_now') and result['last'] and result['last']['brier'] > .25:
                                    self._event(db,stamp,'learning',target,'derived',f"{target}: outcome {result['last']['outcome']} after estimate {result['last']['predicted_probability']:.0%}")
                            with self.lock: self.environment_learning=dict(environmental.summary)
                        with self.lock:
                            self.latest[source]={'timestamp':stamp,'values':values,'latency_ms':round(latency*1000,2),'interval':interval}
                            self.health[source]={'timestamp':stamp,'latency_ms':round(latency*1000,2),'interval':interval,'error':None}
                            self.count+=len(obs)
                            if source=='network' and re_signal(values.get('signal')) is not None: self.signal.append((stamp,re_signal(values['signal'])))
                    with self.lock:
                        assessment = assess({'latest': self.latest, 'health': self.health}, datetime.fromisoformat(stamp))
                    if episodes.observe(stamp, assessment):
                        self._event(db, stamp, 'organism', 'health', 'derived',
                                    assessment['state'].capitalize() + ': ' + assessment['reason'])
                    with self.lock:
                        self.episodes = episodes.recent()
                    # Legacy next-sample prediction tables remain historical evidence.
                    cutoff=(datetime.now(timezone.utc)-timedelta(days=self.max_days)).isoformat()
                    for table in ('sensory_observations','sensory_events','forecast_predictions_v2','policy_outcomes','organism_episodes'):
                        date_column='created' if table == 'forecast_predictions_v2' else 'last_seen' if table == 'organism_episodes' else 'timestamp'
                        db.execute(f'DELETE FROM {table} WHERE {date_column} < ?', (cutoff,))
                        db.execute(f'DELETE FROM {table} WHERE id <= COALESCE((SELECT id FROM {table} ORDER BY id DESC LIMIT 1 OFFSET ?),-1)', (self.max_rows,))
                    db.execute("DELETE FROM policy_decisions WHERE id NOT IN (SELECT DISTINCT decision_id FROM policy_outcomes) AND (timestamp < ? OR id <= COALESCE((SELECT id FROM policy_decisions ORDER BY id DESC LIMIT 1 OFFSET ?),-1))", (cutoff,self.max_rows))
                    self._storage_operation(db.commit)
                    in_flight = False
                    with self.lock:
                        self.count=db.execute('SELECT count(*) FROM sensory_observations').fetchone()[0]
                        committed_view = deepcopy({name: getattr(self, name) for name in view_fields})
                    if source == 'device' and self.sources['device'][1] >= 3:
                        with self.trigger_lock:
                            self.schedules['device'].set_interval(self.device_interval)
                            self.wake['device'].set()
                    # Measurement completion can drift around a forecast target.
                    # Request the target explicitly without inventing an OS event;
                    # the scheduler still enforces its minimum collection gap.
                    for forecast_source, models in (('device', [self.learning]),
                                                    ('network', self.environment_learning.values())):
                        if forecast_source not in self.schedules:
                            continue
                        targets = [datetime.fromisoformat(model['target_time'])
                                   for model in models if model and model.get('target_time')]
                        target = min(targets) if targets else None
                        deadline = None if target is None else time.monotonic() + max(
                            0, (target-datetime.now(timezone.utc)).total_seconds())
                        with self.trigger_lock:
                            self.schedules[forecast_source].set_observation_deadline(deadline)
                            self.wake[forecast_source].set()
        except Exception as exc:
            # The connection has closed and rolled back. Never continue using
            # models that may have advanced beyond the committed database state.
            self.stop_event.set()
            for event in self.wake.values(): event.set()
            with self.lock:
                for name, value in committed_view.items():
                    setattr(self, name, value)
                self.storage_error=str(exc)
                self.learning={}; self.environment_learning={}; self.policy={}
                self.dropped += int(in_flight) + self.queue.qsize()
            while True:
                try: self.queue.get_nowait()
                except queue.Empty: break
    def _accept_model_sample(self,key,stamp,value):
        if type(value) is not int or value not in (0,1):
            self.model_last.pop(key,None); return True
        last=self.model_last.get(key)
        elapsed=elapsed_seconds(last[0],stamp) if last else None
        if last and elapsed is None: return False
        if last and elapsed < 5 and last[1]==value: return False
        self.model_last[key]=(stamp,value); return True

    def _event(self,db,stamp,source,name,kind,detail):
        row=(stamp,source,name,kind,detail); db.execute('INSERT INTO sensory_events(timestamp,source,name,kind,detail) VALUES(?,?,?,?,?)',row)
        with self.lock: self.events.append(row)
    def _transitions(self,db,source,stamp,values):
        keys={'device':('device_count','pnp_problem_code'), 'network':('state','ssid','bssid','network_validity')}.get(source,())
        for key in keys:
            v=values.get(key); old=self.previous.get((source,key),object())
            if (source,key) in self.previous and old!=v:
                self._event(db,stamp,source,key,'derived',f'{key}: {old} → {v}')
                if source=='device' and key=='device_count' and 'inventory' in self.wake:
                    with self.trigger_lock:
                        self.schedules['inventory'].notify(time.monotonic())
                        self.wake['inventory'].set()
            self.previous[(source,key)]=v
        if source=='network':
            signal=re_signal(values.get('signal')); weak=signal is not None and signal<30
            if weak and not self.previous.get(('network','weak'),False): self._event(db,stamp,source,'signal','derived',f'Signal below 30%: {signal}%')
            self.previous[('network','weak')]=weak
    def _notify(self, source, detail, identity):
        if source == 'device':
            from telemetry import invalidate_network_identity
            invalidate_network_identity()
        elif source == 'network':
            with self.lock:
                known = self.latest.get('network', {}).get('values', {}).get('interface_guid')
            # Unknown identity permits a bounded refresh to discover the mapping.
            # Once mapped, unrelated WLAN interfaces cannot trigger investigations.
            if known and identity and str(known).lower() != str(identity).lower():
                return
        targets = ('device', 'network', 'inventory') if source == 'device' else ('network',)
        with self.trigger_lock:
            for name in targets:
                if name in self.wake:
                    self.schedules[name].notify(time.monotonic())
                    self.wake[name].set()

    def snapshot(self):
        with self.lock:
            if self.stop_event.is_set():
                self.shutdown_pending = [thread.name for thread in self.threads if thread.is_alive()]
            return dict(latest=dict(self.latest),health=dict(self.health),events=list(self.events),signal=list(self.signal),dropped=self.dropped,count=self.count,storage_error=self.storage_error,storage_waiting=self.storage_waiting,storage_retries=self.storage_retries,shutdown_error=self.shutdown_error,shutdown_pending=list(self.shutdown_pending),learning=dict(self.learning),notification_status=dict(self.notification_status),notification_metrics=dict(self.notification_metrics),environment_learning=dict(self.environment_learning),policy=dict(self.policy),episodes=deepcopy(self.episodes),organism=assess({'latest':self.latest,'health':self.health,'storage_error':self.storage_error,'storage_waiting':self.storage_waiting}))
    def recent(self,limit=30):
        with closing(sqlite3.connect(self.path,timeout=2)) as db:
            return db.execute('SELECT timestamp,source,name,value_json,unit,validity FROM sensory_observations ORDER BY id DESC LIMIT ?', (min(max(1,limit),500),)).fetchall()
    def close(self):
        self.stop_event.set()
        errors = []
        try:
            if self.notifier:
                self.notifier.close()
        except Exception as exc:
            errors.append(f'Notification cleanup failed: {exc}')
        finally:
            for event in self.wake.values(): event.set()
        # A collector may still be inside a bounded OS call. Do not claim it
        # stopped, or wait its entire OS timeout in the UI shutdown handler.
        deadline = time.monotonic() + 2
        for thread in self.threads:
            if thread is threading.current_thread():
                continue
            try:
                thread.join(timeout=max(0, deadline-time.monotonic()))
            except RuntimeError as exc:
                errors.append(f'{thread.name} cleanup failed: {exc}')
        with self.lock:
            self.shutdown_error = '; '.join(errors) or None
            self.shutdown_pending = [thread.name for thread in self.threads if thread.is_alive()]

def re_signal(value):
    try: return int(str(value).strip().rstrip('%'))
    except (TypeError,ValueError): return None
