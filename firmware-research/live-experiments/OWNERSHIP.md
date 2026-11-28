# Dedicated C2H experiment: ownership audit

## Scope and provenance

This is an offline source and byte-pattern review, not proof of exclusive access. The prior WSL baseline used `6.18.54.1-microsoft-standard-WSL2` and `rtl8192cu`. The inspected 50 source files under `offline-analysis/linux-source` were fetched from upstream Linux master, **not from a verified source revision matching that WSL binary**. This limits conclusions about the running driver. Relevant source: Linux `drivers/net/wireless/realtek/rtlwifi/rtl8192cu`, `rtl8192c`, and common `rtlwifi`; upstream https://github.com/torvalds/linux/tree/master/drivers/net/wireless/realtek/rtlwifi .

## Firmware ownership

The TMSC image uses the C2H block for its own event channel. A direct sender at 0x5f33 publishes through 0x01a0, 0x01a2, and 0x01af; direct raw-byte scans found an AJMP from 0x5fc3 and an LCALL to wrapper 0x5fa4 at 0x62ac. The caller resumes by loading another variable, apparently not inspecting A. Replacing the first sender instructions with `CLR A; RET` intentionally disables that sender and all stock events emitted through it; the wrapper still modifies other firmware state. Raw-byte scans cannot rule out indirect calls, alternate entry points, ROM routines, dynamic pointers, aliases, or other firmware uses. Neither ownership of the entire 0x01a0–0x01af block nor safe coexistence with normal Wi-Fi is established by these scans.

## Host-driver access

A literal and symbol search in the CU and shared 92C files found no explicit `C2H` or direct 0x01a0–0x01af reference. The common rtlwifi code still contains generic C2H workqueues and callbacks, while H2C uses separate HMETFR/HMEBOX registers with driver-private locking. Register aliases, indirect register tables, transfers spanning the range, callbacks, firmware-created events, kernel patches, and initialization or reset code could evade that search. In particular no complete proof was obtained that MAC setup, suspend, reinitialization, or another component never touches this block. Never infer exclusive ownership just from an idle baseline or absence of a string match.

## Experimental ownership discipline

The proposed frame at 0x01a0–0x01a9, four mailbox-backed bytes at 0x01aa–0x01ad, and control at 0x01af would be **repurposed hardware mailbox registers**, not a known allocated general SRAM region. `0x00` (host acknowledged) and `0xff` (firmware ready) are normal C2H semantics; `0xfe` request and `0xfd` idle/boot are custom states with no documented native meaning. They are safe only if all normal sender and consumer paths are excluded or coordinated, and device register semantics are verified. A host write after checking the flag is not inherently atomic against a stock sender.

Before a test, capture exact loaded module/kernel build identity, baseline C2H register bytes and flag, and traffic or traces around original-firmware interface-up. Establish that the sender patch actually executes and that there are no competing host consumers; keep the same driver and interface up without reconfiguration throughout the protocol. Capture before/after state and use bounded waits. For each request, host publishes payload before the request flag; firmware publishes response bytes before the response flag; host reads the complete matching response before acknowledgement. Use session identifiers and sequence numbers, validate data and status, and stop on unexpected flags or timeout. This is a proposed protocol, not a verified race-free implementation.

## Proper long-term bridge

For coexistence, integrate requests into the `rtl8192cu` driver through its existing H2C writer and per-device synchronization rather than a competing independent raw USB client. Identify a nonconflicting command ID and implement a documented firmware dispatcher, plus a matching C2H receive/acknowledgement path with explicit ownership and bounded behavior. The TMSC H2C switch table suggests some IDs are unused by that one image, but does not prove they are universally available. This requires kernel-build provenance, complete ABI and concurrency validation, and separate recovery testing.
