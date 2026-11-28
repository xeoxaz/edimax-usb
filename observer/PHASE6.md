# Phase 6: Health, temporal memory, and bounded attention

The organism remains host-side Python software. The receiver is observed through
read-only Windows APIs; no new radio, firmware, driver, or connection actions are
introduced. The implemented loop is observe, assess, remember, forecast, choose
observation timing, and record the outcome.

## Perception and health

`network()` maps the exact present USB PnP instance to a structured
`Win32_NetworkAdapter.GUID`, then queries that interface through Native Wifi.
Friendly descriptions and localized `netsh` field names are not used by the active
collector. Identity mapping caches for at most 60 seconds and invalidates on device
events or query failures; presence is checked again after the WLAN query. Missing,
ambiguous, denied, and changed identities remain unavailable. Connection queries
can require Windows location/privacy permission; the app reports denial rather
than inventing signal or connection information.

WLAN callbacks include an interface GUID. Once the target mapping is known,
callbacks for unrelated interfaces are ignored. Before mapping, callbacks may
request a refresh bounded by the same minimum interval. Device callbacks invalidate
the mapping without querying the OS inside the callback.

Health has four states with reasons:

- **Healthy:** the target USB device reports no PnP problem and the mapped WLAN
  interface is associated. This does not assert Internet reachability.
- **Degraded:** a device problem, failed previously available sensor, transitional
  connection, weak reported signal, inventory error, or storage problem needs attention.
- **Disconnected:** USB is absent or the ready WLAN interface is not associated.
- **Unknown:** observations are missing/stale, identity is ambiguous, or required
  health information is unavailable.

The UI distinguishes USB presence from health. A collector exception immediately
marks retained values as last known. Stale observations and expired forecasts are
not presented as current. New read-only smoke verification confirmed exact identity
mapping and a disconnected WLAN state on the attached receiver; connected signal,
physical transitions, and other Windows locales were covered with fixtures only.

## Episodes and fixed-horizon forecasts

`organism_episodes` stores a new row only when the observed health state or reason
changes. Stable observations update that episode's last-seen time and sample count.
Restart marks any previously open episode interrupted at its last observation;
the application does not infer continuity while it was closed. The Experience
panel presents recent episodes and observation-policy changes.

USB presence, WLAN association, and signal quality at least 50% each predict the
observed state **30 seconds after issue**, allowing at most two seconds of lateness.
Each target has one pending prediction. Every measurement is offered to the model,
but early samples cannot score or train it. A missed deadline, invalid sensor,
backwards timestamp, restart, or unavailable pending row abandons the forecast.
Device/interface replacement also invalidates relevant pending forecasts.
Measurement timestamps are taken at collector completion; slow queries cannot use
their earlier start time to appear on time. Intermediate unseen states are never
interpolated or invented.

Pending targets request a timed observation so small completion-time differences
do not push an outcome to the next regular poll. These requests are distinct from
OS notifications and still respect minimum collection spacing. A slow query can
still miss its target; that forecast is abandoned instead of scored late.

`forecast_models_v2` and `forecast_predictions_v2` separate this task from the old
next-sample models. Historical prediction/model tables are retained unchanged and
are not used to train the new forecasts. The model retains the last 200 scored
transitions. A transparent change heuristic compares recent 20 transitions with
earlier ones and uses the recent window when change exceeds its threshold. This
heuristic and posterior uncertainty are not calibrated confidence guarantees.

The dashboard shows the target time and recent prediction error against a
stay-the-same baseline. Lower Brier error is better. Recent scores cover the latest
50 resolved forecasts; diagnostics show retained-history scores separately.
Fixed horizons make target timing explicit, but different policies can still
change issue times and missed-target rates. Their forecast scores alone do not
establish a causal advantage for a scheduling policy.

## Attention and its budget

The pure `AttentionPolicy` selects from 3-, 6-, and 15-second recovery polling:

- Normal observation uses 15 seconds.
- A notification, observed state/problem change, or collector recovery can start
  a short investigation at 6 seconds.
- At least two changes in the last 20 observations select 3 seconds while an
  investigation is active.
- Three stable observations settle back to baseline. Investigations last at most
  30 seconds, followed by a 60-second cooldown. Notifications cannot extend the
  episode indefinitely.
- Failed/invalid sensors return to baseline. Recent average collector cost over
  50 ms wall time or 5 ms collector-thread CPU also returns to baseline and cooldown.

The last 20 outcomes persist in `attention_state`; monotonic deadlines and the
previous physical state do not survive restart. Consequences reference the v2
forecast table explicitly. Estimates compare only the current policy version.
The objective is prompt meaningful-change detection with bounded observation cost.
This is outcome-informed behavior, not a claim that it learned an optimal policy.

The budget limits extra polling, not all OS notifications. Notifications still
coalesce with at least two seconds between device/network collection starts (ten
seconds for inventory). Thus sustained events can still cause up to one collection
per minimum interval. Collector-thread CPU excludes subprocess and system-service
CPU; wall-time cost is not total host cost.

## Shared scheduling and evaluation

Production collectors and the simulator share `ObservationSchedule`; production
recording and the simulator share `AttentionPolicy`. Policy changes recalculate
deadlines without fabricating notifications. Callbacks arriving during collection
remain queued for the next feasible start.

Run `python observer/evaluate_synthetic.py` for fixed/adaptive comparisons. The
evaluator processes truth changes, notification delivery, collection starts, and
collection completions chronologically. Only completed observations inside the
run contribute outcomes. It supports delayed/missed callbacks and collection cost;
hidden intermediate changes are counted as missed synthetic changes, not recovered
from callback counts. Actual missed physical events remain unknown.

The evaluator isolates notification and polling policy behavior. It does not
instantiate the forecasting models or request their additional target-time
observations, so its sample counts are not a full production workload estimate.
Forecast-deadline integration is checked separately with delayed collectors.

For the supplied four-event, 240-second trace, zero-cost synthetic results were:

| Notifications | Fixed / adaptive samples | Fixed / adaptive mean detection delay |
|---|---:|---:|
| Ideal | 18 / 23 | 0 / 0 seconds |
| Delayed four seconds | 19 / 23 | 3.75 / 3 seconds |
| Two callbacks missed | 17 / 21 | 5.25 / 3 seconds |

Both policies detected all four changes in these scenarios. These fixtures show
the latency/cost tradeoff for those traces only; they do not establish real-world
improvement. Tests also cover dense bursts, callbacks during slow collection,
completion beyond the run boundary, clock reversal, and budget expiry.

## Storage and verification limits

New forecasts, episodes, sensory rows, and policy outcomes use the existing
30-day/100,000-row retention policy per table. Three model rows and one attention
state row hold bounded memory. Historical learning tables remain archival data;
SQLite allocation and retained legacy tables mean this is not a strict file-size
cap. Temporary storage locks retry without replaying model updates; fatal failures
roll back, restore the committed view, and stop observation.

Use `py -B tools/verify.py --platform all` for the offline matrix. All default
observer tests use temporary databases and simulated OS/device interfaces. No
physical unplug/reconnect, WLAN connection change, or active network traffic was
induced to validate these upgrades. A prospective, independently timestamped live
comparison remains necessary before claiming improved detection, calibration,
resource efficiency, or missed-event recovery.

A 34-second read-only smoke run against the attached receiver used a temporary
database with notifications disabled. Presence and association each resolved one
forecast within the 30-to-32-second scoring window. It reported disconnected
health, no storage errors, and no dropped observations; the existing application
database was unchanged. This confirms that path on the current host, not behavior
during physical transitions or an improvement over fixed polling.
