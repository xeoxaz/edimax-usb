# Live USB communication and runtime programming result

On 2026-11-02 the physical Edimax `7392:7811` executed a custom runtime
firmware handler, accepted host commands, retained four bytes of mutable
mailbox state, and interpreted five replacement arithmetic programs without
reloading firmware between programs. Stock firmware and Windows ownership
were restored. The result is an experimental USB coprocessor interface;
normal Wi-Fi coexistence and a general SRAM allocation remain unverified.

## Hardware and recovery baseline

- Edimax EW-7811Un, USB `7392:7811`, instance `REDACTED_SERIAL`, USB revision 0200.
- WSL `rtl8192cu` again reported chip version `0x10` and selected
  `rtlwifi/rtl8192cufw_TMSC.bin`, original version 88.2.
- Kernel: `6.18.54.1-microsoft-standard-WSL2`; exact module metadata/hash is in
  `baseline/module.txt`. The inspected upstream source was not proven to
  match the compiled WSL module revision exactly.
- Stock baseline: checksum/init ready, 131 `c650` and 119 `c750` samples.
  All 200 idle C2H samples were zero. Network managers and supplicants were
  inactive; the interface was unassociated. No explicit scan or association
  was requested. RF silence was not instrumentally measured.
- All 17 recovery archive files matched their SHA-256 manifest before and
  after testing. The archive is unchanged. No onboard ROM/eFuse/EEPROM dump
  or standalone-driver-reinstallation verification is claimed.

## Measured results

| Measurement | Protocol v1 | Protocol v2 with ADD8 |
|---|---:|---:|
| Complete host transactions | 513 | 536 |
| Malformed/mismatched responses | 0 | 0 |
| Timeouts | 0 | 0 |
| Deliberate invalid requests rejected | 3 | 5 |
| Sequence wraparounds | 2 | 2 |
| Retained mailbox storage | 4 bytes | 4 bytes |
| Idle retention interval | 20.00015 s | 20.00011 s |
| Median request/response time | 2.317 ms | 2.344 ms |
| Maximum observed time | 3.045 ms | 3.221 ms |
| Independently complete USB trace | No | Yes |
| Stock restoration | Passed | Passed |

Both runs exercised 100 distinct four-byte write patterns followed by
separate READ and PING requests. READ requests contained different bytes,
so matching responses were not simple host-payload echoes. Invalid checksum
and length requests did not change the retained value; unknown operations
were rejected. CLEAR was verified with a subsequent READ.

The first USBmon text capture lost records while being written directly to
the Windows filesystem. Its complete application log is retained, as is the
incomplete capture; it is not treated as complete independent bus evidence.
The second run captured to WSL-native temporary storage and paced requests.
Its USBmon `text_lost` counter stayed at 7952 before/after: zero additional
lost records. All 536 request frames and both reads of every response were
matched against the application log. There were 1,073 captured ten-byte IN
frames: one initial frame plus 1,072 response reads.

The complete second trace contains no host writes to `0x01aa–0x01ad`, no
unexpected host writes into the mailbox block, and no firmware-download
register/window writes during the command session. Custom MCU instructions
performed the state copies and arithmetic. Firmware checksum readiness alone
was not used as execution evidence.

## Programs replaced in one running session

Each four-byte program was uploaded with WRITE, independently read back,
executed by RUN, and read back again unchanged. The resident interpreter
supports one bounded instruction, ADD8; byte three is ignored padding.

| Program bytes | Operation | Observed result |
|---|---|---|
| `01 02 03 00` | 2 + 3 | `05` |
| `01 fa 0c 00` | 250 + 12, modulo 256 | `06` |
| `01 ff ff 00` | 255 + 255, modulo 256 | `fe` |
| `01 7f 80 00` | 127 + 128 | `ff` |
| `01 1d 49 ff` | 29 + 73; padding ignored | `66` |

An unsupported bytecode opcode returned status 2, and a nonzero RUN payload
length returned status 1. This demonstrates live replacement of bounded
interpreted programs. It does **not** demonstrate uploading native 8051
instructions into executable memory while the firmware is running.

