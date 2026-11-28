> Historical public export. Some original raw records and full modified images are withheld.
> Read the [publication scope](../../docs/publication.md) before using original hash receipts or hardware instructions.

# Native Edimax firmware extension

The tested `native-wait` profile executes custom 8051 commands while the adapter associates, transfers IP traffic, and publishes native Realtek events. This is a bounded research prototype for this inspected adapter and firmware, not a general-purpose firmware platform. Independently owned application SRAM and a Wi-Fi-compatible uploaded-program interpreter remain unverified.

Start with [RESULT.md](RESULT.md), [PROTOCOL.md](PROTOCOL.md), and [RECOVERY.md](RECOVERY.md). Historical evidence remains under `../live-experiments/` and is not rewritten.

## Exact target and artifacts

| Item | Value |
|---|---|
| Device | Edimax EW-7811Un, USB `7392:7811`, bcdDevice `0200` |
| Inspected silicon | RTL8188CUS, driver chip version `0x10`, TMSC firmware selection |
| Firmware header version | 88, subversion 2 (`88.2`); this is not a silicon-cut number |
| Original image | `../backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin`, 16,126 bytes |
| Original SHA-256 | `c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286` |
| Tested image | `manifests/native-wait.bin`, 16,274 bytes |
| Tested SHA-256 | `2f7a74a9732c5a4c970b98cc804bcb192d6976dd863b80c62eb570d20f1f6326` |
| Added executable code | 145 bytes, CODE `0x7ede..0x7f6e` |
| Linux environment | Arch WSL2, `6.18.54.1-microsoft-standard-WSL2`, USB/IP |

These images are runtime downloads into volatile device memory. No persistent device programmer or arbitrary memory-write API is included. Firmware header and XOR checks establish structure, not authentication. Do not apply images to a different revision or image hash.

## Build and verify offline

From this directory in Linux with Python, SDCC (`sdas8051`, `sdld`), and libusb installed:

```bash
python verify_release.py
```

This runs 12 unit checks, the preserved 536-transaction historical regression, independent USB/event and two-endpoint throughput evidence checks, and fresh assembly/linking in temporary directories. Fresh output must match the captured native and native-wait images byte for byte. It does not access hardware. Results are written to `release-verification.json`.

To rebuild an experimental copy explicitly:

```bash
cd firmware
sdas8051 -los native_wait.asm
sdld -i native_wait.rel
cd ..
python build.py native-wait
```

`core.py` checks the original hash, signature bytes, header size, original XOR, expected patch bytes, overlap, CODE bounds, contiguous Intel HEX, and image ceiling. `build.py` also requires the entire stock C2H sender `0x5f33..0x5fa3` to remain unchanged. It appends the extension after the complete original payload, pads to an even length, updates the little-endian header length at file offset `0x0c`, then writes a terminal word making XOR of all little-endian 16-bit payload words zero. The original terminal word remains within the preserved original payload. The 16,384-byte driver file ceiling is not a measurement of physical RAM capacity.

Profiles `legacy-v1` and `legacy-v2` reproduce the historically tested mailbox and ADD8-interpreter images exactly. They disable the stock sender and are not Wi-Fi coexistence profiles. `native` preserves the sender but has an early-busy-return problem exposed in `hardware-ccx01`. Use the tested `native-wait` profile for the demonstrated native integration. Manifests deliberately say `hardware_approved: false`: a deterministic builder does not authorize a hardware action. Per-run loaded manifests plus captured evidence establish what was actually tested.

## Driver integration

`driver/edimax_h2c.c` is a small separate GPL module. It submits a fixed custom H2C ID through exported `rtl92c_fill_h2c_cmd`, retaining the stock driver's mailbox locking and slot allocation. It checks interface lifetime, active link, USB parent driver, VID/PID and revision. Debugfs is root-only, requires `CAP_NET_ADMIN`, and accepts exactly five bytes. It cannot upload firmware or write an arbitrary register. A successful write means submission, not firmware acknowledgment.

