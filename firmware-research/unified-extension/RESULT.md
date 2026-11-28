# Unified firmware results — 2 November 2026

**A single firmware image executes streamed bytecode while retaining the native Wi-Fi firmware and event sender.** The program, program counter and 16-byte application state are host-backed. No independently owned adapter SRAM has been established. This is the authorized fallback design, not a self-contained on-device VM.

The expanded image is `manifests/unified-v2.bin`, 16,344 bytes, SHA-256 `edf34dfa20107fd48501f2cf7a937d85b7fef4e7ea6b325a5471f74851a75a42`. Its 215-byte appendix implements the device instruction steps; original dispatcher, sender and interrupt code remain unchanged apart from the documented dispatch-pointer and heartbeat patches. `PROTOCOL.md` contains exact formats and ownership.

## Verified functional integration

The first integrated profile (`hardware-v1-01`) completed 60 program replacements using five legacy ADD8 variants while associated with `REDACTED_NETWORK`, with 61 custom replies and three genuine native reports. USB traces independently verified the requests, responses, acknowledgments and unmodified native sender. Gateway delivery was 100/100 patched and 99/100 original.

The expanded profile in `hardware-v2-02` completed 220 program executions across 24 distinct programs, 754 custom responses and four genuine native events. This includes LOAD, STORE, ADD8, SUB8, unsigned CMP, RETURN, host-buffer fill/readback, a 20-second host-state idle interval, and execution after Wi-Fi reconnection. No firmware-window writes occurred between custom requests. All observed device instruction results were independently reconstructed from captured USB transactions and compared with the program log. Four invalid firmware requests returned the intended error status; three malformed programs were rejected on the host.

That trial did **not** pass its whole network workload: patched gateway delivery was 499/600, and a subsequent TCP connection timed out. Its `independent-verification.json` explicitly records `whole_workload_passed: false`. Protocol correctness and active Wi-Fi operation do not establish wireless stability.

The application memory claim is exactly **16 host-owned bytes validated, 0 independently owned adapter SRAM bytes verified**. The 48-byte program and 16-instruction limits are deliberate software bounds, not measured hardware capacity. Host STORE commits once after complete execution and audit-log flushing. The packet mailbox is used only for normal transient communication.

## Final functional run

`hardware-v2-05` completed its functional checks using the installed production CU driver, the expanded firmware and the bounded retry client. It executed **347 uploaded/replaced programs (151 distinct encodings)** and returned **882 validated responses**. `verify_hardware.py` independently matched all 882 USB requests, double reads and acknowledgments, checked every arithmetic/program result, and found no response-payload writes by the host, no native sender sequence gaps, no trace loss and no firmware-window write between requests.

The intentional host omission produced exactly one quarantined timeout; its dropped payload was absent from USB, and the retried ADD returned 16. The retired nonce was not reused. No natural request timeout occurred in this run. Late-response handling has offline fake-backend coverage, not an observed late-response hardware test.

Both original and patched profiles reconnected and completed two 2 MiB TCP uploads to the scoped Windows peer. All four receiver/client records agree on length and SHA-256 `91d3beb88a9b2f778a6c44a1c53b63d3c79931845a9aef84b3fb414610bd1938`. The patched profile completed 44 program callbacks in the burst probe and 83 in the paced probe; these probe totals do not assert that every callback began and ended within the TCP transfer interval. The same firmware's four-native-event coexistence evidence comes from the separate `hardware-v2-02` run; no native reports were requested in the final production-driver run.

| Measurement, final paired run | Original | Unified |
|---|---:|---:|
| Two-minute mixed gateway delivery | 600/600 | 550/600 |
| Mixed ping loss | 0% | 8.33% |
| Mean RTT of received mixed pings | 12.321 ms | 11.113 ms |
| Reconnection WPA time | 1.576 s | 1.588 s |
| Reconnection until IPv4 ready | 7.413 s | 7.675 s |
| Pings after explicit reconnection | 20/20 | 20/20 |
| Burst upload | 3.412 Mbps | 3.813 Mbps |
| Burst concurrent ping delivery | 19/26 | 19/25 |
| Paced upload (2 Mbps configured) | 1.980 Mbps | 1.924 Mbps |
| Paced concurrent ping delivery | 41/43 | 34/45 |
| Successful command median / maximum | — | 7.564 / 11.202 ms |
| Client CPU / total elapsed | 7.342 / 153.372 s | 8.729 / 158.901 s |

**This is functional integration, not production stability.** Packet loss remains material. Lower RTT of received packets and a faster single burst are not evidence of a performance improvement. The command timings cover successful attempts; the intentional omission/retry took about 2.257 seconds separately. Initial association time includes that probe for the patched profile and is therefore not a fair association comparison. CPU is the Python client process, not whole-host utilization. The sequential, single paired run and previous stock failures do not isolate firmware, traffic, USB/IP, RF or host contributions.

The receiver completed all four verified transfers with empty stderr and cleanup. Windows PowerShell's process object reported a blank/unavailable exit code, producing `host-error.txt` containing only `Sink exited with`. The network verifier records that limitation rather than asserting process exit 0; it separately verifies the four independent payload records and endpoint cleanup. The launcher was corrected afterward to refresh/wait for the process and explicitly validate receiver records when exit status is unavailable. That reporting correction was syntax-checked; another network run was unnecessary for the already recorded payload evidence.

## Failures and diagnosis retained