## Verified memory scope

| Region | Result and ownership |
|---|---|
| CODE `0x7ede–0x7fdb` | 254-byte resident custom handler/interpreter in v2; loaded through the ordinary volatile firmware-download mechanism |
| C2H `0x01a0–0x01a9` | Ten-byte request/response frame with publish-last ownership |
| C2H `0x01aa–0x01ad` | Four runtime-writable retained mailbox payload registers, verified across commands and idle time |
| C2H `0x01af` | Custom request/response ownership flag |
| Diagnostic `0x01c4–0x01c5` | Existing heartbeat/ISR diagnostics, used separately for image identity and recovery |
| General XDATA/IRAM allocation | Zero bytes newly established as exclusively owned general SRAM |
| EEPROM/eFuse/OTP/ROM | No experimental writes; contents not backed up |

Four bytes is the maximum independently verified retained writable capacity
in this experiment, not the chip's physical RAM capacity. Mailbox-backed
storage is available only while this dedicated protocol owns the event
registers. It is not permanent storage or a general 16–32-byte RAM buffer.

## Construction and offline validation

The original TMSC hash is
`c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286`.

The patch changes the known ten-byte main-loop hook at CODE `0x5136`, the
two-byte stock C2H sender entry at `0x5f33`, header length, appended code and
the final XOR checksum. The stock sender is intentionally disabled to avoid
it racing the dedicated mailbox. This sacrifices stock event delivery during
the experiment; preserved normal Wi-Fi behavior is not claimed.

| Tested artifact | Size | SHA-256 |
|---|---:|---|
| `mailbox-tested-v1.bin` | 16,358 | `c6c9b98270387c1fa0326470698148d3adb7c9a8f8f64d48dd2300205bd216e7` |
| `mailbox-tested-v2.bin` | 16,382 | `3365a7ffff149a879fbf26fab5c477d4e9a30bf3c27d3d0dd7a27af8c6791e8f` |

Build checks enforce the original hash, changed-byte allowlist, continuous
assembled code, image size, header length, Intel HEX checksums and firmware
payload XOR. uCsim tested normal commands, bad checksum, unknown command,
512 WRITE/READ length combinations, bad magic, idle ownership flags and
adjacent canaries. Original/patch post-hook register comparisons passed for
the two heartbeat inputs. VM simulation passed addition, wraparound and
unsupported opcode. Six fake-USB client tests passed, including refusal of
out-of-bounds writes, unexpected flags and torn responses without retries.
The exhaustive run records its pass summary; individual simulator exchanges
were not retained. Simulator tests do not model hardware register semantics.

## Restoration and remaining limits

Each run restored the exact original TMSC file and verified checksum/init
readiness plus original `c650/c750` heartbeat, with no experimental
`9650/9750`. The temporary firmware search path was restored. Windows now
reports OK, problem code 0, original driver `1027.4.630.2015` and INF
`rtwlanu_oldic.inf`. USB/IP reports the adapter not shared. Ethernet remained
Up; Wi-Fi remains disconnected as before. See `windows-after.json` and
`RECOVERY.md` for evidence and exact recovery instructions.

No Windows driver replacement, persistent device programming, network bridge
activation or remote execution service was performed. Existing usbipd-win,
WSL, Python/libusb, SDCC assembler/linker and uCsim tools were reused.

The next engineering milestone is a driver-integrated H2C/C2H transport that
preserves stock event delivery, followed by a firmware buffer reservation
whose complete lifetime is established. That is required before expanding
storage or claiming coexistence with active Wi-Fi. Current XOR checks and
eight-bit sequence numbers are not remote authentication. The secure bridge
design in `PROTOCOL.md` leaves networking and authorization on the host.

Classification: **Partially modifiable**. Volatile custom firmware and live
bounded bytecode execution are demonstrated. Permanent replacement, native
live code loading, a general RAM allocator and normal Wi-Fi coexistence are
not established.
