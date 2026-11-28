# RTL8188CUS USB and standalone architecture assessment

This combines source analysis with the main CrystalLink experiment's recorded descriptor comparisons. The source-analysis agent performed no hardware operations. The conclusion does not substitute a driver-unbound observation for a cold-power-on test.

## Decision

**Edimax-only is a no-go for the specified PS4 receiver architecture on the evidence available.** The proven image is host-downloaded runtime code; the proven application memory, interpreter state and USB communication collector are host-backed. The supported Wi-Fi path also depends on the host. No verified mechanism has been found to install arbitrary USB descriptors, service HID class requests in the 8051, or emit arbitrary HID interrupt reports. There is no demonstrated path from USB power alone to this custom application.

This is an engineering decision, not proof that undocumented silicon can never be repurposed. A complete RTL8188CUS USB SIE/ROM specification is not available in the inspected material. Register names and successful 8051 execution do not establish a general-purpose USB device-controller API.

## Known USB interface

The preserved physical descriptor capture in `../hardware-evidence/original-lsusb.txt` reports USB 2.0 high speed, EP0 maximum packet size 64, VID/PID `7392:7811`, one configuration, one interface, alternate setting 0 and vendor-specific class/subclass/protocol `ff/ff/ff`.

| Endpoint | Transfer | Maximum packet | Observed descriptor interval |
|---|---|---:|---:|
| `0x00` | Control | 64 bytes | Not applicable |
| `0x81` | Bulk IN | 512 bytes | 0 |
| `0x02` | Bulk OUT | 512 bytes | 0 |
| `0x03` | Bulk OUT | 512 bytes | 0 |
| `0x84` | Interrupt IN | 64 bytes | 1 |

At high speed, interrupt `bInterval=1` specifies a 125-microsecond service interval; it is not an observed delivery rate or latency guarantee. These are historical descriptor facts, not a new capture. The interrupt endpoint does not imply HID capability. HID additionally requires compatible interface/HID/report descriptors, class request handling and correct report transport. Linux's HID gadget implementation illustrates the separation between descriptors and runtime report I/O. [Linux HID gadget documentation](https://docs.kernel.org/usb/gadget_hid.html)

### New physical descriptor comparison

`hardware/descriptor-verification.json` independently compares five captured states: driver bound with interface down, driver unbound warm, stock before interface-up, stock running, and unified running. The device/configuration/language/manufacturer/product/serial/qualifier descriptors are byte-identical in all five states. The configuration still exposes `ff/ff/ff` and endpoints `81`, `02`, `03`, `84`. Runtime readiness/heartbeat reads distinguish the pre-interface-up state (`04000300`, diagnostic `eaea`) from stock running (`c6000300`, `c650`) and unified running (`c6000300`, `9750`). These are observed register values, not a claim that warm pre-initialization equals cold boot.

The unbound interface actually submitted HID descriptor queries `GET_DESCRIPTOR(0x21)` and `GET_DESCRIPTOR(0x22)` and received `-32`/STALL, corresponding to libusb's `-9` pipe error. Bound-interface queries returned libusb `-1` (I/O error); no matching submission was identified in the incomplete trace. That does not establish whether failure occurred before the wire and is not verified device STALL evidence. A third STALL in the broader `lsusb` capture is a type `0x0a` descriptor query and is not a HID result.

`hardware/descriptors-usb-analysis.json` accounts for 18,826 captured URB events, EP0 standard/vendor control traffic and successful bulk-IN endpoint `81` traffic. It records 20 bulk-IN `ENOENT` cancellation completions across the lifecycle, and no captured bulk-OUT or interrupt-IN URBs in this descriptor-only test. That does not establish the output/interrupt endpoints as unusable. Control completions substantially outnumber captured submissions, and descriptor-stage capture-loss statistics are unavailable; the trace is not presented as a complete bus history. The targeted descriptor comparisons remain supported by their captured responses.

## Endpoint zero and descriptor ownership

The exact inspected kernel tree is Microsoft WSL commit `d504d40ab83839cb61942a812a99d183c42227b9`. Numbered excerpts, original source hashes and upstream URLs are preserved in `source-research/source-index.json`.

