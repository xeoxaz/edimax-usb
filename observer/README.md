> Historical public export. Some original raw records and full modified images are withheld.
> Read the [publication scope](../docs/publication.md) before using original hash receipts or hardware instructions.

# Digital Organism observer

Run `observer\launch.bat`. Setup creates or repairs the virtual environment using
the exact versions in `requirements.lock`. An interrupted installation is retried
on the next launch. Use `--repair` for a forced reinstall or `--setup-only` to
prepare dependencies without opening the dashboard. Press `q` to quit, `d` for
diagnostics and `h` for recent observations.

The observer uses identity-mapped Windows telemetry, persistent episode memory,
fixed 30-second forecasts, and bounded attention informed by recent observations.
It is read-only toward the adapter and does not reconfigure networking. Its health
display distinguishes healthy, degraded, disconnected, and unknown conditions;
failed sensors immediately qualify retained values as last known. Scheduling is
an explainable heuristic, with no established real-world advantage.

- [Current Phase 6 behavior and limits](PHASE6.md)
- [Historical Phase 5 observations](PHASE5.md)
- [Historical environmental models and Phase 4](PHASE4.md)
- [Historical notifications and Phase 3](PHASE3.md)
- [Firmware research](../firmware-research/)

Run `.venv-observer\Scripts\python.exe -B -m unittest discover -s observer -v`
for offline tests. They inject collectors and disable OS subscriptions; connected
hardware is not required. Explicit read-only enumeration and notification checks
are separate: `.venv-observer\Scripts\python.exe -B observer\live_checks.py -v`.

Temporary SQLite locks are retried for up to ten seconds before model updates
begin, or while committing the same transaction. The transaction body is never
replayed. An unrecoverable write failure rolls back, restores the last committed
view, stops collectors, and reports a storage error. Restart after resolving it.
Shutdown allows a shared two-second worker wait; snapshots expose cleanup
errors or slow workers, whose late results are discarded.

The database at `observer/data/observations.sqlite3` can contain device identifiers
and network names. Old prediction tables remain unchanged; new fixed-horizon
models use versioned tables and begin with fresh evidence. See Phase 6 for current
retention and model limitations. Current development checks
are documented in [development](../docs/development.md).
