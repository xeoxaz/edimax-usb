# Retained code-RAM experiment

## Scope of achieved result

Physical hardware retained and returned 16-byte and 32-byte custom tables
while firmware continued running. Each size was tested with two independent
patterns across separate firmware initializations, with early and late sample
sets separated by at least 20 seconds. This is **loader-initialized CODE-space
storage**, not a runtime-writable data buffer. Full Level 4 as requested is
not achieved: no safe retained XDATA/IRAM buffer or runtime WRITE was proven.

The experiment also executed a 39-byte appended custom reader routine on
hardware. Loading it still requires the normal full firmware initialization;
no separately uploaded program was run without reinitialization.

## Construction and ownership

The existing image payload, including its old checksum bytes, is retained
except for the previously studied ten-byte diagnostic hook at 0x5136–0x513f.
That hook jumps to a new reader at 0x7ede–0x7f04. The table begins at 0x7f05:
16-byte variant ends at 0x7f14, 32-byte variant at 0x7f24. A new trailing
checksum is added and the header RAM-code length updated. Whole-file sizes
are 16,184 and 16,200 bytes, respectively, below the driver's 0x4000-byte
file limit. This limit is a loader constraint, not a hardware-capacity claim.

The added reader performs the original ADD to preserve arithmetic flags,
saves/restores B using the already-tested one-byte temporary stack frame,
bounds an index with a mask, reads a byte with MOVC, publishes index/data in
the existing diagnostic registers, restores A and DPTR, and jumps back to
0x5140. It never writes to the table from MCU code. All new writes to CODE
storage occur through the established runtime firmware-download path.
No new XDATA register or speculative persistent-storage address is written.

Simulation covered 32 cases for the 16-byte variant and 64 cases for the
32-byte variant (all indices, both toggle states), checking results and
restored A, B, SP, DPTR, and PSW. Original SHA256 and allowed modifications
are checked by the builder. Hardware acceptance and MOVC readback establish
these specific added addresses as usable in this firmware configuration;
they do not establish the entire chip's memory map.

## Hardware results

Each early/late set contains 600 raw reads. Every index had at least six
correct observations in every 32-byte set, and at least nineteen for 16-byte
sets. Firmware checksum and initialization-ready status passed before every
sample set. Four stock-firmware restorations also passed.

| Table/pattern | Early valid / 600 | Late valid / 600 | Idle gap |
|---|---:|---:|---:|
| 16 bytes, pattern 0 | 483 | 468 | 20.105 s |
| 16 bytes, pattern 1 | 493 | 490 | 20.117 s |
| 32 bytes, pattern 0 | 502 | 475 | 20.134 s |
| 32 bytes, pattern 1 | 493 | 497 | 20.124 s |

The two diagnostic bytes are not an atomic message: the firmware writes
the value before its index and interrupt handlers also publish diagnostics.
The remaining samples include mixed adjacent pairs and interrupt markers.
They are preserved in full, not silently discarded. Coverage checks compare
each pair with the independently generated expected table. This procedure
verifies these known patterns; it is not a reliable general READ protocol
for unknown data. Firmware checksum readiness does not replace those checks.

## Capacity and memory classification

| Memory / region | Classification | Measured capability |
|---|---|---|
| Added CODE table 0x7f05–0x7f24 | Custom load-time data | 32 bytes read after idle retention, two patterns |
| Added CODE routine 0x7ede–0x7f04 | Custom executable instructions | 39 bytes executed after full firmware initialization |
| Internal stack next byte above observed SP=0xc1 | Firmware stack, temporary allocation only | Prior one-byte PUSH/POP test; not retained storage |
| XDATA 0x8acc and other initialized variables | Firmware-owned | No general scratch reservation |
| 0x01c4–0x01c5 | Hardware-visible shared diagnostics | Indexed observation only, not RAM allocation |
| Packet-buffer pages | DMA, TX queues, beacon/loopback ownership | No exclusive custom page reserved |
| Remaining code/IRAM/XDATA | Unknown ownership/capacity | No free-space or total-capacity claim |
| EEPROM/eFuse/OTP | Persistent device state | Untouched; not backed up |

Physical total RAM capacity remains undocumented by this investigation.
Confirmed retained **runtime-writable** custom storage remains zero bytes.
Confirmed load-time initialized table storage is 32 bytes. Neither the loader
file-size limit nor untested stack headroom is interchangeable with those
measurements. No power-loss retention is expected or claimed.

## Reproduction and artifacts

- build_code_retention.py creates bounded 16/32-byte, pattern-0/1 images,
  metadata, checksums and Intel HEX files.
- test_code_retention.sh loads one named image, captures USBmon traffic,
  takes early and late samples and restores stock firmware on exit.
- sample_code_table.py uses only fixed-address USB IN requests. It checks
  readiness, classifies all pairs and enforces complete repeated coverage.
- verify_retention_evidence.py rechecks hashes, raw sample interpretation,
  coverage, elapsed intervals and stock restoration from saved logs.
- retention-experiments/ holds images, full traces, all raw samples,
  simulation logs and verified-summary.json.

The harness checks USB VID/PID before operating on the inspected 1-1 device
path. As with previous scripts, recheck interface/path assumptions before
reuse. Appended routine/table addresses are specific to the original hash.

## Restoration and remaining work

Stock TMSC was reloaded and its checksum, readiness and heartbeat verified
after every experiment. USB/IP was detached and unshared. Windows reported
OK / CM_PROB_NONE, original driver 1027.4.630.2015, Wi-Fi disconnected and
Ethernet Up. All 17 archived recovery file hashes matched. No explicit radio
scan/association was requested, and ordinary Wi-Fi functionality and RF
silence were not instrumentally tested.

No PING/WRITE/READ/INFO/CLEAR firmware command protocol is implemented. The
telemetry reader is not an authenticated or transactional command interface.
Runtime writes would require an established writable-RAM allocation and a
handshake that excludes firmware/interrupt races. Live code loading and an
interpreter likewise remain unverified. The packet-buffer and raised-stack
routes were investigated but not used because ownership or maximum stack
depth, including ROM calls, was not established.
