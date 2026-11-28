# Hardware results — 2 November 2026

**Native Wi-Fi, custom 8051 instructions and genuine Realtek C2H events coexisted on the physical Edimax adapter under the defined mixed workload.** The final tested image is `manifests/native-wait.bin`, SHA-256 `2f7a74a9732c5a4c970b98cc804bcb192d6976dd863b80c62eb570d20f1f6326`. Stock firmware and driver configuration were restored. Windows reports OK, problem code 0, original driver `1027.4.630.2015`, and USB is no longer shared.

The project now has a reproducible native command extension. It does **not** yet have independently allocated application SRAM or a dynamic bytecode interpreter that coexists with Wi-Fi. The previously proven legacy interpreter is preserved and regression-checked, not silently reclassified as a native integration success.

## Evidence of execution and native event coexistence

`hardware-ccx02` is the decisive run. Both firmware profiles associated with authorized SSID `REDACTED_NETWORK`, completed WPA2-PSK/CCMP, acquired IPv4 by DHCP, and sent 100 gateway pings. The patched image ran PING plus 300 varying ADD requests. A narrow isolated driver instrument requested three native TX reports during each profile's ordinary unicast traffic.

`verify_coexistence.py` independently reconstructs requests and responses from USB capture rather than relying only on client success messages. It verified:

- 301 custom requests submitted through all four native H2C slots (76/75/75/75) and 301 correct firmware-generated results.
- Three native events in the patched run interleaved with the custom events, with contiguous modulo-256 native sender sequence numbers.
- Three native events during the stock baseline.
- All 307 frames read twice identically before 307 successful host acknowledgments; zero host writes to C2H payload registers.
- Six USB TX descriptors with the one-shot report bit set and valid XOR descriptor checksums, matching the six requested reports.
- No USB monitor records lost; original stock sender bytes unchanged; successful original-firmware restoration.

The exact three native frames captured during the patched run were:

```text
831601060013000001c4
836700050010000001c4
83b9000e0010000001c4
```

Header `83` means an eight-byte native event with ID 3; the second byte is the sender sequence. Payload field meanings beyond the traced native reporting path were not reverse-engineered completely. Detailed output is in `coexistence-verification.json`; raw host records and `usbmon.txt` remain in the run directory.