| Run | Observation and handling |
|---|---|
| `hardware-v2-01` | Stock firmware delivered 600/600 pings, but the harness tested reconnection before DHCP restored its IPv4 address. The ping selected a different source. Fixed by waiting for both the exact test address and scoped route. Stock recovery passed. |
| `hardware-v2-02` | Expanded bytecode/native-event checks passed, but packet delivery degraded and TCP timed out. Full run failed and recovery passed. The nearly expired receiver was not a sufficiently controlled endpoint for a repeat. |
| `hardware-v2-03` | Production-driver stock baseline also degraded: 398/600 pings, 2/20 after reconnect, TCP timeout while the Windows listener and scoped rule were still active. Custom firmware was never loaded in this run. Recovery passed. |
| `hardware-control-01` | Stock-only test without custom firmware or mailbox polling already lost packets; association later dropped with reason 34. The polling-on condition therefore was not a matched comparison. Packet capture preserved 170 packets with zero kernel capture drops. Recovery passed. |
| `hardware-v2-04` | After the user physically power-cycled the adapter, stock recovered to 599/600 pings and two correct 2 MiB uploads. Expanded firmware later encountered a command timeout during low-ack deauthentication/reassociation. All 604 custom requests actually found on USB had correct replies; the next attempted request never appeared on USB. Recovery passed. |
| `hardware-v2-05` | Bounded retry client and controlled host-omission check; all program, reconnection, TCP-integrity and recovery checks completed. Packet loss remained and is quantified above. |

The control capture shows ARP exchange with the Windows test peer, repeated outgoing TCP SYNs, and no received SYN-ACK. The supplicant/kernel reported reason 34; exact kernel source `include/linux/ieee80211.h:1855` names it `WLAN_REASON_DISASSOC_LOW_ACK`. This localizes an observed link/transport failure but does not identify RF interference, device state, USB/IP or Windows filtering as the sole root cause. Power cycling improved the next stock baseline; that is an observation, not proof of a thermal or hardware defect.

Counters require care: exact-tree `rtlwifi/usb.c` marks ACK in its USB completion path before deriving actual over-the-air delivery, and mac80211 RX-drop-misc aggregates processing drops. Zero reported TX retries/failures cannot prove a clean RF path; RX-drop counts cannot be equated directly with lost ping packets. See `research-performance.md` for source pointers.

## Submission reliability fix

The native exported H2C submission function returns `void` and contains silent early-return paths. The helper's successful five-byte write therefore means the API was called, not that a request reached the USB device. `timeout-usb-analysis.json` and the independent `hardware-v2-04` verification distinguish this from a failed custom instruction: 604 wire requests and 604 valid responses, followed by a host attempt absent from the wire.

`unified_client.py` adds at most three attempts, two seconds each with a 250 ms backoff, only for the proven stateless valid operations. Every timed-out nonce is quarantined for the rest of the session and never reused. Late replies to quarantined nonces are logged and excluded from subsequent transactions. Unknown/malformed requests are not retried, and ambiguous status, sequence gaps or exhausted attempts stop the session. Program memory still commits only once after successful completion. This is idempotent retry, not exactly-once execution.

The hardware harness includes a controlled host-side omission test: suppress one ADD request before any USB write, let the client time out and quarantine its nonce, then require a real retried device response of 16 for 9+7. It does not inject a device fault, alter a driver or write a persistent location. Its physical evidence is separate from fake-backend tests and from naturally occurring submission loss.

## Development platform and limits

The CLI validates complete versioned sessions before opening USB. Programs are at most 16 fixed instructions; memory indices are 0–15; loops, raw addresses and native-code upload are absent. It is confined to one controlling thread. Validation, partial-execution failure, final log failure, retry bounds, late responses, nonce wrap/quarantine and thread guards have offline tests. The firmware model covers 10 v1 and 103 v2 cases using explicit ROM substitutes. ROM timing, all MMIO effects and asynchronous interrupts are not fully modeled.

`verify_all.py` passes 25 host tests, checks fresh builds without rewriting images, links preserved simulator inputs to those image payloads, checks physical evidence and the final two-endpoint network records, and rechecks all 378 prior native artifacts plus the earlier 536-transaction legacy regression. Legacy images remain untouched. `build.py` reuses the previously tested pure builder and validates exact originals, patch bytes, size, header length and terminal XOR16. None of these checks constitutes cryptographic firmware attestation.

The native event collector remains userspace because this exact CU driver has no C2H mailbox consumer. It preserves raw native events; it does not add native TX-report rate control to the Linux stack. The secure bridge remains a design only, with authenticated encryption on the host and an operation allowlist. No remote command service was enabled.

## Remaining engineering milestones

1. Establish repeatable radio/USB/IP baseline quality and locate the low-ack failure using matched controls and trustworthy receive/TX feedback; do not attribute it solely to custom firmware.
2. Validate longer mixed runs and recovery with the bounded retry client, preserving unsuccessful trials and distinguishing API submission from wire delivery.
3. Reserve adapter SRAM only after proving an allocation, address mapping and exclusion from firmware, ROM, DMA and interrupt ownership. Until then, keep programs/state on the host.
4. Integrate verified native TX-report feedback into a driver only after mapping frames and report semantics; synthesized ACK counters are insufficient.

Final restoration was verified at 21:15:14 EST on November 2, 2026: Windows device status OK, problem code 0, original driver `1027.4.630.2015` and INF `rtwlanu_oldic.inf`, Edimax USB not shared, Ethernet Up, and Wi-Fi disconnected. All 17 recovery files were readable and hash-identical. No test listener or temporary firewall rule remained. See `windows-final.json`, `usbipd-final.txt` and `backup-verification-final.json`. Linux stock firmware readiness and functional Wi-Fi tests are distinct from the final Windows enumeration check; Windows association was not tested.

The recovery procedure is in `RECOVERY.md`. No EEPROM, eFuse, OTP or other persistent device storage was written, and no onboard persistent-memory backup is claimed.
