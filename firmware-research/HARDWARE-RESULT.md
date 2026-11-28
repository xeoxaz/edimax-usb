# RTL8188CUS physical execution result

Level 2 achieved: a changed 8051 ADD immediate executed on the physical
7392:7811 adapter. This is a small modification of the vendor firmware, not
a fully independent firmware implementation or arbitrary-program loader.

## Patch and evidence

Original TMSC SHA256: c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286.
Patched SHA256: 10f6643c3b018b2601bdf5b0565292f8bb3f8805f7cedb05b3047809e4fd6787.
File offset 0x1157 changes c6 to 96 (operand of ADD at code 0x5136);
the only other changed byte is at file offset 0x3efd in the checksum word.
The original header, size, instruction lengths, addresses, and control flow
are preserved. The original code writes the result to diagnostic register
0x01c4 followed by 0x50 at 0x01c5. No new target address is introduced.

The build checks original identity, changed-byte whitelist, image size,
instruction bytes, XOR16 invariant, and flags for inputs 0/1. uCsim compares
both toggle states. Hardware then returned:

| Image | 250 host samples | Status bytes at 0x80 |
|---|---|---|
| Original after user-confirmed physical unplug/replug | c750: 123; c650: 127 | c6000300 |
| Patched | 9750: 115; 9650: 135 | c6000300 |
| Restored original | c750: 115; c650: 135 | c6000300 |

Status contains checksum bit 2 and initialization-ready bit 6. The sampler
only sends USB vendor IN requests (request 5), not writes. USBmon captures
corroborate the returned marker data. Changing the expected results back by
restoring the original provides an A/B/A comparison. Check with
`python verify_hardware_evidence.py`. Raw evidence lives in hardware-evidence/.

## Memory findings and limits

| Address space / range | Evidence / ownership |
|---|---|
| Host register 0x0080, 4 bytes | Readiness register; read directly, not scratch |
| Firmware XDATA and host register 0x01c4–0x01c5 | Existing volatile diagnostic output; firmware-generated values independently read through USB |
| Firmware XDATA 0x8acc | Initialized and toggled by stock code; owned by active firmware, not free RAM |
| Inferred CODE 0x4000–0x7edd | Downloaded payload including final checksum; no spare-capacity inference |
| CODE below 0x4000 | Calls outside downloaded image; contents not dumped or verified |
| eFuse / EEPROM / OTP | No contents backed up and no writes attempted |

Level 3 scratch-RAM access and Level 4 capacity were not established. The
two diagnostic bytes are live protocol state, not two bytes of free RAM.
No arbitrary memory scan/write test was performed. Establishing allocation
ownership and host visibility is required before such tests.

## Reproduction and recovery

Build with offline-analysis/build_heartbeat_candidate.py. The generated
offline-analysis/heartbeat-tested.bin is the tested image. Earlier simulator
probes and the older OFFLINE-ONLY filename are not deployment instructions.
capture_original.sh records the stock baseline; test_heartbeat.sh performs
candidate and original reloads with logs and restores the firmware search path.
These scripts assume the inspected WSL USB path 1-1:1.0 and interface wlu1;
reconfirm identities after reconnecting. No automatic network association or
scan is requested, but RF silence was not instrumentally measured.

The user physically unplugged/reconnected the adapter before the patched test;
stock initialization passed afterward. Following the patched test, stock
firmware readiness and heartbeat passed again. USB/IP was detached and
unshared. Windows reported OK, no PnP problem, original driver 1027.4.630.2015,
Wi-Fi disconnected and Ethernet Up. All 17 recovery archive hashes still
matched. No Wi-Fi association/throughput test or post-patch physical power
cycle was performed; full radio functionality is therefore not claimed.

The host libusb sampler, USBmon tracing module, original WSL firmware copies,
and development tooling remain available. EEPROM/eFuse/OTP were not modified.
