# Edimax USB adapter and firmware research

**Status: historical development archive.** This repository preserves the Edimax
`7392:7811` USB Wi-Fi investigation, Windows observer and control tools, firmware
experiments, offline tests, and reviewed results from November 2026. It has no
active receiver or console compatibility roadmap. It is not affiliated with
Edimax, Realtek, Microsoft, or the other referenced vendors.

The public snapshot contains reviewed source and sanitized results. Raw packet
captures, host-specific backups, runtime data, and complete patched firmware
images are withheld. The complete original local archive remains separate.
Read the [publication policy](docs/publication.md) before interpreting artifact
hashes or attempting to reproduce a historical experiment.

## Work preserved

| Area | Contents |
|---|---|
| Windows tools | Identity-scoped observer, SQLite history, device/network telemetry, and explicit USB Wi-Fi control CLI |
| Firmware groundwork | 8051 analysis, bounded memory/stack experiments, simulator sources, and stock firmware references |
| Native extension | Host H2C/C2H clients, patch builders, appendix assembly, and native command research |
| Unified extension | Host-backed bytecode sessions, instruction validation, and bounded adapter commands |
| USB and reliability | Descriptor comparisons, alternating stock/patched trials, timing analysis, and recorded failure conclusions |
| Historical provenance | Original hash receipts, sanitized baseline source versions, and a sealed discontinued-controller source archive |

All Edimax firmware projects stay together under `firmware-research/`. The
Atheros Wi-Fi/audio application and the separate
[Corsair HS70 historical project](https://github.com/xeoxaz/corsair-hs70) are not
dependencies and are not included in this repository.

## Results and limits

The firmware work demonstrated bounded adapter commands through a host driver.
Unified program storage and application state remained host-backed; it did not
establish a standalone application running entirely on the adapter.

The USB work recorded standard descriptors across several device/firmware states.
It did not establish a programmable HID interface or autonomous Wi-Fi receiver.
Network reliability trials had substantial loss and inconsistent ordering; they
did not establish a firmware improvement or a resolved loss mechanism.

The Wi-Fi-to-PS4 receiver was not completed and is discontinued. Its historical
controller source is sealed under `retired/` for provenance only. No replacement
receiver, console acceptance, or authentication milestone remains active.

## Offline verification on Windows

Use Python 3.13 or newer. Prepare the exact observer dependencies:

```powershell
py -B observer/bootstrap.py --setup-only
py -B tools/verify.py
```

The default suite checks the observer, portable firmware logic, parsers, runtime
guards, and public snapshot integrity. It does not query USB, load firmware,
change drivers or networking, or regenerate historical evidence. Windows CI runs
the same command. Rust and WSL are not required for these checks.

Legacy Linux-specific transport tests remain documented in
[development](docs/development.md); they are optional historical compatibility
checks. They do not imply current Linux development support.

## Historical tool entry points

`observer\launch.bat` starts the read-only Windows dashboard after setup.
`usb.cmd status` queries the exact Edimax target. Other explicit CLI commands can
scan, connect, or disconnect and therefore change network state. See the
[observer documentation](observer/README.md). Live connection and disconnection
were not qualified against an access point during the original control-CLI work.

Hardware scripts retain lab-specific assumptions, represented by public
placeholders. They are historical source, not ready-to-run deployment scripts.
Simulator-only images must never be treated as hardware firmware. No hardware
operation was performed for this publication.

## Documentation

- [Development history](docs/history.md)
- [Publication scope, redactions, and integrity](docs/publication.md)
- [Third-party provenance and notices](docs/third-party.md)
- [Development and verification](docs/development.md)
- [Native firmware extension](firmware-research/native-extension/README.md)
- [Unified programs](firmware-research/unified-extension/README-program.md)
- [USB and reliability findings](firmware-research/crystallink/README.md)
- [Historical recovery notes](firmware-research/crystallink/RECOVERY.md)

Original documents describe the investigation at the time. Proposed follow-up
work in those documents is historical, not a current roadmap. Historical
hardware success is not a guarantee for another adapter revision or environment.
Publication does not grant rights to vendor firmware, drivers, or kernel source
beyond their applicable notices.
