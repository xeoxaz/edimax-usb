# Dedicated experimental mailbox protocol

This firmware temporarily replaces the stock C2H event service. It is for an
isolated, unassociated adapter. Normal Wi-Fi coexistence is not established.
The Windows driver and original TMSC firmware remain the recovery path.

## Transport and ownership

The stock TMSC sender at CODE `0x5f33` is replaced with `CLR A; RET`.
The previously tested main-loop diagnostic hook at `0x5136` jumps to an
appended handler at `0x7ede`, then resumes at `0x5140`. The handler saves B
and PSW; checksum calls add two return-address bytes, for four extra stack
bytes at maximum before an interrupt. Registers and flow are restored.
Heartbeat `9650/9750` distinguishes this image from stock `c650/c750`.

The hardware C2H register block is repurposed as follows:

| MCU XDATA / USB register address | Ownership / purpose |
|---|---|
| `0x01a0` | Frame magic `d5` |
| `0x01a1` | Host sequence, modulo 256 |
| `0x01a2–0x01a5` | Four payload bytes |
| `0x01a6` | Operation |
| `0x01a7` | Payload length |
| `0x01a8` | Response status; host sends zero |
| `0x01a9` | XOR integrity byte |
| `0x01aa–0x01ad` | Four retained mailbox payload registers |
| `0x01ae` | Untouched |
| `0x01af` | Ownership / publication flag |

Firmware changes a zero flag to `fd` and sets magic during first service.
Host owns the frame while flag is `fd` or `ff`. It writes all ten frame
bytes, then publishes `fe` as a separate USB transfer. Firmware reads only
at `fe`, completes the response, then publishes `ff` last. Host reads the
frame twice and rechecks `ff`; both reads, sequence, operation, length and
checksum must match. The next request replaces the completed response.
An unexpected flag or timeout stops the client; it never blindly resets
the mailbox or retries a potentially completed operation.

USB access uses vendor request 5, index 0, IN `c0` / OUT `40`, with the
register address in wValue. The client can write only the ten-byte frame
and a one-byte `fe` flag. It cannot directly write the four storage bytes.
An advisory process lock excludes other copies of this client. It does not
lock arbitrary third-party USB clients or kernel code.

XOR of all ten bytes must equal `a7`. This detects many accidental errors,
but is neither cryptographic authentication nor a strong CRC. Sequence
numbers are ordering checks, not replay protection or session authentication.
The two-pass read is backed by ownership, not by a claim that multi-byte
hardware reads are inherently atomic.

## Commands

| ID | Command | Request length | Behavior |
|---|---|---:|---|
| 1 | PING | 0 | Return current four storage bytes |
| 2 | INFO | 0 | `[protocol_version, 4, 88, 2]` |
| 3 | WRITE | 4 | Copy request payload to the four storage registers |
| 4 | READ | 0 | Copy stored values into response payload |
| 5 | CLEAR | 0 | Set all four storage registers to zero |
| 6 | RUN | 0 | Version 2 only: execute the stored single ADD8 instruction |

All responses declare four payload bytes. Status 0 means success, 1 means
bad magic/checksum/length, and 2 means unsupported operation/opcode. On
WRITE/CLEAR/error, payload bytes otherwise remain from the request; READ
provides the independent state readback. For bad magic the firmware keeps
that magic in the error response, so the client fails closed on validation.
State should be initialized with CLEAR before use; cold-boot register values
are not part of this protocol contract.

Version 2's four-byte program is `[01, left, right, ignored_padding]`.
RUN returns `(left + right) mod 256` in response payload byte zero. The other
three response payload bytes retain their request values (the utility sends
zeros). The padding byte accepts any value and is not executed. There are no
branches, memory addresses, loops, syscalls or native instruction uploads.
One RUN executes exactly one arithmetic operation. This is a minimal bounded
bytecode interpreter, not a general processor ISA or native program loader.

## Limits

The retained bytes are hardware mailbox registers. They are not a newly
allocated general SRAM buffer and are not nonvolatile. Stock C2H events are
disabled; that functional tradeoff is intentional and must not be carried
into a production Wi-Fi bridge without driver integration. A literal source
scan alone cannot prove absence of every possible ROM/driver competitor;
the bounded test uses captured transactions to measure actual interference.
No suspend/resume, association, throughput, power-loss retention or prolonged
stress guarantee follows from the short unassociated tests.

The original firmware image uses a 32-byte header. The builder updates only
its RAM-code length, the known hook and sender entry, and appended bytes.
The XOR of all little-endian 16-bit payload words, including the last word,
is zero. This firmware-download checksum is separate from message integrity.
Version 2's whole-file size is 16,382 bytes, two below the Linux driver's
16,384-byte file limit. That is not a physical RAM-capacity measurement.

## Future secure network bridge

No network listener or remote execution service is enabled by this work.
Use the host OS for association, TLS and networking. A future host service
should require authenticated peers, authorize only explicit bounded commands,
validate schemas and sizes before USB access, rate-limit requests, bind an
authenticated session to a verified local device/firmware version, and log
outcomes. Firmware should remain limited to bounded embedded processing.
Never expose shell commands, arbitrary paths or raw memory/register access.

Before Wi-Fi coexistence, integrate the request path with the driver's
existing H2C lock and slot bookkeeping, reserve a firmware buffer with proven
lifetime, and provide an explicit C2H demultiplexer. Restore the stock event
service rather than letting network traffic share this dedicated experiment.
