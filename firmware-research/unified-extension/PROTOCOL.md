# Unified streamed bytecode protocol

This is a host-backed execution design. The host retains the program, program counter, accumulator between USB requests, and a 16-byte application buffer. The adapter executes one bounded instruction per request. No program or application buffer is retained in adapter SRAM. This is the mission's fallback when a safe adapter allocation cannot be established.

## Firmware and transport

The confirmed original is `rtl8192cufw_TMSC.bin`, SHA-256 `c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286`, header version 88.2. USB identity is `7392:7811`, revision `0200`; the driver reports chip version `0x10` and selects TMSC firmware. Firmware version 88.2 is not a silicon-cut number.

The native H2C switch default pointer remains the only control-flow patch: CODE `0x54dc..0x54dd` points at the appended handler `0x7ede`, which handles extended H2C ID `0x7e` and chains other unknown commands to stock `0x5551`. A separate heartbeat byte at CODE `0x5137` changes `c6` to `96`. All original interrupt code, H2C dispatch/acknowledgment and C2H sender bytes are retained. The canonical original is never overwritten.

The existing native transport is unchanged: the small kernel helper calls `rtl92c_fill_h2c_cmd` with five bytes `operation nonce a b check`; XOR of the five equals `a7`. The native C2H response is `4f sequence status nonce result check`, with XOR of its four payload bytes equal to `a7`. Status is `d5` success, `d6` bad checksum or `d7` unsupported operation/invalid operands. The existing driver owns H2C slot serialization. The single userspace collector preserves native events, verifies two identical reads, then acknowledges the shared C2H mailbox. It never writes response payload bytes.

PING operation 1 returns 4 for `unified-v1`, 5 for `unified-v2`. INFO operation 2 still returns fixed family marker 88. Legacy native operation 6 still computes ADD8. These markers are compatibility checks, not authentication or a firmware-memory hash. The loader manifest and captured USB download identify the tested image.

## Bytecode format and execution

Programs are explicitly versioned in the host upload API. Version 1 is exactly three bytes `01 a b`, preserving the three meaningful bytes of the legacy ADD8 program. The old mailbox allocation was four bytes; its unused fourth byte is omitted in this new API. The adapter receives opcode `81` and the two immediate bytes through the native envelope. Version 2 is 1–16 fixed three-byte instructions (3–48 bytes), with a required final RETURN and no jumps, loops or arbitrary addresses.

| Bytecode | Three-byte instruction | Firmware operation | Meaning |
|---|---|---|---|
| 1 | `01 a b` | `81 a b` | Set accumulator to `(a+b) mod 256` |
| 2 | `02 value 00` | `82 value 00` | LOAD immediate; device returns the byte |
| 3 | `03 value 00` | `83 accumulator value` | ADD8 immediate |
| 4 | `04 value 00` | `84 accumulator value` | SUB8 modulo 256 |
| 5 | `05 value 00` | `85 accumulator value` | Unsigned CMP: `ff` less, `00` equal, `01` greater |
| 6 | `06 index 00` | `86 accumulator index` | Device checks index and echoes value; host stages STORE |
| 7 | `07 index 00` | `87 host_buffer[index] index` | Device checks index and returns supplied host-backed LOAD value |
| 8 | `08 00 00` | `88 accumulator 00` | RETURN |

The firmware byte is the bytecode opcode OR `0x80`; the host supplies resolved operands. Arithmetic is executed by custom 8051 instructions, not substituted by host computation. The host sequences instructions and resolves its own memory. LOAD/STORE are expressly host-backed: a matching device reply does not demonstrate adapter SRAM storage or readback. Firmware independently rejects indices 16–255 for operations `86/87`, nonzero reserved operands for `82/88`, unknown operations and bad envelope checksums.

The host validates the complete program before replacing the previous one. It rejects unknown versions/opcodes, lengths over 48, incomplete instructions, invalid indices, reserved operand bits, early RETURN and missing RETURN. The accumulator starts at zero for each execution. Application memory persists across successful program replacements and link reconnection within the same host session. It is lost with that session/process unless a separate application explicitly preserves it; this implementation does not persist it to device storage or a hidden file.

Each execution stages a copy of host memory and commits only after all steps and the final audit record flush succeed. A terminal execution/transport/log failure poisons the session; further upload/execute is rejected. Session methods are confined to their creating thread. No real-time execution guarantee is made; native event arbitration, USB/IP and host scheduling contribute latency.

The unified transport permits at most three submissions for each known stateless valid operation, with a two-second response deadline per attempt and 250 ms backoff. A timed-out nonce is quarantined for the session and never reused. Late replies to such nonces are logged and excluded from later transactions; sequence gaps or unexpected replies stop the session. Unknown/malformed commands are not retried. Thus a 16-instruction program has at most 48 submissions, with no exactly-once guarantee at the device; its arithmetic/echo steps are idempotent and host memory commits only once. The synchronous kernel write itself is not interruptible by this response deadline, so the API is not a hard wall-clock guarantee. Do not bypass this client with concurrent raw commands or reuse a failed session.

## Ownership map

| Region | Ownership |
|---|---|
| CODE `0x4000..0x7edd` | Canonical original payload, with two manifest-listed patches |
| CODE `0x7ede..0x7fb4` | Unified-v2 215-byte executable extension |
| CODE `0x7fb5` | Alignment byte |
| CODE `0x7fb6..0x7fb7` | Terminal XOR word |
| XDATA `0x8ad1..0x8ad6` | Existing synchronous H2C scratch; used only within the interrupt-disabled handler |
| XDATA `0x8b48..0x8b4a`, `0x8b53` | Native sender pointer and sequence |
| C2H `0x1a0..0x1ae`, ownership `0x1af` | Shared native communication registers, not application memory |
| Host process program | At most 48 bytes under version 2 |
| Host process application buffer | 16 explicitly allocated bytes, indices 0–15 |
| Adapter application SRAM | **0 independently owned bytes verified** |

The prior mailbox-backed four-byte experiment and loader-initialized 32-byte table remain separate evidence. They are not added to the host buffer or relabeled as free SRAM. All known TX LLT pages have stock owners; stack/XDATA candidates lack full indirect/ROM/DMA ownership proof. See `research-memory.md`.

## Integrity and recovery

`build.py` uses the already tested native builder, exact original hash, expected patch bytes, Intel HEX checks, 16,384-byte file limit, header length and terminal little-endian XOR16. It additionally checks that the original sender, dispatcher and inspected interrupt ranges are byte-identical. The v2 file is 16,344 bytes, SHA-256 `edf34dfa20107fd48501f2cf7a937d85b7fef4e7ea6b325a5471f74851a75a42`. The 40 bytes below the loader file ceiling are not a measured free-RAM allocation.

Build checks are not hardware authorization or proof of execution. Use run-specific manifests and independent USB verification. The firmware cannot access arbitrary addresses through this protocol. No persistent-device write, remote shell, native-code upload or unbounded interpreter exists. Recovery always reloads the canonical original and returns USB ownership to the original Windows driver.
