# Development history

## November 2, 2026: firmware and USB investigations

Work began with stock driver/firmware baselines and recovery records. The 8051
experiments investigated bounded instructions, mailbox/stack behavior, and code
retention. Later native and unified extensions used the host driver's H2C/C2H
path. Unified bytecode programs and application memory remained on the host.

USB qualification compared descriptors in five physical/firmware states. It did
not establish writable descriptors, a programmable HID interface, standalone
cold boot, or console compatibility. Alternating stock/patched network trials
and a failed repeat preserved loss, trace limitations, and unresolved causes
instead of treating restoration or software test success as feature proof.

## November 3, 2026: host tooling and reliability

The Windows observer developed identity-scoped telemetry, bounded collection,
SQLite storage, temporal models, and failure recovery. The explicit Wi-Fi
control CLI checked association state and rejected absent/ambiguous targets.
Offline tests exercised storage locks, cleanup, stale observations, parsers,
and simulated firmware transports. Live CLI association remained unqualified.

## November 28, 2026: project separation and publication

Edimax USB and all its firmware research were separated from the Atheros
measurement/audio tools and Corsair diagnostics. The unfinished Wi-Fi-to-PS4
receiver was discontinued; its controller records became a sealed archive.

The historical public repository uses fresh Git history. Source and selected
results were sanitized, sensitive raw records were withheld with hash receipts,
upstream notices were added, and the public verifier was made independent from
the original Git object database. Local originals were preserved. No new
hardware experiments, driver changes, firmware loading, or network changes were
performed for publication.

The native firmware regression still checks its historical expected SHA-256
without requiring redistribution of full patched binary fixtures. Public
snapshot checks validate the export, not unavailable original evidence.

Publication CI also exposed a scheduling race in a storage-lock test setup. The
test now waits for the intended competing transaction instead of assuming the
first visible sample has already committed. Explicit package-scanner pins are
checked against the bootstrap lock to keep both dependency records consistent.

The final publication tests also wait for committed collection/recovery records
and close observer workers in finally blocks. These changes replace fixed
startup delays and preserve the original behavior assertions.