`rtlwifi/usb.c:20–55` sends vendor request `0x05` over control endpoint zero, with `bmRequestType=0xc0` for reads or `0x40` for writes, `wValue` equal to the register address and `wIndex=0`. That transport carries the firmware download itself. It therefore cannot depend on the downloaded custom routine already running. It is distinct from a general 8051 USB SETUP callback. [Exact source](https://github.com/microsoft/WSL2-Linux-Kernel/blob/d504d40ab83839cb61942a812a99d183c42227b9/drivers/net/wireless/realtek/rtlwifi/usb.c)

The generic register header names `REG_USB_SIE_INTF=0x00e0`, `REG_USB_VID=0xfe60`, `REG_USB_PID=0xfe62`, and `REG_USB_OPTIONAL=0xfe64`. Those names do **not** document access permissions, persistent side effects, live descriptor substitution, endpoint ownership or re-enumeration. No probe writes to these registers are justified by their names. `rtl8192cu/trx.c:50–76` reads SIE queue configuration and maps existing bulk output endpoints to WLAN queues; it does not define an arbitrary USB function. [Register definitions](https://github.com/microsoft/WSL2-Linux-Kernel/blob/d504d40ab83839cb61942a812a99d183c42227b9/drivers/net/wireless/realtek/rtlwifi/rtl8192ce/reg.h), [queue mapping](https://github.com/microsoft/WSL2-Linux-Kernel/blob/d504d40ab83839cb61942a812a99d183c42227b9/drivers/net/wireless/realtek/rtlwifi/rtl8192cu/trx.c)

| Descriptor information | What source supports | What remains unverified |
|---|---|---|
| VID/PID | Persistent configuration layout contains `vid` and `did`; a separate register header names VID/PID registers | Exact autoload-to-SIE path, register writability, and whether a safe volatile override exists |
| Manufacturer/product text | `rtl8192cu_efuse` includes `vendor_name` and `device_name` | Which string descriptor bytes come directly from these fields versus ROM/hardware defaults on this particular adapter |
| Serial string | Descriptor capture reports `00e04c000001` | Storage origin and mutability; do not infer it from other Realtek chip families |
| Device/interface class, configuration and endpoint descriptors | Existing hardware enumerates the recorded WLAN layout | Whether descriptors are hardwired, ROM-generated, configuration-selected or writable through an undocumented path |
| HID report descriptor/requests | No supported mechanism found in examined driver interfaces | Any 8051-accessible SETUP FIFO, stall/ACK control, descriptor pointer, interrupt-IN FIFO or supported reconnect mechanism |

The `rtl8192cu_efuse` definition explicitly separates persistent identity/configuration fields from downloadable firmware. The driver determines EEPROM-versus-eFuse configuration autoload from `REG_9346CR`. Its diagnostic wording “Boot from EEPROM/EFUSE” concerns configuration loading; it does not establish execution of a custom instruction image stored there. [Configuration structure](https://github.com/microsoft/WSL2-Linux-Kernel/blob/d504d40ab83839cb61942a812a99d183c42227b9/drivers/net/wireless/realtek/rtl8xxxu/rtl8xxxu.h), [configuration reader](https://github.com/microsoft/WSL2-Linux-Kernel/blob/d504d40ab83839cb61942a812a99d183c42227b9/drivers/net/wireless/realtek/rtlwifi/rtl8192cu/hw.c)

Unchanged descriptors before/after an ordinary firmware upload prove only that those two states expose the same descriptors. They do not prove that every possible firmware is unable to change them. Conversely, changing VID/PID alone would neither establish HID class operation nor PS4 compatibility. A compliant change of device identity requires a fresh connection: Windows documents device descriptors as stable during a connection's lifetime. [Microsoft device descriptor documentation](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-device-descriptors)

## Runtime boot and Wi-Fi split

`rtl8192cu/sw.c:27–60` selects a Linux firmware file, requests it from the host and allocates the host buffer. `rtl8192c/fw_common.c:129–165` strips the header, enables download, transfers the payload, disables download and polls readiness. These are explicit host actions, not a boot-from-flash application path. [Firmware selection](https://github.com/microsoft/WSL2-Linux-Kernel/blob/d504d40ab83839cb61942a812a99d183c42227b9/drivers/net/wireless/realtek/rtlwifi/rtl8192cu/sw.c), [download procedure](https://github.com/microsoft/WSL2-Linux-Kernel/blob/d504d40ab83839cb61942a812a99d183c42227b9/drivers/net/wireless/realtek/rtlwifi/rtl8192c/fw_common.c)

`rtl92cu_hw_init()` then performs MAC/baseband/RF configuration, sets security and MAC address state, and runs calibration. The mac80211 driver exposes host callbacks for transmit, channel configuration, BSS changes, key installation and scanning. Hardware encryption support does not mean that autonomous association, WPA negotiation, IP networking and an application receiver are supplied by the adapter firmware. Those responsibilities are carried by the Linux networking stack, driver and userspace supplicant in the successful experiments. [Host callbacks](https://github.com/microsoft/WSL2-Linux-Kernel/blob/d504d40ab83839cb61942a812a99d183c42227b9/drivers/net/wireless/realtek/rtlwifi/core.c)

The unified prototype adds another dependency: the host retains the program, program counter and 16-byte application buffer and sends individual instructions. It cannot continue that application without the companion. There is no verified autonomous custom boot path, network receiver, USB HID service or independently owned application SRAM. Speculative replacement of the entire Wi-Fi host stack inside the 8051 would be a new project with unproven resources, not an incremental use of the demonstrated extension.

With no Realtek driver, a USB host can still enumerate the existing device. With power but no host data connection, there is no host-driven USB enumeration. Neither condition implies that patched code, Wi-Fi association or packet reception starts. A warm driver detach also does not establish what a true power loss does; downloaded state may survive some reset/suspend conditions. Cold-boot evidence must start with verified power removal and no intervening Windows/Linux Realtek initialization.

## Read-only probes that settle useful questions

1. Prevent only this interface's Realtek driver from binding, preserving independent Ethernet. Capture actual EP0 `GET_DESCRIPTOR` requests and returned bytes for device, full configuration, language/string descriptors, qualifier and other-speed configuration where supported. Record driver ownership and firmware readiness. Sysfs descriptors alone can be cached.
2. Repeat the same standard descriptor reads after stock initialization and after the unchanged verified unified image. Preserve raw USB traces and compare bytes, not formatted text or enumeration addresses.
3. Record normal bulk traffic and existing interrupt transfers passively. An optional short bounded interrupt-IN read when no owner is consuming that endpoint is an active read, not passive observation; it can consume an event. Avoid interpreting a timeout as absence of endpoint functionality.
4. A standard HID report-descriptor query on the vendor interface may return STALL. That establishes only rejection in that state. It is unnecessary to send guessed vendor commands or SET_DESCRIPTOR requests.
5. If a true cold test is possible, ensure USB/IP capture owns the device before any Realtek driver initializes it, document physical power removal, and observe uninitialized status versus subsequent host download. Do not label a warm WSL attach a power-only test.

No HID enumeration image should be built until a documented or independently verified volatile descriptor and EP0 request mechanism exists. The present evidence does not meet that gate.

## Offline USB and radio analysis

`analyze_usb.py` parses the recorded usbmon `1u` text, filters the explicitly selected bus/device address, counts actual endpoint URBs, distinguishes normal `-115` submission state from negative completions, matches control completions to SETUP requests and preserves incomplete-capture indicators. It does not access USB. Capture statistics report text-loss deltas; no observed errors with lost records is not proof that no error occurred. USB metadata lengths are retained even when captured payload is only 32 bytes. usbmon observes host-controller requests/completions rather than directly measuring electrical bus traffic. [Kernel usbmon documentation](https://docs.kernel.org/usb/usbmon.html)

For completed reliability trials, telemetry clock pairs map the ping measurement window to monotonic timestamps. The analyzer separates post-measurement cancellation statuses, compares kernel log snapshots, reports AP deauthentication relative to recorded ping-reply gaps, and identifies sampled WPA disconnections/counter resets. Individual missing ping send times are not inferred as measurements. Strong RSSI, zero reported retries and successful USB completions do not establish a clean RF channel. Trace-writing overhead on `/mnt/c`, USB/IP, mailbox polling, RF and host scheduling remain confounders.

Example, from this directory in Linux:

```bash
python -m unittest test_analyze_usb -v
python analyze_usb.py hardware/alternating-02/trial-1-stock-usbmon.txt \
  --trial hardware/alternating-02/trial-1-stock \
  --output hardware/alternating-02/trial-1-stock-new-analysis.json
```

Output paths must be new. A trial's standard prefix supplies its before/after usbmon statistics and kernel snapshots. Nine unit tests cover control setup decoding, interrupt metadata, normal submission status, payload truncation, HID STALL attribution, cancellation boundaries, timestamp wrap, radio-gap/counter-reset correlation and RX descriptor flag/layout decoding. `analyze_alternating.py hardware/alternating-02` creates final analysis files for all six completed trials and a compact `transport-summary.json`; every result records the analyzer hash.

The exact WSL `drivers/usb/mon/mon_text.c:182–190` timestamps wrap every 4096 seconds, handled by the analyzer. A `usb 1-1: seqnum max` message is informational in `drivers/usb/usbip/vhci_hcd.c:679–681`: it prints when a 32-bit sequence reaches `0xffff`, then proceeds with submission. It must not be treated as evidence of USB overflow or failure.

### Source-verified receive error indicators

Exact-tree `rtl8192cu/sw.c:149` sets no RX aggregation segregator. `usb.c:584` copies the bulk-IN transfer buffer unchanged into the receive skb; `_rtl_usb_rx_process_noagg()` treats its first 24 bytes as the RX descriptor. `rtl8192cu/trx.h` defines packet length in DWORD0 bits 0–13, CRC error in bit 14, ICV error in bit 15, driver-info units in bits 16–19 and buffer shift in bits 24–25. The analyzer checks that the first frame's declared descriptor/info/shift/packet length fits the URB before counting flags. It decodes only the first descriptor and never attempts to reconstruct packet identity from the truncated payload. Numbered excerpts and original hashes are in `source-research/transport-source-index.json`.

The stock driver's initial RCR includes `RCR_ACRC32` (bit 8), allowing receive FCS-error frames into this path. It does not set `RCR_AICV` (bit 9); `RCR_APP_ICV` (bit 29) is a different metadata setting. mac80211 filter changes can later alter the FCS-error acceptance bit. Where captured, successful register transactions at source-defined `REG_RCR=0x0608` are decoded as observations, without issuing a new hardware request. In the no-aggregation receive handler, `stats.crc` causes the skb to be freed instead of passed to mac80211 (`usb.c:430,456–457`). This is a supported discard mechanism for the recorded hardware flags, not proof that a specific lost ping was among those frames.

CRC here is the adapter's receive FCS error indication, not a USB transport CRC. Large counts can include ambient/broadcast/management frames and do not identify the test access point. Missing trace events, earlier hardware filtering and unknown later aggregate contents limit the denominator. The ICV flag alone does not diagnose WPA authentication failure. These observations narrow the failure layer but do not isolate interference, receive calibration, hardware behavior, host scheduling or USB/IP as the underlying cause.

### Completed alternating trials: transport and timing evidence

`hardware/alternating-02/transport-summary.json` consolidates all six completed trials; its six `*-transport-final.json` inputs record source-trace hashes and analyzer SHA-256 `786d9fbfbc127ec97db60b8242a7e215fa237c626630092616f0ce9c10ac8bb4`. The runs used the same passive mailbox collector and 600 gateway pings at 0.2-second intervals. No custom bytecode commands were sent in these trials. This separates presence of the patched image from active interpreter load; it does not reproduce the earlier mixed-program workload.

| Trial | Received / 600 | Median RSSI | Measurement RX first-descriptor CRC flags / valid descriptors | AP reason-34 events during measurement | Longest bounded missing-sequence reply bracket | Lost usbmon text records |
|---|---:|---:|---:|---:|---:|---:|
| 1 stock | 379 | -38 dBm | 1780 / 3529 | 1 | 27.682 s | 602 |
| 2 patched | 263 | -38 dBm | 1890 / 3705 | 3 | 29.852 s | 911 |
| 3 stock | 550 | -38 dBm | 1980 / 3974 | 1 | 11.518 s | 867 |
| 4 patched | 599 | -38 dBm | 1653 / 3723 | 0 | Edge loss, no two-sided bracket | 335 |
| 5 stock | 371 | -42 dBm | 1332 / 3242 | 0 | 34.711 s | 329 |
| 6 patched | 600 | -40 dBm | 1605 / 3578 | 0 | No missing replies | 332 |

No negative completion/submission-error status was observed in these six captured traces. **3,376 text records were lost**, so this is not an error-free USB claim. EP0 vendor register traffic and bulk endpoints `81`, `02`, `03` appear; interrupt endpoint `84` has no captured URBs. All successfully decoded RCR observations are `f000690e` or `f00069ce`, both with accept-FCS-error bit 8 set and accept-ICV-error bit 9 clear. They are sampled transactions, not proof of constant register state between observations. No ICV error flag was counted in the consistent first descriptors during any of the six measurement windows.

The source-backed FCS discard mechanism is real, but its counts do not identify the gateway-loss cause: trial 6 delivered every ping while still reporting 1,605 FCS-error first descriptors; trial 5 lost 229 pings despite fewer FCS flags and no AP deauthentication. Trial 1's reason-34 event occurred 52.373 seconds into measurement, inside missing sequence range 202–289. The surrounding reply timestamps are 19.310 seconds apart; loss was already observable 11.624 seconds before the deauthentication, and the kernel logged reassociation 1.739 seconds afterward. Trial 2's three events occurred at +13.166, +52.009 and +109.370 seconds; trial 3's occurred at +36.532 seconds. The largest measured reply gap, 34.711 seconds in stock trial 5, had no matching deauthentication. These observations show that disconnection is one failure manifestation, not a complete causal explanation.

The longest-gap column spans received replies immediately before and after a contiguous missing sequence range. It does not measure exact missing-packet send times. Two-second telemetry also cannot resolve all short state transitions. The order was stock/patched repeated three times without randomization, and traces were written directly to `/mnt/c`; changing RF conditions, host/USB scheduling and trace overhead remain confounded. No firmware scheduling/protocol change is justified solely by these results.

### Historical mixed-workload repeat: stock gate failed

The separate `hardware/mixed-repeat-01` reused the preserved mixed workload with USB tracing written through temporary Linux storage. Stock firmware delivered **410/600 pings (31.667% loss)**. The existing 98%-delivery gate aborted before H2C helper insertion or experimental firmware loading. `loaded-manifest.json` is planned candidate metadata copied before the test, not proof that the candidate ran. Protocol event/transaction/attempt logs and the program log are empty; zero native/custom events or programs were recorded. This run does not supply a new patched-versus-stock mixed comparison.

`transport-analysis.json` parses 127,046 captured events with **zero recorded usbmon text loss**. Fifteen negative completions are bulk-IN `ENOENT` cancellation statuses, clustered around the logged unlink activity in restoration; no other negative USB status was captured. Without a reconstructed measurement window these are retained as unclassified cancellation statuses, not asserted in-workload failures or silently excluded. Across the entire capture, including initialization and restoration, 4,064 of 6,293 consistent first RX descriptors have the hardware CRC flag; none has ICV set. These lifecycle totals must not be compared directly to the six trials' measurement-only counts.

`verify_failed_mixed.py` independently checked the 410/600 count, exact gate failure, exit code 1, immutable source/derivative hashes, control-flow ordering, absence of experimental status/native association artifacts, empty command logs, captured-source hashes, and original firmware readiness/heartbeat both before and after the failed test. Its `failure-summary.json` distinguishes successful evidence verification/recovery from the failed experiment. The result establishes that the stock failure also occurred with lossless temporary-filesystem tracing; it does not identify the underlying radio/USB/IP/host cause.

## Discontinued receiver scope

The Wi-Fi-to-PS4 receiver has been discontinued. This document retains USB and
radio findings. There is no active replacement-receiver hardware plan.
