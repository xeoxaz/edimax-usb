"""A small, read-only window onto actual observations and predictions."""
import time
from datetime import datetime, timezone
from pathlib import Path
from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Header, Footer, Static
from model import Observer
from organism import sample_state

ROOT=Path(__file__).resolve().parent
class Panel(Static):
    def __init__(self,title,ident): super().__init__('',id=ident); self.border_title=title

class ObserverApp(App):
    CSS='''
    Screen { background: #0b1117; color: #dce9e4; }
    Header, Footer { background: #152723; color: #c4e9d9; }
    #dashboard { height: 1fr; padding: 0 1; }
    .row { height: auto; }
    Panel { border: round #34584e; padding: 0 1; width: 1fr; height: auto; min-height: 11; }
    #activity { min-height: 11; }
    #diagnostics { display: none; min-height: 8; }
    .narrow .row { layout: vertical; }
    .narrow Panel { width: 100%; }
    '''
    BINDINGS=[('q','quit','Quit'),('d','diagnostics','Diagnostics'),('h','history','History'),('r','refresh_view','Refresh')]
    def __init__(self,path=None,interval=10,*,observer=None):
        super().__init__(); self.observer=observer if observer is not None else Observer(path or ROOT/'data'/'observations.sqlite3'); self.started=time.monotonic(); self.show_diagnostics=False; self.show_history=False
    def compose(self)->ComposeResult:
        yield Header(show_clock=True)
        with VerticalScroll(id='dashboard'):
            with Horizontal(classes='row'):
                yield Panel('Organism','status'); yield Panel('Environment','environment')
            with Horizontal(classes='row'):
                yield Panel('Learning','behavior'); yield Panel('Experience','activity')
            yield Panel('Diagnostics · press d to close','diagnostics')
        yield Footer()
    def on_mount(self):
        self.title='Digital organism'; self.sub_title='Observer · real observations'; self.observer.start(); self.set_interval(1,self.refresh_view); self.refresh_view()
    def on_resize(self,event): self.screen.set_class(event.size.width<90,'narrow')
    def action_refresh_view(self): self.refresh_view()
    def action_diagnostics(self):
        self.show_diagnostics=not self.show_diagnostics
        self.query_one('#diagnostics').display=self.show_diagnostics
        self.refresh_view()
        if self.show_diagnostics: self.query_one('#diagnostics').scroll_visible()
    def action_history(self):
        self.show_history=not self.show_history
        if self.show_history and not self.show_diagnostics: self.action_diagnostics()
        self.refresh_view()
    def refresh_view(self):
        snap = self.observer.snapshot()
        instant = datetime.now(timezone.utc)
        device = sample_state(snap, 'device', instant)
        network = sample_state(snap, 'network', instant)
        organism = snap['organism']
        policy = snap['policy']
        learn = snap['learning'] if device['current'] else {}
        envlearn = snap['environment_learning'] if network['current'] else {}
        count = device['values'].get('device_count')
        if not device['current'] or count != 1:
            envlearn = {}

        def draw(ident, rows):
            text = Text()
            for label, value, *style in rows:
                if label:
                    text.append(f'{label:<16}', style='dim')
                text.append(str(value), style=style[0] if style else '')
                text.append('\n')
            self.query_one('#'+ident, Panel).update(text)

        def when(stamp):
            if not stamp:
                return 'Unavailable'
            try:
                return datetime.fromisoformat(stamp).astimezone().strftime('%H:%M:%S')
            except (ValueError, TypeError):
                return 'Unknown time'

        def known(sample, value):
            if value is None:
                return 'Unavailable'
            return str(value) + ('' if sample['current'] else ' · last known')

        present = 'Present' if count == 1 else 'Not detected' if count == 0 else 'Unavailable'
        present = known(device, present)
        if 'STALE' in device['reason']:
            present += ' · STALE'
        minutes, seconds = divmod(int(time.monotonic()-self.started), 60)
        color = {'healthy':'green', 'degraded':'yellow', 'unknown':'yellow', 'disconnected':'dim'}[organism['state']]
        draw('status', [
            ('Health', organism['state'].capitalize(), color),
            ('Reason', organism['reason']),
            ('USB', present),
            ('Attention', f"{policy.get('interval',15):.0f}s recovery polling"),
            ('Why', policy.get('reason', 'Waiting for observations')),
            ('Memory', f"{len(snap['episodes'])} recent episodes"),
            ('Uptime', f'{minutes}m {seconds:02}s'),
        ])
        n = network['values'] if count == 1 else {}
        qualifier = network['reason'] or n.get('network_validity', 'No network observation')
        if qualifier == 'valid':
            qualifier = 'Current observation'
        draw('environment', [
            ('Wi-Fi', known(network, n.get('state'))),
            ('Network', known(network, n.get('ssid'))),
            ('Signal', known(network, n.get('signal'))),
            ('Evidence', qualifier),
            ('USB updated', when(device['timestamp'])),
            ('Wi-Fi updated', when(network['timestamp'])),
            ('Latency / loss', 'Unavailable · no active probe'),
        ])

        def score(value):
            return '—' if value is None else f'{value:.3f}'

        def target_rows(label, model):
            if not model or model.get('probability') is None:
                return [(label, 'Unavailable')]
            target = model.get('target_time')
            expired = False
            if target:
                try:
                    expired = (instant-datetime.fromisoformat(target)).total_seconds() > model.get('tolerance_s', 2)
                except (TypeError, ValueError):
                    expired = True
            if expired:
                return [(label, 'Forecast expired · awaiting observation')]
            rows = [(label, f"{model['probability']:.0%} · target {when(target)}"),
                    ('', f"{model.get('horizon_s',30):.0f}s horizon · {model['evidence']} supporting outcomes"),
                    ('', f"Recent error {score(model.get('recent_brier'))} / stay-same {score(model.get('recent_baseline_brier'))} ({model.get('recent_scored',0)} scored)")]
            if model.get('behavior_changed'):
                rows.append(('', 'Recent pattern changed · adapting memory', 'yellow'))
            return rows

        rows = target_rows('USB present', learn)
        rows += target_rows('Wi-Fi connected', envlearn.get('association'))
        rows += target_rows('Signal ≥ 50%', envlearn.get('signal_quality'))
        rows.append(('', 'Lower prediction error is better · estimates uncalibrated'))
        draw('behavior', rows)
        recent = []
        for episode in reversed(snap['episodes'][:5]):
            suffix = ' · interrupted' if episode['interrupted'] else ''
            recent.append((when(episode['started']), f"{episode['state'].capitalize()}: {episode['reason']}{suffix}"))
        for stamp, source, name, kind, detail in snap['events'][-8:]:
            if source == 'policy':
                recent.append((when(stamp), detail))
        draw('activity', recent[-7:] or [('', 'Waiting for a meaningful observation')])
        if self.show_diagnostics:
            diagnostics = [
                ('Samples', f"{snap['count']:,} stored · {snap['dropped']} dropped"),
                ('Subscriptions', str(snap['notification_status'])),
                ('Wake delay', str(snap['notification_metrics'])),
                ('Storage', snap['storage_error'] or 'No error reported'),
                ('Storage retries', snap['storage_retries']),
                ('Shutdown', snap['shutdown_error'] or str(snap['shutdown_pending'])),
                ('Policy status', policy.get('status','Waiting for evidence')),
            ]
            for source in ('device','network','inventory'):
                health = snap['health'].get(source)
                diagnostics.append((source, 'Unavailable' if not health else f"{health.get('latency_ms')} ms · {health.get('error') or 'last collection succeeded'}"))
            for label, model in [('USB',learn), ('Wi-Fi',envlearn.get('association')), ('Signal',envlearn.get('signal_quality'))]:
                if model:
                    diagnostics.append((label+' model', f"revision {model['revision']} · window {model.get('training_window',200)} · counts {model['counts']}"))
                    diagnostics.append(('', f"Historical error {score(model.get('brier'))} / stay-same {score(model.get('baseline_brier'))} · {model.get('scored',0)} scored"))
                    diagnostics.append(('', f"Forecast status: {model.get('status','unknown')} · {model.get('last_abandoned_reason') or 'no abandoned forecast reported'}"))
            if self.show_history:
                try:
                    diagnostics.extend((when(t),f'{src}.{name} = {value} {unit or ""} [{valid}]') for t,src,name,value,unit,valid in self.observer.recent(20))
                except Exception as exc:
                    diagnostics.append(('History',str(exc),'yellow'))
            else:
                diagnostics.append(('History','Press h for recent raw observations'))
            draw('diagnostics', diagnostics)
    def on_unmount(self): self.observer.close()
if __name__=='__main__': ObserverApp().run()