The report-request bit is supported by the [FreeBSD RTL8192C TX descriptor definition](https://github.com/freebsd/freebsd-src/blob/main/sys/dev/rtwn/rtl8192c/r92c_tx_desc.h) and [ordinary TX implementation](https://github.com/freebsd/freebsd-src/blob/main/sys/dev/rtwn/rtl8192c/r92c_tx.c), with a second implementation in the [pinned Realtek-derived CU driver](https://github.com/pvaret/rtl8192cu-fixes/blob/e5c01a328d2a17f6e6553e30c9cf546076d61021/hal/rtl8192c/usb/rtl8192cu_xmit.c). The latter is a community repackaging, not an official Edimax release. The actual physical test, descriptor checks and firmware trace connect those source observations to this adapter.

## Wi-Fi and command measurements

### Mixed native events and custom commands

| Measurement, `hardware-ccx02` | Original | Native extension |
|---|---:|---:|
| Association time | 1.768 s | 1.775 s |
| Gateway pings received | 100/100 | 100/100 |
| Mean gateway RTT | 24.699 ms | 18.580 ms |
| Genuine native reports | 3 | 3 |
| Custom replies | 0 | 301 |
| Custom response median / maximum | — | 7.740 / 8.999 ms |
| Native sender sequence gaps | 0 | 0 |
| Client process CPU time | 0.896 s | 1.218 s |
| Total scoped workload time | 19.657 s | 20.909 s |

Both stayed associated through their workload and disconnected as requested. Default WSL routes and DNS were unchanged. These are one paired trial, not statistical latency or efficiency improvements. CPU values cover the Python client process, not total kernel/host utilization.

### Bounded TCP upload while custom commands execute

`hardware-throughput02` used the installed production CU driver, the final native-wait firmware and a local Windows peer. Each profile uploaded exactly 8 MiB of deterministic data bound to `wlu1`. Both endpoints recorded matching SHA-256 `7d212b9c884f5c77896de960ae17cc341cda43b14d6a971f34ca29ebd4badf7f`. `verify_performance.py` compares the independent Windows receive records with the Linux result and command timestamps.

| Measurement | Original | Native extension |
|---|---:|---:|
| Receiver-measured TCP upload | 3.323 Mbps | 4.352 Mbps |
| End-to-end upload including connect/reply | 3.236 Mbps | 4.310 Mbps |
| Gateway pings received during load | 20/30 | 22/30 |
| Mean RTT of received pings | 218.872 ms | 110.537 ms |
| Commands completed during TCP transfer | 0 | 200 |
| Total custom commands, including preflight PING | 0 | 201 |
| Custom median / maximum | — | 6.776 / 10.042 ms |
| Client process CPU / elapsed | 1.712 / 28.936 s | 1.734 / 24.766 s |

The TCP transfers completed intact and the connections remained associated. ICMP loss and high RTT occurred under load with both profiles. Do not infer a firmware performance gain from these single sequential runs. USB/IP, active USB capture, polling, RF conditions and the host path are not isolated variables. Sustained throughput, reconnect cycles, power management, long-term stability and total host CPU remain uncharacterized. No native reports were requested in this throughput run; mixed-report evidence comes from `hardware-ccx02`.

The temporary peer accepted only the scoped IP and two fixed-size transfers, exposed no device control, and exited. Its firewall rule was removed. `throughput-host-03` contains the actual two transfers. Earlier host attempts expired unused; they are preserved.

## Test history, including failures

| Evidence | Outcome |
|---|---|
| `hardware-01` | Stock and patched scan succeeded; 215 custom replies, zero trace loss, no naturally emitted native reports. This alone did not prove coexistence. |
| `hardware-association01` | Stock association/DHCP succeeded; harness lease parsing failed because IPv4 was not explicitly selected. Recovered; fixed to `dhcpcd -4 -U`. |
| `hardware-association02` | Stock 30/30 and patched 29/30 gateway replies; 201 custom replies. Both restored. |
| `hardware-ccx01` | Genuine reports observed, but early mailbox-busy return dropped a custom request. Timeout was detected and stock recovery succeeded. |
| `hardware-ccx02` | Removed early return and delegated waiting to unchanged native sender. Full mixed-event test passed as described above. |
| `hardware-throughput01` | Normal association comparison only: the throughput argument was omitted. No TCP measurement is claimed. |
| `hardware-throughput02` | Correct throughput argument supplied; both two-endpoint 8 MiB checks passed with 200 concurrent custom commands. |

## Offline validation and limitations

`verify_release.py` passes 12 builder/client unit checks, preserved 536-transaction historical evidence, independent scan/mixed/TCP verifiers and byte-identical assembly-to-image rebuilds for both native profiles. The Linux client uses `fcntl`; attempting its test import on Windows failed as expected for the platform, then the complete suite passed in WSL.

Firmware emulator evidence is separate: eight dispatcher/sender cases, native/custom interleave, and busy-sender acknowledgment/timeout models passed. ROM generic reads and delay routines are substitutes, not ROM dumps. USB timing, all MMIO effects and full asynchronous execution are not modeled. Only captured physical results establish the hardware conclusions.

The native collector preserves and acknowledges native C2H reports in userspace; this exact CU driver has no native C2H consumer. It does not add a TX-report rate-control callback to Linux. Three native reports during 301 custom replies are a defined coexistence test, not an exhaustive event-load proof. A stalled collector may cause the stock 1,000-iteration sender timeout, whose wall-clock bound is unknown. No automatic custom retries, production daemon, authenticated remote bridge or arbitrary execution interface was added.

## Memory and live programming

See `PROTOCOL.md` and `research-sram.md`. **No independently owned retained application SRAM is verified.** Known firmware scratch, interrupt scratch, stack and all configured TX LLT pages are already owned. Literal-address absence does not establish freedom from indirect, ROM or DMA access. Cross-chip packet-debug register names are insufficient evidence for safe CU access. No guessed writes or allocation sweeps were performed.

The extension has 145 bytes of new executable CODE and uses existing synchronous H2C scratch. It cannot retain an uploaded program alongside Wi-Fi. The legacy four-byte mailbox state, loader-initialized 32-byte table and ADD8 uploaded programs remain independently documented historical achievements. Interpreter expansion was deferred under the mission's requirement to establish memory ownership first.

The next milestone is an explicit reservation of a source-supported volatile region, including all firmware/ROM/DMA owners and verified address mapping, followed by small bounded retention tests during native traffic. Until that proof exists, there is no defensible usable-SRAM capacity number beyond zero verified bytes.

## Restoration and preservation

Every completed or failed hardware harness invoked stock recovery. The final run verified checksum-ready/init-ready, original `c650/c750` heartbeat and absence of custom `9650/9750`; unloaded the helper; verified the installed CU module hash; brought the test interface down; and restored the prior empty firmware search path. The isolated CCX driver was unloaded and replaced by the unchanged installed CU module after its runs.

Final Windows checks in `windows-final.json` and `usbipd-final.txt`: device OK, problem code 0, INF `rtwlanu_oldic.inf`, version `1027.4.630.2015`, Ethernet Up, Wi-Fi disconnected, Edimax not shared. This matches the original Windows state; Windows association was not separately tested. Both original and patched Linux Wi-Fi functionality were physically tested. All 17 recovery archive files remained readable and hash-identical (`backup-verification-final.json`). No firmware ROM, EEPROM or eFuse backup is claimed. No persistent device memory was written.

The private Wi-Fi configuration remains root-only outside the research archive for future authorized tests. No key is in chat or research evidence. See `RECOVERY.md` for actual recovery paths and their limitations.
