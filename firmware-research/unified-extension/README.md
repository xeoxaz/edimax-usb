> Historical public export. Some original raw records and full modified images are withheld.
> Read the [publication scope](../../docs/publication.md) before using original hash receipts or hardware instructions.

# Unified programmable Wi-Fi research platform

This project extends the proven native firmware with a **host-backed, streamed bytecode engine**. Programs and a 16-byte application buffer are retained on the host; bounded instructions execute on the adapter's 8051 through its normal H2C/C2H path. It does not claim adapter SRAM or a self-contained on-device interpreter.

Read [RESULT.md](RESULT.md) for measured outcomes, [PROTOCOL.md](PROTOCOL.md) for instruction and memory semantics, and [RECOVERY.md](RECOVERY.md) before hardware use. The legacy and prior native projects remain preserved under `../live-experiments/` and `../native-extension/`.

## Artifacts

| Component | Files |
|---|---|
| Canonical firmware | `../backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin` |
| Minimal unified ADD8 profile | `firmware/unified_v1.asm`, `manifests/unified-v1.bin`, `.json` |
| Expanded profile | `firmware/unified_v2.asm`, `manifests/unified-v2.bin`, `.json` |
| Deterministic build | `build.py`, importing the preserved `../native-extension/core.py` |
| Host engine and CLI | `programs.py`, `edimax_program.py`, `example-session.json` |
| Firmware model | `simulate.py`, `firmware/*-simulation.json` and transcripts |
| Physical regression | `hardware_unified.sh`, `exercise_association.py`, `workload.py` |
| Evidence checkers | `verify_hardware.py`, `verify_network.py` |
| Bounded TCP probes | `throughput_probe.py`, `throughput_sink.py`, `run-throughput-sink.ps1` |
| Source investigations | `research-memory.md`, `research-performance.md`, `controlflow-review.md` |
| Future interface only | `bridge-api.md`; no remote command listener installed |

The new firmware file is 16,344 bytes, containing a 215-byte appendix. SHA-256: `edf34dfa20107fd48501f2cf7a937d85b7fef4e7ea6b325a5471f74851a75a42`. There are 40 bytes below the current driver file-size ceiling, which is not a measured free-memory region. The protocol header remains firmware 88.2; custom PING returns protocol 5.

## Offline development

In WSL Linux, from this directory:

```bash
python build.py unified-v1
python build.py unified-v2
python -m unittest discover -s . -p 'test_*.py' -v
python simulate.py unified-v1
python simulate.py unified-v2
python edimax_program.py example-session.json
python verify_all.py
```

The builder assembles source using SDCC into a temporary directory, validates and appends it through the existing pure builder, and writes traceable manifests. It does not access hardware. Add `--check` to compare a fresh build without rewriting the image or manifest; the offline regression uses that mode. Do not rebuild image files while a hardware harness may read them. A wrong original hash, mismatched patch bytes, overlap, malformed Intel HEX, invalid header/checksum or oversized image is rejected. `hardware_approved: false` remains intentional: building an image does not authorize a hardware operation.

Simulation runs through the original H2C dispatcher and native sender. Version 1 covers 10 cases; version 2 covers 103 cases including arithmetic boundary values, unknown opcodes, invalid index and reserved operands, and corrupt envelope checksums. Undumped ROM routines are modeled substitutes. This is offline evidence, not a replacement for captured hardware execution.

The CLI validates by default. See [README-program.md](README-program.md) for explicit execution on an already prepared adapter. It does not load firmware, change a driver or associate Wi-Fi. The program format has no jumps, raw addresses or native-code upload. Host memory commits only after successful execution and audit logging; errors stop the session. The underlying native client must remain single-owner and must not be reused after a timeout.

## Controlled physical regression

These commands perform hardware operations and rely on the established recovery environment. Confirm the exact USB identity, independent Ethernet, original archive hashes, matching kernel/helper module, WSL `wlu1`/`1-1:1.0` mapping and private authorized network configuration first.

```bash
# New labels only; existing evidence directories are never reused.
bash hardware_unified.sh v1-01 association ccx unified-v1 normal
bash hardware_unified.sh v2-02 association ccx unified-v2 throughput
bash hardware_unified.sh v2-03 association production unified-v2 throughput
```

The labels above identify recorded runs; select a new label for an actual repeat. `ccx` temporarily uses the already validated one-shot TX-report instrumentation; `production` retains the installed CU module. Both retain the small H2C helper. The driver sources, matching kernel build tree, imported-symbol checks and ABI caveats are documented in `../native-extension/README.md`. Do not force module loading on a different kernel.

The v2 workload fills all 16 **host** bytes through bounded instruction steps, verifies 20-second host retention during traffic, reads them through streamed LOAD operations, replaces five program families repeatedly, rejects malformed programs/requests, and reconnects Wi-Fi. It waits separately for WPA completion and DHCP address/route restoration. A `mixed-result.json` checkpoint records completed work before optional TCP probes; it is not whole-run success.

Throughput additionally uses the explicitly launched Windows sink with one exact source IP, fixed port, four deterministic 2 MiB transfers, no command API and a 600-second lifetime. Launch a fresh sink for each complete paired run; the earlier attempt to reuse a nearly expired sink did not establish a reliable test endpoint. The PowerShell launcher uses a unique evidence directory and owns/removes only its temporary firewall rule. Verify its `server-ready.json` before starting. Test-address assumptions are deliberate and must be rechecked before reuse.

Every harness run restores original firmware, checks stock heartbeat/readiness, unloads the helper and any isolated CU module, checks the installed module hash, restores the firmware search path, and brings the test interface down. Returning USB ownership to Windows is a separate final host step. Recovery failure ends experimentation. The private `REDACTED_NETWORK` profile remains outside this project, root-only; no credential is copied into artifacts.

## Remaining engineering boundary

Dedicated adapter SRAM still lacks a defensible ownership proof. All known TX pages are assigned, and direct-address scans do not exclude ROM/indirect/DMA accesses. Host backing provides useful programmable behavior without speculative writes. A future self-contained adapter VM requires an explicitly reserved region with validated address mapping and all owners excluded.

Packet loss is reported separately from correct bytecode results. The tests are finite observations, not production qualification. Root cause requires matched workload controls and better receive-path evidence; counters unsupported or synthesized by this driver cannot establish radio reliability. The bridge design remains a document, with authentication and encryption on the host and only bounded operations exposed.
