> Historical public export. Some original raw records and full modified images are withheld.
> Read the [publication scope](../../docs/publication.md) before using original hash receipts or hardware instructions.

# Edimax USB qualification and reliability evidence

This area contains Edimax USB descriptors, firmware observations, reliability
trials, source analysis, and stock restoration evidence. The former Wi-Fi-to-PS4
receiver objective is discontinued. Historical mentions describe the original
experiment and do not define current functionality or future work.

Run `py -B tools/verify.py` from the project root for current offline checks.
See [source provenance](../../docs/development.md). Original manifests and
hardware evidence are preserved; reviewed source changes are tracked separately.

## Artifacts

| Artifact | Purpose |
|---|---|
| [USB and standalone research](research-usb.md) | Exact-source analysis, ownership limits and A/B/C comparison |
| [Direct descriptor verifier](verify_descriptors.py) | Compare five physical states and corroborate results against USB trace |
| [Descriptor evidence](hardware/descriptor-verification.json) | Unchanged descriptors, pre-initialization status and HID query STALL evidence |
| [Read-only descriptor probe](descriptor_probe.py) | Direct standard USB IN requests and bounded status reads |
| [Descriptor-cycle harness](descriptor_cycle.sh) | Original/unified volatile loading and stock recovery |
| [Reliability harness](reliability/README.md) | Alternating paired trials with common traffic and polling |
| [Recovery](RECOVERY.md) | Scoped recovery and evidence interpretation |

## USB findings from this mission

All five states returned identical device, configuration, string and device-qualifier descriptors: driver bound with interface down; driver unbound; original image before interface-up; original running; unified running. Direct `libusb_control_transfer` results contain full descriptors. USBmon corroborates transfer lengths and the first 32 bytes; its text format truncates longer payloads. Sysfs descriptor caching is not the basis for comparison.

The device is USB 2.0 high speed, EP0 packet size 64, one 46-byte configuration, one vendor-specific `ff/ff/ff` interface, alternate 0. Endpoints are bulk IN `81`, bulk OUT `02`/`03` (512-byte packets), and interrupt IN `84` (64-byte packet, bInterval 1). At high speed that interval describes 125 microseconds, not demonstrated input latency.

Before runtime initialization, status at the previously verified firmware-status register was `04000300` (init-ready clear), with diagnostic `eaea`. Running stock and unified images reported `c6000300`, with stock `c650/c750` and custom `9650/9750` heartbeat families. Standard USB enumeration was available in all states.

While driver-unbound, standard HID descriptor (`0x21`) and report-descriptor (`0x22`) requests returned libusb PIPE and USBmon completion `-32` (STALL). Driver-bound interface-recipient requests returned libusb IO errors; no matching wire requests were identified in the incomplete capture. Their cause is unverified, and they are not additional proven device STALL observations. Other-speed configuration returned zero bytes, so no full-speed endpoint layout is claimed.

No descriptor writes, guessed SIE accesses, HID-class configuration writes, EEPROM/eFuse/OTP writes or new firmware patches were attempted. Unchanged descriptors do not prove immutable descriptors. The missing prerequisite for a HID proof of concept is an established volatile descriptor/SETUP/interrupt-report programming interface. Register names alone do not meet that prerequisite.

## Standalone boundary

This mission's pre-initialization/unbound measurements are **warm observations**, not a verified power-only cold boot. The adapter had previously been attached to Windows. No claim is made that ROM or eFuse was dumped, or that a cold boot without any intervening driver download was captured.

The source and physical load sequence establish the usable path: the host selects TMSC firmware, downloads it, configures the MAC/RF, and runs association/security/network software. The unified programs, program counter and application buffer reside on the host. There is no demonstrated startup from USB power to custom Wi-Fi-to-HID behavior. The driver's “Boot from EEPROM/EFUSE” message refers to configuration autoload and is not evidence of an executable image booting from that storage.

## Scope after project separation

This area retains Edimax USB findings, firmware observations, reliability trials,
and recovery evidence. The Wi-Fi-to-PS4 receiver has been discontinued. Its
controller code is no longer an active component. Original controller records
are sealed in `../../retired/` for historical inventory verification only.
No receiver hardware selection or console compatibility milestone remains.

## Alternating Wi-Fi measurements

Six completed trials in [alternating-02](hardware/alternating-02/summary.json) used the same production CU driver, 600 gateway pings at 0.2-second intervals, original C2H collector, five-second settling time and two-second telemetry. No custom instructions were requested in this primary comparison: it tests the presence of the firmware patch, not active bytecode load. Each trial independently associated and obtained the scoped address; default route/DNS and cleanup checks passed.