`native_client.py` is the single C2H collector. This exact upstream CU driver has no C2H mailbox consumer; the collector records raw native events and routes custom replies separately. It does not feed native TX reports into Linux rate control. Do not run a competing collector or substitute a driver that already consumes these events without redesigning ownership.

The optional `driver-ccx/ccx.patch` requests one genuine TX report on the next ordinary unicast data frame. It is solely test instrumentation. It is not needed for ordinary custom commands. Its default-off one-shot parameter is guarded by the same USB identity; descriptor bit 19 is set before the existing checksum. The installed CU module was never overwritten.

### Kernel build provenance

Exact Microsoft WSL source: commit `d504d40ab83839cb61942a812a99d183c42227b9`, tag `linux-msft-wsl-6.18.54.1`, retained at `/root/edimax-native-build/linux`. The running configuration and compiler differences were recorded; use `LOCALVERSION=` for matching vermagic. No replacement kernel was installed.

The provided headers lacked kernel build internals and an authoritative `Module.symvers`. Scoped symbol CRC tables were reconstructed from the matching installed modules, then exports and namespaces inspected against exact source. All 23 helper imports and all 91 CCX-module imports matched. Selected whole-structure BTF/DWARF member offsets and sizes also matched, including network, USB and rtlwifi structures. These checks and successful loads are evidence for this build, not a universal ABI guarantee; no forced module loading was used. Arch GCC 16.2.1 differs from the kernel's GCC 13.2. `build-environment/config.diff` records differences.

`environment-final.txt` records the retained tools: SDCC 4.6.0, libusb 1.0.30, Linux Python 3.14.8, iw 6.17, wpa_supplicant 2.12, dhcpcd 10.5.2, GCC 16.2.1, make 4.4.1, bc 1.08.2 and pahole 1.32. The `s51` emulator used for offline firmware models is also present; it is not a hardware execution substitute.

The retained kernel tree and import tables are required by `driver/Makefile` and `driver-ccx/build.sh`. The latter refuses to overwrite an existing isolated source tree. Rebuilding on another kernel requires its matching build artifacts and renewed ABI validation. Never reuse these `.ko` files by forcing vermagic or CRC checks.

## Hardware regression entry point

`hardware_native.sh LABEL MODE DRIVER_MODE FIRMWARE_PROFILE WORKLOAD` creates a new evidence directory and refuses an existing label. Modes are `scan` or `association`; driver modes `production` or `ccx`; profiles `native` or `native-wait`; workload `normal` or `throughput`. It verifies original/candidate hashes and USB identity, establishes stock baseline, loads a volatile image, records USB traffic, then restores stock firmware, driver and search path in its EXIT trap.

Examples of actual completed invocations:

```bash
bash hardware_native.sh ccx02 association ccx native-wait normal
bash hardware_native.sh throughput02 association production native-wait throughput
```

These are hardware operations, not offline verification commands. Before reuse, confirm Ethernet connectivity, identity, current WSL paths, module ABI, originals and recovery. The association harness uses only the authorized `REDACTED_NETWORK` profile in `/root/edimax-native-private/REDACTED_NETWORK.conf` (root-owned mode 600, directory 700). Credentials are excluded from this project and evidence. DHCP is scoped to `wlu1`; it does not replace default routes, DNS or time configuration. Test processes and the interface configuration are cleaned up. No network service is enabled at boot.

Throughput additionally requires the temporary, fixed-peer Windows sink launched by `run-throughput-server.ps1` under an unused run label. Its current lab addresses are intentionally fixed, not portable defaults. It accepts two 8 MiB deterministic transfers, verifies content hashes, and exposes no firmware commands. The narrowly scoped firewall rule and listener are removed afterward. Final checks confirmed neither remained.

## Future host-assisted bridge

No remote firmware-control service was installed. A later bridge should terminate authenticated encryption on the host, enforce an operation allowlist and per-device session, validate firmware identity, apply rate/size/deadline limits, and serialize the existing bounded USB API. Begin with diagnostics. Keep authentication, networking and application execution on Linux; exclude shell execution, arbitrary addresses and native-code upload. Independent SRAM ownership and a bounded program format must be established before forwarding uploaded programs.