| Trial | Image | Pings received / 600 | Loss | Mean RTT of received replies | Median reported signal |
|---|---|---:|---:|---:|---:|
| 1 | Stock | 379 | 36.83% | 9.873 ms | -38 dBm |
| 2 | Unified | 263 | 56.17% | 9.495 ms | -38 dBm |
| 3 | Stock | 550 | 8.33% | 9.621 ms | -38 dBm |
| 4 | Unified | 599 | 0.17% | 8.501 ms | -38 dBm |
| 5 | Stock | 371 | 38.17% | 10.330 ms | -42 dBm |
| 6 | Unified | 600 | 0% | 8.344 ms | -40 dBm |

Stock delivered 1,300/1,800 and unified 1,462/1,800. These sequential observations do not demonstrate a firmware improvement: pair ordering reversed, radio conditions and device state can drift, and ICMP outcomes are correlated in bursts. All six observed zero native/custom C2H events and no event sequence gaps; no native report was deliberately requested. Event inactivity is not a native-event interoperability test.

[Transport analysis](hardware/alternating-02/transport-summary.json) found no negative USB statuses in the captured records, but capture counters reported **3,376 lost text records**. Errors in omitted records cannot be excluded. The traces contain EP0 vendor traffic and bulk `81`/`02`/`03`; no interrupt `84` URBs were observed. This does not prove that endpoint is unusable. Direct `/mnt/c` trace output may add observer overhead; the later historical-workload repeat stages its trace in Linux `/tmp` as before.

The exact source and observed RX descriptors confirm hardware FCS-error flags and a driver path that discards such frames. They do not identify the lost gateway packets. Trial 6 still had 1,605 CRC-flagged first descriptors while delivering every ping; trial 5 lost 229 pings with fewer flags and no deauthentication. AP reason-34 low-ack deauthentications occurred in trials 1–3, but some loss preceded them, and the largest bounded reply gap (34.711 seconds, stock trial 5) had no matching deauthentication. Source-backed interpretation and per-trial correlations are in [the USB investigation](research-usb.md).

**Root cause remains unresolved.** A read-only snapshot found Wi-Fi power save off and USB runtime power active. That is not a continuous power-state trace. These data justify neither speculative firmware scheduling changes nor a claim that the extension is the sole cause. Useful next diagnostic controls are a matched native-Linux versus USB/IP comparison and trustworthy AP-side/over-the-air evidence; no AP configuration was changed here.

The first harness attempt, `alternating-01`, failed before association because it queried the supplicant socket too early. Its failed result and successful stock restoration remain preserved. The readiness loop was corrected, logged and tested before `alternating-02`; this startup failure is not counted as a Wi-Fi packet-loss trial.

The unchanged historical mixed-workload code was also attempted in `hardware/mixed-repeat-01`, with capture staged in Linux `/tmp`. Stock firmware delivered **410/600 pings (31.67% loss, mean received RTT 7.600 ms)**. The preserved 98% stock gate stopped the run before helper loading, experimental-image loading or custom instruction execution. Thus the exact historical 600/600-stock versus 550/600-patched comparison could not be reproduced on an acceptable stock baseline. This attempt is retained as a failed comparison, not a successful patched trial. Its `loaded-manifest.json` records the planned candidate, not proof that it was loaded. Original runtime recovery passed. [Independent failure verification](hardware/mixed-repeat-01/failure-summary.json) also confirms zero text-capture loss in this attempt; dropped trace records are therefore not an explanation for its lost pings. Fifteen bulk-IN ENOENT cancellations occur in the complete lifecycle trace, which includes restoration; they are retained without classifying them as measurement-period failures.

## Final restoration and remaining limits

At 22:58:41 EST on November 2, 2026, Windows verification (original target withheld or unavailable; see [publication scope](../../docs/publication.md)) confirmed device OK, problem code 0, original `rtwlanu_oldic.inf` driver `1027.4.630.2015`, USB not shared, Ethernet Up and Wi-Fi disconnected. Before detaching, original Linux firmware readiness/heartbeat and the installed module hash were verified; the H2C helper was absent and the firmware search path restored. Windows Wi-Fi association was not tested. The observed Linux/USB-IP packet-loss problem remains unresolved despite successful firmware and USB ownership restoration.

All **17 recovery files**, **378 prior native artifacts** and **479 unified artifacts** remained hash-identical in [preservation verification](preservation-check.json). No onboard persistent-memory backup is claimed. The new controller/research artifacts are separate from recovery originals.

The physical USB-descriptor comparison, six passive network trials, failed historical comparison and stock recovery are actual hardware observations. Cold power-only boot, writable descriptors, HID enumeration on Edimax, PS4 acceptance/authentication, and a replacement receiver are unverified. There is no active replacement receiver or console qualification plan.

## Verify the delivered archive without changing evidence

Run `python firmware-research/crystallink/verify_artifacts.py` from the repository root. It reads every file in `ARTIFACT-SHA256.json` and performs no hardware operations or writes. The inventory excludes itself and Python caches. Development scripts that regenerate evidence should be run in a separate working copy after sealing; original trial directories must never be reused. `verify_failed_mixed.py hardware/mixed-repeat-01 --check`, from this directory, independently checks the retained failed comparison without rewriting its summary.
